"""Yard service and yard-bay management."""

from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.orm import Session

from berth.errors import ConflictError, NotFoundError
from berth.models import Yard, YardBay
from berth.schemas.yard import YardCreate


def list_yards(db: Session, *, active_only: bool = False) -> list[Yard]:
    stmt = select(Yard).order_by(Yard.code)
    if active_only:
        stmt = stmt.where(Yard.active.is_(True))
    return list(db.scalars(stmt))


def get_yard(db: Session, yard_id: int) -> Yard:
    yard = db.get(Yard, yard_id)
    if yard is None:
        raise NotFoundError(f"Yard {yard_id} not found")
    return yard


def get_yard_by_code(db: Session, code: str) -> Yard | None:
    return db.scalar(select(Yard).where(Yard.code == code.upper()))


def create_yard(db: Session, data: YardCreate) -> Yard:
    if get_yard_by_code(db, data.code) is not None:
        raise ConflictError(f"Yard code {data.code} already exists")
    yard = Yard(
        code=data.code.upper(),
        name=data.name,
        capacity_bays=data.capacity_bays,
        active=data.active,
    )
    db.add(yard)
    db.flush()
    return yard


def delete_yard(db: Session, yard_id: int) -> None:
    yard = get_yard(db, yard_id)
    db.delete(yard)


def add_bay(db: Session, yard_id: int, bay_number: str) -> YardBay:
    yard = get_yard(db, yard_id)
    for bay in yard.bays:
        if bay.bay_number == bay_number:
            raise ConflictError(f"Bay {bay_number} already exists in yard {yard.code}")
    bay = YardBay(yard_id=yard.id, bay_number=bay_number)
    db.add(bay)
    db.flush()
    return bay


def assign_trailer_to_bay(db: Session, bay_id: int, trailer_number: str) -> YardBay:
    bay = db.get(YardBay, bay_id)
    if bay is None:
        raise NotFoundError(f"Yard bay {bay_id} not found")
    if bay.occupied:
        raise ConflictError(f"Bay {bay.bay_number} is already occupied")
    bay.occupied = True
    bay.current_trailer_number = trailer_number
    return bay


def release_bay(db: Session, bay_id: int) -> YardBay:
    bay = db.get(YardBay, bay_id)
    if bay is None:
        raise NotFoundError(f"Yard bay {bay_id} not found")
    bay.occupied = False
    bay.current_trailer_number = ""
    return bay


def available_bays(db: Session, yard_id: int) -> int:
    yard = get_yard(db, yard_id)
    return sum(1 for b in yard.bays if not b.occupied)


def space_available(db: Session, yard_id: int) -> bool:
    return available_bays(db, yard_id) > 0


def occupancy_percent(db: Session, yard_id: int) -> float:
    """Percentage of bays currently occupied (0-100)."""
    yard = get_yard(db, yard_id)
    total = len(yard.bays)
    if total == 0:
        return 0.0
    occupied = sum(1 for b in yard.bays if b.occupied)
    return round(occupied * 100.0 / total, 2)


def find_trailer(db: Session, yard_id: int, trailer_number: str) -> YardBay | None:
    """Locate the bay holding a given trailer in a yard."""
    yard = get_yard(db, yard_id)
    for bay in yard.bays:
        if bay.current_trailer_number == trailer_number:
            return bay
    return None


def occupied_bays(db: Session, yard_id: int) -> list[YardBay]:
    """List occupied bays in a yard."""
    yard = get_yard(db, yard_id)
    return [b for b in yard.bays if b.occupied]


def is_at_capacity(db: Session, yard_id: int) -> bool:
    """True if every bay in the yard is occupied."""
    yard = get_yard(db, yard_id)
    if not yard.bays:
        return False
    return all(b.occupied for b in yard.bays)


def bay_count(db: Session, yard_id: int) -> int:
    """Total number of bays in a yard."""
    yard = get_yard(db, yard_id)
    return len(yard.bays)


def list_by_code(db: Session, code: str | None = None) -> list[Yard]:
    """List yards, optionally filtered by partial code match."""
    stmt = select(Yard).order_by(Yard.code)
    if code:
        stmt = stmt.where(Yard.code.ilike(f"%{code}%"))
    return list(db.scalars(stmt))
