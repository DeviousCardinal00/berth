"""Appointment service: scheduling, dock assignment, and lifecycle."""

from __future__ import annotations

from datetime import datetime

from sqlalchemy import select
from sqlalchemy.orm import Session

from berth.errors import BusinessRuleError, ConflictError, NotFoundError, ValidationError
from berth.models import Appointment, AppointmentStatus, Carrier, Dock
from berth.schemas.appointment import AppointmentCreate, AppointmentUpdate
from berth.services import carrier as carrier_svc
from berth.services import dock as dock_svc
from berth.timeutil import ensure_aware

VALID_OPERATIONS = {"receiving", "shipping"}

TERMINAL_STATUSES = {
    AppointmentStatus.COMPLETED.value,
    AppointmentStatus.CANCELLED.value,
    AppointmentStatus.NO_SHOW.value,
}

TRANSITIONS: dict[str, set[str]] = {
    AppointmentStatus.REQUESTED.value: {
        AppointmentStatus.SCHEDULED.value,
        AppointmentStatus.CANCELLED.value,
    },
    AppointmentStatus.SCHEDULED.value: {
        AppointmentStatus.ASSIGNED.value,
        AppointmentStatus.CANCELLED.value,
    },
    AppointmentStatus.ASSIGNED.value: {
        AppointmentStatus.CHECKED_IN.value,
        AppointmentStatus.CANCELLED.value,
    },
    AppointmentStatus.CHECKED_IN.value: {
        AppointmentStatus.AT_DOCK.value,
        AppointmentStatus.COMPLETED.value,
    },
    AppointmentStatus.AT_DOCK.value: {AppointmentStatus.COMPLETED.value},
    AppointmentStatus.COMPLETED.value: set(),
    AppointmentStatus.CANCELLED.value: set(),
    AppointmentStatus.NO_SHOW.value: set(),
}


def list_appointments(
    db: Session,
    *,
    carrier_id: int | None = None,
    dock_id: int | None = None,
    status: str | None = None,
    date_from: datetime | None = None,
    date_to: datetime | None = None,
) -> list[Appointment]:
    stmt = select(Appointment).order_by(Appointment.scheduled_start)
    if carrier_id is not None:
        stmt = stmt.where(Appointment.carrier_id == carrier_id)
    if dock_id is not None:
        stmt = stmt.where(Appointment.dock_id == dock_id)
    if status is not None:
        stmt = stmt.where(Appointment.status == status)
    if date_from is not None:
        stmt = stmt.where(Appointment.scheduled_start >= ensure_aware(date_from))
    if date_to is not None:
        stmt = stmt.where(Appointment.scheduled_start < ensure_aware(date_to))
    return list(db.scalars(stmt))


def get_appointment(db: Session, appointment_id: int) -> Appointment:
    appt = db.get(Appointment, appointment_id)
    if appt is None:
        raise NotFoundError(f"Appointment {appointment_id} not found")
    return appt


def create_appointment(db: Session, data: AppointmentCreate) -> Appointment:
    if data.operation not in VALID_OPERATIONS:
        raise ValidationError(f"operation must be one of {sorted(VALID_OPERATIONS)}")
    carrier = carrier_svc.get_carrier(db, data.carrier_id)
    if not carrier.active:
        raise BusinessRuleError("Cannot book an appointment for an inactive carrier")
    start = ensure_aware(data.scheduled_start)
    end = ensure_aware(data.scheduled_end)
    if end <= start:
        raise ValidationError("scheduled_end must be after scheduled_start")
    if data.dock_id is not None:
        dock_svc.get_dock(db, data.dock_id)
        _assert_no_overlap(db, data.dock_id, start, end, exclude_id=None)
    appt = Appointment(
        carrier_id=data.carrier_id,
        operation=data.operation,
        dock_id=data.dock_id,
        yard_id=data.yard_id,
        trailer_number=data.trailer_number,
        trailer_type=data.trailer_type,
        status=AppointmentStatus.REQUESTED.value,
        scheduled_start=start,
        scheduled_end=end,
        notes=data.notes,
    )
    db.add(appt)
    db.flush()
    return appt


