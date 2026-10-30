"""Dispatch service: business logic for plans and load stops."""

from __future__ import annotations

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from berth.errors import ConflictError, NotFoundError
from berth.models import AuditLog
from berth.models.dispatch import DispatchPlan, LoadStop
from berth.schemas.dispatch import (
    DispatchPlanCreate,
    DispatchPlanUpdate,
    LoadStopCreate,
)
from berth.timeutil import utcnow


def list_plans(db: Session, *, status: str | None = None) -> list[DispatchPlan]:
    stmt = select(DispatchPlan).order_by(DispatchPlan.plan_number)
    if status:
        stmt = stmt.where(DispatchPlan.status == status)
    return list(db.scalars(stmt))


def get_plan(db: Session, plan_id: int) -> DispatchPlan:
    plan = db.get(DispatchPlan, plan_id)
    if plan is None:
        raise NotFoundError(f"Dispatch plan {plan_id} not found")
    return plan


def get_plan_by_number(db: Session, plan_number: str) -> DispatchPlan | None:
    return db.scalar(
        select(DispatchPlan).where(DispatchPlan.plan_number == plan_number)
    )


def create_plan(
    db: Session, data: DispatchPlanCreate, *, user_id: int | None = None
) -> DispatchPlan:
    if get_plan_by_number(db, data.plan_number) is not None:
        raise ConflictError(f"Plan {data.plan_number} already exists")
    plan = DispatchPlan(
        plan_number=data.plan_number,
        carrier_id=data.carrier_id,
        driver_id=data.driver_id,
        equipment_id=data.equipment_id,
        status=data.status,
        planned_departure=data.planned_departure,
        planned_arrival=data.planned_arrival,
        origin=data.origin,
        destination=data.destination,
        total_distance_km=data.total_distance_km,
        notes=data.notes,
    )
    db.add(plan)
    db.flush()
    _audit(db, "create", "dispatch_plan", plan.id, user_id, {"plan_number": plan.plan_number})
    return plan


def update_plan(
    db: Session, plan_id: int, data: DispatchPlanUpdate, *, user_id: int | None = None
) -> DispatchPlan:
    plan = get_plan(db, plan_id)
    changes: dict = {}
    for field in (
        "carrier_id",
        "driver_id",
        "equipment_id",
        "status",
        "planned_departure",
        "planned_arrival",
        "origin",
        "destination",
        "total_distance_km",
        "notes",
    ):
        value = getattr(data, field)
        if value is not None:
            old = getattr(plan, field)
            if value != old:
                setattr(plan, field, value)
                changes[field] = {"from": old, "to": value}
    if changes:
        _audit(db, "update", "dispatch_plan", plan.id, user_id, changes)
    return plan


def update_plan_status(
    db: Session, plan_id: int, status: str, *, user_id: int | None = None
) -> DispatchPlan:
    plan = get_plan(db, plan_id)
    plan.status = status
    _audit(db, "set_status", "dispatch_plan", plan.id, user_id, {"status": status})
    return plan


def add_stop(
    db: Session, plan_id: int, data: LoadStopCreate, *, user_id: int | None = None
) -> LoadStop:
    plan = get_plan(db, plan_id)
    max_seq = db.scalar(
        select(func.max(LoadStop.stop_sequence)).where(LoadStop.plan_id == plan_id)
    )
    next_seq = 0 if max_seq is None else max_seq + 1
    stop = LoadStop(
        plan_id=plan.id,
        stop_sequence=next_seq,
        location=data.location,
        appointment_id=data.appointment_id,
        action=data.action,
        scheduled_at=data.scheduled_at,
    )
    db.add(stop)
    db.flush()
    _audit(db, "add_stop", "dispatch_plan", plan.id, user_id, {"stop_id": stop.id})
    return stop


def complete_stop(
    db: Session, stop_id: int, *, user_id: int | None = None
) -> LoadStop:
    stop = db.get(LoadStop, stop_id)
    if stop is None:
        raise NotFoundError(f"Load stop {stop_id} not found")
    stop.completed = True
    stop.completed_at = utcnow()
    _audit(db, "complete_stop", "dispatch_plan", stop.plan_id, user_id, {"stop_id": stop_id})
    return stop


def plan_counts_by_status(db: Session) -> dict[str, int]:
    rows = db.execute(
        select(DispatchPlan.status, func.count()).group_by(DispatchPlan.status)
    ).all()
    return {status: count for status, count in rows}


def total_planned_distance(db: Session) -> int:
    total = db.scalar(select(func.sum(DispatchPlan.total_distance_km)))
    return int(total or 0)


def _audit(
    db: Session,
    action: str,
    entity_type: str,
    entity_id: int,
    user_id: int | None,
    changes: dict,
) -> None:
    log = AuditLog(
        entity_type=entity_type, entity_id=entity_id, action=action, user_id=user_id
    )
    log.set_changes(changes)
    db.add(log)
