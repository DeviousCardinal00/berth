"""Dock service and dock-assignment rule logic."""

from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.orm import Session

from berth.errors import ConflictError, NotFoundError, ValidationError
from berth.models import Appointment, Dock, DockAssignmentRule
from berth.schemas.dock import DockAssignmentRuleCreate, DockCreate, DockUpdate
from berth.timeutil import ensure_aware

VALID_DOCK_TYPES = {"receiving", "shipping", "dual"}


def list_docks(db: Session, *, active_only: bool = False) -> list[Dock]:
    stmt = select(Dock).order_by(Dock.code)
    if active_only:
        stmt = stmt.where(Dock.active.is_(True))
    return list(db.scalars(stmt))


def get_dock(db: Session, dock_id: int) -> Dock:
    dock = db.get(Dock, dock_id)
    if dock is None:
        raise NotFoundError(f"Dock {dock_id} not found")
    return dock


def get_dock_by_code(db: Session, code: str) -> Dock | None:
    return db.scalar(select(Dock).where(Dock.code == code.upper()))


def create_dock(db: Session, data: DockCreate) -> Dock:
    if data.dock_type not in VALID_DOCK_TYPES:
        raise ValidationError(f"dock_type must be one of {sorted(VALID_DOCK_TYPES)}")
    if get_dock_by_code(db, data.code) is not None:
        raise ConflictError(f"Dock code {data.code} already exists")
    dock = Dock(
        code=data.code.upper(),
        name=data.name,
        dock_type=data.dock_type,
        allow_live_unload=data.allow_live_unload,
        allow_drop=data.allow_drop,
        active=data.active,
    )
    db.add(dock)
    db.flush()
    return dock


def update_dock(db: Session, dock_id: int, data: DockUpdate) -> Dock:
    dock = get_dock(db, dock_id)
    for field in ("name", "dock_type", "allow_live_unload", "allow_drop", "active"):
        value = getattr(data, field)
        if value is not None:
            if field == "dock_type" and value not in VALID_DOCK_TYPES:
                raise ValidationError(f"dock_type must be one of {sorted(VALID_DOCK_TYPES)}")
            setattr(dock, field, value)
    return dock


def delete_dock(db: Session, dock_id: int) -> None:
    dock = get_dock(db, dock_id)
    db.delete(dock)


def add_assignment_rule(
    db: Session, data: DockAssignmentRuleCreate
) -> DockAssignmentRule:
    get_dock(db, data.dock_id)
    rule = DockAssignmentRule(
        dock_id=data.dock_id,
        carrier_id=data.carrier_id,
        operation=data.operation,
        trailer_type=data.trailer_type,
        priority=data.priority,
        enabled=data.enabled,
    )
    db.add(rule)
    db.flush()
    return rule


def list_assignment_rules(db: Session, *, dock_id: int | None = None) -> list[DockAssignmentRule]:
    stmt = select(DockAssignmentRule).order_by(DockAssignmentRule.priority.desc())
    if dock_id is not None:
        stmt = stmt.where(DockAssignmentRule.dock_id == dock_id)
    return list(db.scalars(stmt))


def delete_assignment_rule(db: Session, rule_id: int) -> None:
    rule = db.get(DockAssignmentRule, rule_id)
    if rule is None:
        raise NotFoundError(f"Assignment rule {rule_id} not found")
    db.delete(rule)


def toggle_assignment_rule(db: Session, rule_id: int, enabled: bool) -> DockAssignmentRule:
    rule = db.get(DockAssignmentRule, rule_id)
    if rule is None:
        raise NotFoundError(f"Assignment rule {rule_id} not found")
    rule.enabled = enabled
    return rule


def find_matching_rule(
    db: Session,
    *,
    carrier_id: int | None = None,
    operation: str | None = None,
    trailer_type: str | None = None,
    dock_id: int | None = None,
) -> DockAssignmentRule | None:
    """Find the highest-priority enabled rule that matches the appointment."""
    rules = list_assignment_rules(db, dock_id=dock_id)
    for rule in rules:
        if not rule.enabled:
            continue
        if rule.carrier_id is not None and rule.carrier_id != carrier_id:
            continue
        if rule.operation is not None and rule.operation != operation:
            continue
        if rule.trailer_type is not None and rule.trailer_type != trailer_type:
            continue
        return rule
    return None


def is_dock_free(db: Session, dock_id: int, start, end) -> bool:
    """Return True if a dock has no non-terminal appointment in the window."""
    appointment_statuses = [
        "requested", "scheduled", "assigned", "checked_in", "at_dock"
    ]
    s = ensure_aware(start)
    e = ensure_aware(end)
    stmt = select(Appointment).where(
        Appointment.dock_id == dock_id,
        Appointment.scheduled_start < e,
        Appointment.scheduled_end > s,
        Appointment.status.in_(appointment_statuses),
    )
    return db.scalars(stmt).first() is None


def docks_for_operation(db: Session, operation: str) -> list[Dock]:
    """List active docks that can serve the given operation."""
    docks = db.scalars(select(Dock).where(Dock.active.is_(True))).all()
    return [d for d in docks if d.dock_type in {"dual", operation}]


def dock_type_counts(db: Session) -> dict[str, int]:
    """Count docks by dock_type."""
    from sqlalchemy import func

    rows = db.execute(
        select(Dock.dock_type, func.count()).group_by(Dock.dock_type)
    ).all()
    return {dock_type: count for dock_type, count in rows}


def assignment_rule_count(db: Session, *, dock_id: int | None = None) -> int:
    """Count assignment rules, optionally for a single dock."""
    from sqlalchemy import func

    stmt = select(func.count()).select_from(DockAssignmentRule)
    if dock_id is not None:
        stmt = stmt.where(DockAssignmentRule.dock_id == dock_id)
    return db.execute(stmt).scalar_one()