def update_appointment(db: Session, appointment_id: int, data: AppointmentUpdate) -> Appointment:
    appt = get_appointment(db, appointment_id)
    if appt.status in TERMINAL_STATUSES:
        raise BusinessRuleError(f"Cannot update appointment in status {appt.status}")
    if (
        data.dock_id is not None
        or data.scheduled_start is not None
        or data.scheduled_end is not None
    ):
        start = ensure_aware(data.scheduled_start) if data.scheduled_start else appt.scheduled_start
        end = ensure_aware(data.scheduled_end) if data.scheduled_end else appt.scheduled_end
        if end <= start:
            raise ValidationError("scheduled_end must be after scheduled_start")
        new_dock = data.dock_id if data.dock_id is not None else appt.dock_id
        if new_dock is not None:
            _assert_no_overlap(db, new_dock, start, end, exclude_id=appt.id)
    for field in ("dock_id", "yard_id", "trailer_number", "trailer_type", "notes"):
        value = getattr(data, field)
        if value is not None:
            setattr(appt, field, value)
    if data.scheduled_start is not None:
        appt.scheduled_start = ensure_aware(data.scheduled_start)
    if data.scheduled_end is not None:
        appt.scheduled_end = ensure_aware(data.scheduled_end)
    return appt


def _assert_no_overlap(
    db: Session, dock_id: int, start: datetime, end: datetime, *, exclude_id: int | None
) -> None:
    stmt = select(Appointment).where(
        Appointment.dock_id == dock_id,
        Appointment.scheduled_start < end,
        Appointment.scheduled_end > start,
        Appointment.status.not_in(list(TERMINAL_STATUSES)),
    )
    if exclude_id is not None:
        stmt = stmt.where(Appointment.id != exclude_id)
    existing = db.scalars(stmt).first()
    if existing is not None:
        raise ConflictError(
            f"Appointment overlaps existing appointment {existing.id} on dock {dock_id}"
        )


def schedule_appointment(db: Session, appointment_id: int) -> Appointment:
    return _transition(db, appointment_id, AppointmentStatus.SCHEDULED.value)


def assign_dock(db: Session, appointment_id: int, dock_id: int | None = None) -> Appointment:
    appt = get_appointment(db, appointment_id)
    if dock_id is None:
        carrier = carrier_svc.get_carrier(db, appt.carrier_id)
        rule = dock_svc.find_matching_rule(
            db,
            carrier_id=carrier.id,
            operation=appt.operation,
            trailer_type=appt.trailer_type or None,
        )
        if rule is not None:
            dock_id = rule.dock_id
        else:
            dock = _first_available_dock(db, appt.operation)
            if dock is None:
                raise BusinessRuleError("No dock available for assignment")
            dock_id = dock.id
    dock_svc.get_dock(db, dock_id)
    dock = dock_svc.get_dock(db, dock_id)
    if not validate_dock_operation(dock, appt.operation):
        raise BusinessRuleError(
            f"Dock {dock.code} ({dock.dock_type}) does not support {appt.operation}"
        )
    _assert_no_overlap(db, dock_id, appt.scheduled_start, appt.scheduled_end, exclude_id=appt.id)
    appt.dock_id = dock_id
    appt.status = AppointmentStatus.ASSIGNED.value
    return appt


def cancel_appointment(db: Session, appointment_id: int) -> Appointment:
    return _transition(db, appointment_id, AppointmentStatus.CANCELLED.value)


def mark_no_show(db: Session, appointment_id: int) -> Appointment:
    return _transition(db, appointment_id, AppointmentStatus.NO_SHOW.value)


def complete_appointment(db: Session, appointment_id: int) -> Appointment:
    appt = _transition(db, appointment_id, AppointmentStatus.COMPLETED.value)
    appt.completed_at = ensure_aware(appt.completed_at) if appt.completed_at else _now()
    return appt


def _transition(db: Session, appointment_id: int, target: str) -> Appointment:
    appt = get_appointment(db, appointment_id)
    allowed = TRANSITIONS.get(appt.status, set())
    if target not in allowed:
        raise BusinessRuleError(f"Cannot transition appointment from {appt.status} to {target}")
    appt.status = target
    return appt


def _first_available_dock(db: Session, operation: str) -> Dock | None:
    docks = db.scalars(select(Dock).where(Dock.active.is_(True))).all()
    usable = [d for d in docks if d.dock_type in {"dual", operation}]
    for dock in usable:
        if not _dock_has_conflict(db, dock.id):
            return dock
    return usable[0] if usable else None


def _dock_has_conflict(db: Session, dock_id: int) -> bool:
    stmt = select(Appointment).where(
        Appointment.dock_id == dock_id,
        Appointment.status.in_(
            [
                AppointmentStatus.ASSIGNED.value,
                AppointmentStatus.CHECKED_IN.value,
                AppointmentStatus.AT_DOCK.value,
            ]
        ),
    )
    return db.scalars(stmt).first() is not None


