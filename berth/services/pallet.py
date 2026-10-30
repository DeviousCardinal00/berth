"""Pallet and SKU management."""

from __future__ import annotations

from itertools import count

from sqlalchemy import select
from sqlalchemy.orm import Session

from berth.errors import ConflictError, NotFoundError, ValidationError
from berth.models import Pallet, Sku

_pallet_counter = count(1)


def list_skus(db: Session, *, active_only: bool = False) -> list[Sku]:
    stmt = select(Sku).order_by(Sku.sku)
    if active_only:
        stmt = stmt.where(Sku.active.is_(True))
    return list(db.scalars(stmt))


def get_sku(db: Session, sku_id: int) -> Sku:
    sku = db.get(Sku, sku_id)
    if sku is None:
        raise NotFoundError(f"SKU {sku_id} not found")
    return sku


def get_sku_by_code(db: Session, code: str) -> Sku | None:
    return db.scalar(select(Sku).where(Sku.sku == code))


def create_sku(
    db: Session,
    *,
    sku: str,
    description: str = "",
    unit_of_measure: str = "EA",
    weight_kg: float = 0.0,
) -> Sku:
    if get_sku_by_code(db, sku) is not None:
        raise ConflictError(f"SKU {sku} already exists")
    item = Sku(
        sku=sku,
        description=description,
        unit_of_measure=unit_of_measure,
        weight_kg=weight_kg,
    )
    db.add(item)
    db.flush()
    return item


def list_pallets(
    db: Session, *, sku_id: int | None = None, status: str | None = None
) -> list[Pallet]:
    stmt = select(Pallet).order_by(Pallet.pallet_number)
    if sku_id is not None:
        stmt = stmt.where(Pallet.sku_id == sku_id)
    if status is not None:
        stmt = stmt.where(Pallet.status == status)
    return list(db.scalars(stmt))


def get_pallet(db: Session, pallet_id: int) -> Pallet:
    pallet = db.get(Pallet, pallet_id)
    if pallet is None:
        raise NotFoundError(f"Pallet {pallet_id} not found")
    return pallet


def create_pallet(db: Session, *, sku_id: int | None = None, quantity: int = 0) -> Pallet:
    sku = db.get(Sku, sku_id) if sku_id is not None else None
    if sku_id is not None and sku is None:
        raise NotFoundError(f"SKU {sku_id} not found")
    if quantity < 0:
        raise ValidationError("quantity must be non-negative")
    number = f"PLT-{next(_pallet_counter):07d}"
    pallet = Pallet(pallet_number=number, sku_id=sku_id, quantity=quantity)
    db.add(pallet)
    db.flush()
    return pallet


def set_pallet_status(db: Session, pallet_id: int, status: str) -> Pallet:
    pallet = get_pallet(db, pallet_id)
    valid = {"created", "staged", "loaded", "shipped", "received"}
    if status not in valid:
        raise ValidationError(f"status must be one of {sorted(valid)}")
    pallet.status = status
    return pallet


def total_pallets(db: Session, *, sku_id: int | None = None) -> int:
    return len(list_pallets(db, sku_id=sku_id))


def deactivate_sku(db: Session, sku_id: int) -> Sku:
    """Mark a SKU as inactive (no longer orderable)."""
    sku = get_sku(db, sku_id)
    sku.active = False
    return sku


def assign_location(db: Session, pallet_id: int, location_id: int) -> Pallet:
    """Assign a pallet to a stock location."""
    pallet = get_pallet(db, pallet_id)
    pallet.location_id = location_id
    return pallet


def clear_location(db: Session, pallet_id: int) -> Pallet:
    """Remove a pallet's location assignment."""
    pallet = get_pallet(db, pallet_id)
    pallet.location_id = None
    return pallet


def pallets_in_location(db: Session, location_id: int) -> list[Pallet]:
    """List pallets at a given stock location."""
    return list(db.scalars(select(Pallet).where(Pallet.location_id == location_id)))


def total_pallet_quantity(db: Session, *, sku_id: int | None = None) -> int:
    """Sum of pallet quantities, optionally for a single SKU."""
    pallets = list_pallets(db, sku_id=sku_id)
    return sum(p.quantity for p in pallets)
