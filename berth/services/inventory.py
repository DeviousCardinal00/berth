"""Inventory moves and stock-location management."""

from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.orm import Session

from berth.errors import ConflictError, NotFoundError, ValidationError
from berth.models import InventoryMove, Sku, StockLocation


def list_locations(db: Session) -> list[StockLocation]:
    return list(db.scalars(select(StockLocation).order_by(StockLocation.code)))


def get_location(db: Session, location_id: int) -> StockLocation:
    loc = db.get(StockLocation, location_id)
    if loc is None:
        raise NotFoundError(f"Location {location_id} not found")
    return loc


def get_location_by_code(db: Session, code: str) -> StockLocation | None:
    return db.scalar(select(StockLocation).where(StockLocation.code == code))


def create_location(
    db: Session, *, code: str, name: str = "", location_type: str = "rack"
) -> StockLocation:
    if get_location_by_code(db, code) is not None:
        raise ConflictError(f"Location {code} already exists")
    loc = StockLocation(code=code, name=name, location_type=location_type)
    db.add(loc)
    db.flush()
    return loc


def record_move(
    db: Session,
    *,
    sku_id: int,
    from_location_id: int | None,
    to_location_id: int | None,
    quantity: int,
    move_type: str = "internal",
    reference: str = "",
) -> InventoryMove:
    sku = db.get(Sku, sku_id)
    if sku is None:
        raise NotFoundError(f"SKU {sku_id} not found")
    if quantity <= 0:
        raise ValidationError("quantity must be positive")
    if from_location_id is None and to_location_id is None:
        raise ValidationError("move must have a from or to location")
    if from_location_id is not None:
        get_location(db, from_location_id)
    if to_location_id is not None:
        get_location(db, to_location_id)
    move = InventoryMove(
        sku_id=sku_id,
        from_location_id=from_location_id,
        to_location_id=to_location_id,
        quantity=quantity,
        move_type=move_type,
        reference=reference,
    )
    db.add(move)
    db.flush()
    return move


def list_moves(
    db: Session, *, sku_id: int | None = None, location_id: int | None = None
) -> list[InventoryMove]:
    stmt = select(InventoryMove).order_by(InventoryMove.created_at)
    if sku_id is not None:
        stmt = stmt.where(InventoryMove.sku_id == sku_id)
    if location_id is not None:
        stmt = stmt.where(
            (InventoryMove.from_location_id == location_id)
            | (InventoryMove.to_location_id == location_id)
        )
    return list(db.scalars(stmt))


def on_hand(db: Session, sku_id: int, location_id: int) -> int:
    """Net quantity of a SKU at a location (receipts - issues)."""
    receivals = db.scalars(
        select(InventoryMove).where(
            InventoryMove.sku_id == sku_id,
            InventoryMove.to_location_id == location_id,
        )
    ).all()
    issues = db.scalars(
        select(InventoryMove).where(
            InventoryMove.sku_id == sku_id,
            InventoryMove.from_location_id == location_id,
        )
    ).all()
    return sum(m.quantity for m in receivals) - sum(m.quantity for m in issues)


def location_summary(db: Session, location_id: int) -> dict[str, int]:
    """Total quantity held at a location, broken down by SKU."""
    get_location(db, location_id)
    moves = list_moves(db, location_id=location_id)
    totals: dict[str, int] = {}
    for move in moves:
        sku_id = move.sku_id or 0
        if move.to_location_id == location_id:
            totals[sku_id] = totals.get(sku_id, 0) + move.quantity
        if move.from_location_id == location_id:
            totals[sku_id] = totals.get(sku_id, 0) - move.quantity
    return {str(k): v for k, v in totals.items() if v != 0}


def reverse_move(db: Session, move_id: int) -> InventoryMove:
    """Reverse a move by creating an opposite-direction compensating move."""
    move = db.get(InventoryMove, move_id)
    if move is None:
        raise NotFoundError(f"Inventory move {move_id} not found")
    compensating = InventoryMove(
        sku_id=move.sku_id,
        from_location_id=move.to_location_id,
        to_location_id=move.from_location_id,
        quantity=move.quantity,
        move_type="reversal",
        reference=f"reverse:{move.id}",
    )
    db.add(compensating)
    db.flush()
    return compensating


def move_count(db: Session, *, sku_id: int | None = None) -> int:
    from sqlalchemy import func

    stmt = select(func.count()).select_from(InventoryMove)
    if sku_id is not None:
        stmt = stmt.where(InventoryMove.sku_id == sku_id)
    return db.execute(stmt).scalar_one()