def _now() -> datetime:
    from berth.timeutil import utcnow

    return utcnow()


def reschedule(
    db: Session, appointment_id: int, new_start: datetime, new_end: datetime
) -> Appointment:
    """Reschedule an appointment to a new time window."""
    appt = get_appointment(db, appointment_id)
    if appt.status in TERMINAL_STATUSES:
        raise BusinessRuleError(f"Cannot reschedule appointment in status {appt.status}")
    start = ensure_aware(new_start)
    end = ensure_aware(new_end)
    if end <= start:
        raise ValidationError("new end must be after new start")
    if appt.dock_id is not None:
        _assert_no_overlap(db, appt.dock_id, start, end, exclude_id=appt.id)
    appt.scheduled_start = start
    appt.scheduled_end = end
    return appt


def list_for_carrier(
    db: Session, carrier_id: int, *, status: str | None = None
) -> list[Appointment]:
    """List all appointments for a carrier, optionally filtered by status."""
    return list_appointments(db, carrier_id=carrier_id, status=status)


def count_by_status(db: Session) -> dict[str, int]:
    from sqlalchemy import func

    rows = db.execute(select(Appointment.status, func.count()).group_by(Appointment.status)).all()
    return {status: count for status, count in rows}


def appointment_duration_minutes(appt: Appointment) -> int:
    """Duration of the scheduled appointment window in minutes."""
    delta = ensure_aware(appt.scheduled_end) - ensure_aware(appt.scheduled_start)
    return int(delta.total_seconds() // 60)


def validate_dock_operation(dock: Dock, operation: str) -> bool:
    """Check that a dock supports the requested operation."""
    if dock.dock_type == "dual":
        return True
    return dock.dock_type == operation


def bulk_cancel(db: Session, appointment_ids: list[int]) -> int:
    """Cancel multiple appointments; returns the number cancelled."""
    count = 0
    for appointment_id in appointment_ids:
        appt = get_appointment(db, appointment_id)
        if appt.status in TERMINAL_STATUSES:
            continue
        appt.status = AppointmentStatus.CANCELLED.value
        count += 1
    return count


def find_by_trailer(db: Session, trailer_number: str) -> list[Appointment]:
    """Find appointments by (partial) trailer number."""
    like = f"%{trailer_number}%"
    stmt = select(Appointment).where(Appointment.trailer_number.ilike(like))
    return list(db.scalars(stmt))


def upcoming_appointments(db: Session, *, limit: int = 50) -> list[Appointment]:
    """List upcoming (non-terminal) appointments ordered by start time."""
    stmt = (
        select(Appointment)
        .where(Appointment.status.not_in(list(TERMINAL_STATUSES)))
        .order_by(Appointment.scheduled_start)
        .limit(limit)
    )
    return list(db.scalars(stmt))


def appointment_conflicts(db: Session, appointment_id: int) -> list[Appointment]:
    """List appointments that overlap the given appointment on the same dock."""
    appt = get_appointment(db, appointment_id)
    if appt.dock_id is None:
        return []
    stmt = select(Appointment).where(
        Appointment.dock_id == appt.dock_id,
        Appointment.id != appt.id,
        Appointment.scheduled_start < appt.scheduled_end,
        Appointment.scheduled_end > appt.scheduled_start,
        Appointment.status.not_in(list(TERMINAL_STATUSES)),
    )
    return list(db.scalars(stmt))


def list_paginated(
    db: Session,
    *,
    page: int = 1,
    per_page: int = 50,
    carrier_id: int | None = None,
    status: str | None = None,
) -> tuple[list[Appointment], int]:
    """Return a page of appointments plus the total count."""
    from berth.pagination import paginate

    stmt = select(Appointment).order_by(Appointment.scheduled_start)
    if carrier_id is not None:
        stmt = stmt.where(Appointment.carrier_id == carrier_id)
    if status is not None:
        stmt = stmt.where(Appointment.status == status)
    return paginate(db, stmt, page=page, per_page=per_page)


def checked_in_appointments(db: Session, *, carrier_id: int | None = None) -> list[Appointment]:
    stmt = select(Appointment).where(
        Appointment.status.in_(
            [AppointmentStatus.CHECKED_IN.value, AppointmentStatus.AT_DOCK.value]
        )
    )
    if carrier_id is not None:
        stmt = stmt.where(Appointment.carrier_id == carrier_id)
    return list(db.scalars(stmt))


def get_carrier(db: Session, carrier_id: int) -> Carrier:
    return carrier_svc.get_carrier(db, carrier_id)
