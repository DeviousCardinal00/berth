"""Gate service: truck check-in and check-out at the facility."""

from __future__ import annotations

from datetime import datetime

from sqlalchemy.orm import Session

from berth.errors import BusinessRuleError
from berth.models import Appointment, AppointmentStatus
from berth.services import appointment as appt_svc
from berth.timeutil import ensure_aware, utcnow


def check_in(db: Session, appointment_id: int, *, at: datetime | None = None) -> Appointment:
    appt = appt_svc.get_appointment(db, appointment_id)
    if appt.status == AppointmentStatus.CANCELLED.value:
        raise BusinessRuleError("Cannot check in a cancelled appointment")
    if appt.status == AppointmentStatus.COMPLETED.value:
        raise BusinessRuleError("Appointment already completed")
    if (
        appt.status == AppointmentStatus.CHECKED_IN.value
        or appt.status == AppointmentStatus.AT_DOCK.value
    ):
        raise BusinessRuleError("Appointment already checked in")
    if appt.dock_id is None:
        appt_svc.assign_dock(db, appointment_id)
    appt.status = AppointmentStatus.CHECKED_IN.value
    appt.checked_in_at = ensure_aware(at) if at is not None else utcnow()
    return appt


def arrive_at_dock(db: Session, appointment_id: int, *, at: datetime | None = None) -> Appointment:
    appt = appt_svc.get_appointment(db, appointment_id)
    if appt.status != AppointmentStatus.CHECKED_IN.value:
        raise BusinessRuleError(f"Cannot arrive at dock from status {appt.status}")
    appt.status = AppointmentStatus.AT_DOCK.value
    return appt


def check_out(db: Session, appointment_id: int, *, at: datetime | None = None) -> Appointment:
    appt = appt_svc.get_appointment(db, appointment_id)
    if appt.status not in {AppointmentStatus.CHECKED_IN.value, AppointmentStatus.AT_DOCK.value}:
        raise BusinessRuleError(f"Cannot check out from status {appt.status}")
    appt.status = AppointmentStatus.COMPLETED.value
    appt.checked_out_at = ensure_aware(at) if at is not None else utcnow()
    appt.completed_at = appt.checked_out_at
    return appt


def checked_in_since(db: Session, since: datetime) -> list[Appointment]:
    """List appointments on-site (checked in) for staging/query purposes."""
    threshold = ensure_aware(since)
    return [
        a
        for a in appt_svc.checked_in_appointments(db)
        if a.checked_in_at is not None and a.checked_in_at >= threshold
    ]


def dwell_minutes(appt: Appointment, *, now: datetime | None = None) -> int:
    """Minutes a truck has been on-site (checked in -> now)."""
    if appt.checked_in_at is None:
        return 0
    end = ensure_aware(now) if now is not None else utcnow()
    delta = end - ensure_aware(appt.checked_in_at)
    return max(0, int(delta.total_seconds() // 60))


def verify_trailer(db: Session, appointment_id: int, trailer_number: str) -> bool:
    """Check that a trailer number matches the appointment's expected trailer."""
    appt = appt_svc.get_appointment(db, appointment_id)
    if not appt.trailer_number:
        return True
    return appt.trailer_number.strip().upper() == trailer_number.strip().upper()


def check_in_with_trailer(
    db: Session, appointment_id: int, trailer_number: str, *, at: datetime | None = None
) -> Appointment:
    """Check in a truck, verifying the trailer number matches expectations."""
    appt = appt_svc.get_appointment(db, appointment_id)
    if not verify_trailer(db, appointment_id, trailer_number):
        raise BusinessRuleError(
            f"Trailer {trailer_number} does not match expected {appt.trailer_number}"
        )
    return check_in(db, appointment_id, at=at)
