"""Cost service: business logic for cost centers and chargeback entries."""

from __future__ import annotations

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from berth.errors import ConflictError, NotFoundError
from berth.models import AuditLog
from berth.models.cost import CostCenter, CostEntry
from berth.schemas.cost import CostCenterCreate, CostCenterUpdate, CostEntryCreate


def list_centers(db: Session, active_only: bool = False) -> list[CostCenter]:
    stmt = select(CostCenter).order_by(CostCenter.code)
    if active_only:
        stmt = stmt.where(CostCenter.active.is_(True))
    return list(db.scalars(stmt))


def get_center(db: Session, center_id: int) -> CostCenter:
    center = db.get(CostCenter, center_id)
    if center is None:
        raise NotFoundError(f"Cost center {center_id} not found")
    return center


def get_center_by_code(db: Session, code: str) -> CostCenter | None:
    return db.scalar(select(CostCenter).where(CostCenter.code == code))


def create_center(
    db: Session, data: CostCenterCreate, *, user_id: int | None = None
) -> CostCenter:
    if get_center_by_code(db, data.code) is not None:
        raise ConflictError(f"Cost center code {data.code} already exists")
    center = CostCenter(
        code=data.code,
        name=data.name,
        gl_account=data.gl_account,
        active=data.active,
    )
    db.add(center)
    db.flush()
    _audit(db, "create", "cost_center", center.id, user_id, {"code": center.code})
    return center


def update_center(
    db: Session, center_id: int, data: CostCenterUpdate, *, user_id: int | None = None
) -> CostCenter:
    center = get_center(db, center_id)
    changes: dict = {}
    for field in ("name", "gl_account", "active"):
        value = getattr(data, field)
        if value is not None:
            old = getattr(center, field)
            if value != old:
                setattr(center, field, value)
                changes[field] = {"from": old, "to": value}
    if changes:
        _audit(db, "update", "cost_center", center.id, user_id, changes)
    return center


def set_center_active(
    db: Session, center_id: int, active: bool, *, user_id: int | None = None
) -> CostCenter:
    center = get_center(db, center_id)
    center.active = active
    _audit(db, "set_active", "cost_center", center.id, user_id, {"active": active})
    return center


def list_entries(db: Session, center_id: int) -> list[CostEntry]:
    get_center(db, center_id)
    return list(
        db.scalars(
            select(CostEntry)
            .where(CostEntry.center_id == center_id)
            .order_by(CostEntry.id)
        )
    )


def add_entry(
    db: Session, data: CostEntryCreate, *, user_id: int | None = None
) -> CostEntry:
    get_center(db, data.center_id)
    entry = CostEntry(
        center_id=data.center_id,
        appointment_id=data.appointment_id,
        description=data.description,
        amount_minor=data.amount_minor,
        entry_date=data.entry_date,
    )
    db.add(entry)
    db.flush()
    _audit(
        db,
        "add_entry",
        "cost_entry",
        entry.id,
        user_id,
        {"center_id": entry.center_id, "amount_minor": entry.amount_minor},
    )
    return entry


def get_entry(db: Session, entry_id: int) -> CostEntry:
    entry = db.get(CostEntry, entry_id)
    if entry is None:
        raise NotFoundError(f"Cost entry {entry_id} not found")
    return entry


def post_entry(db: Session, entry_id: int, *, user_id: int | None = None) -> CostEntry:
    entry = get_entry(db, entry_id)
    entry.posted = True
    _audit(db, "post", "cost_entry", entry.id, user_id, {"entry_id": entry.id})
    return entry


def post_all(db: Session, center_id: int, *, user_id: int | None = None) -> int:
    get_center(db, center_id)
    rows = db.execute(
        select(CostEntry).where(
            CostEntry.center_id == center_id, CostEntry.posted.is_(False)
        )
    ).scalars()
    count = 0
    for entry in rows:
        entry.posted = True
        count += 1
    if count:
        _audit(db, "post_all", "cost_center", center_id, user_id, {"count": count})
    return count


def center_totals(db: Session) -> dict[str, int]:
    rows = db.execute(
        select(CostCenter.code, func.coalesce(func.sum(CostEntry.amount_minor), 0))
        .join(CostEntry, CostEntry.center_id == CostCenter.id)
        .group_by(CostCenter.code)
    ).all()
    return {code: int(total) for code, total in rows}


def unposted_entries(db: Session) -> int:
    return db.scalar(
        select(func.count()).select_from(CostEntry).where(CostEntry.posted.is_(False))
    )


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
