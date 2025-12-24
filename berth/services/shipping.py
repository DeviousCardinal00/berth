"""Shipping service: outbound load picking and confirmation."""

from __future__ import annotations

from itertools import count

from sqlalchemy import select
from sqlalchemy.orm import Session

from berth.errors import BusinessRuleError, NotFoundError, ValidationError
from berth.models import ShippingOrder, ShippingOrderLine, ShippingStatus, Sku

_order_counter = count(200001)


def _next_number() -> str:
    return f"SO-{next(_order_counter)}"


def list_orders(
    db: Session, *, carrier_id: int | None = None, status: str | None = None
) -> list[ShippingOrder]:
    stmt = select(ShippingOrder).order_by(ShippingOrder.created_at)
    if carrier_id is not None:
        stmt = stmt.where(ShippingOrder.carrier_id == carrier_id)
    if status is not None:
        stmt = stmt.where(ShippingOrder.status == status)
    return list(db.scalars(stmt))


def get_order(db: Session, order_id: int) -> ShippingOrder:
    order = db.get(ShippingOrder, order_id)
    if order is None:
        raise NotFoundError(f"Shipping order {order_id} not found")
    return order


def create_order(
    db: Session, *, carrier_id: int | None = None, bol_number: str = "", expected_pallets: int = 0
) -> ShippingOrder:
    order = ShippingOrder(
        order_number=_next_number(),
        carrier_id=carrier_id,
        bol_number=bol_number,
        expected_pallets=expected_pallets,
        status=ShippingStatus.DRAFT.value,
    )
    db.add(order)
    db.flush()
    return order


def add_line(
    db: Session, order_id: int, *, sku_id: int, expected_quantity: int
) -> ShippingOrderLine:
    order = get_order(db, order_id)
    if order.status != ShippingStatus.DRAFT.value:
        raise BusinessRuleError(f"Cannot add lines to order in status {order.status}")
    sku = db.get(Sku, sku_id)
    if sku is None:
        raise NotFoundError(f"SKU {sku_id} not found")
    if expected_quantity < 0:
        raise ValidationError("expected_quantity must be non-negative")
    line = ShippingOrderLine(
        order_id=order.id, sku_id=sku_id, expected_quantity=expected_quantity
    )
    db.add(line)
    db.flush()
    return line


def start_picking(db: Session, order_id: int) -> ShippingOrder:
    return _transition(db, order_id, ShippingStatus.PICKING.value, from_={ShippingStatus.DRAFT.value})


def ship_line(db: Session, order_id: int, line_id: int, quantity: int) -> ShippingOrderLine:
    order = get_order(db, order_id)
    if order.status not in {ShippingStatus.PICKING.value, ShippingStatus.STAGED.value}:
        raise BusinessRuleError(f"Cannot ship against order in status {order.status}")
    line = db.get(ShippingOrderLine, line_id)
    if line is None or line.order_id != order.id:
        raise NotFoundError(f"Line {line_id} not found on order {order_id}")
    if quantity < 0:
        raise ValidationError("quantity must be non-negative")
    if line.shipped_quantity + quantity > line.expected_quantity:
        raise BusinessRuleError("Shipped quantity exceeds expected quantity")
    line.shipped_quantity += quantity
    return line


def stage(db: Session, order_id: int) -> ShippingOrder:
    order = get_order(db, order_id)
    if order.status not in {ShippingStatus.PICKING.value, ShippingStatus.DRAFT.value}:
        raise BusinessRuleError(f"Cannot stage order in status {order.status}")
    for line in order.lines:
        if line.shipped_quantity < line.expected_quantity:
            raise BusinessRuleError(
                f"Line {line.id} has not been fully picked"
            )
    order.status = ShippingStatus.STAGED.value
    return order


def mark_shipped(db: Session, order_id: int) -> ShippingOrder:
    order = get_order(db, order_id)
    if order.status not in {ShippingStatus.STAGED.value, ShippingStatus.AT_DOCK.value}:
        raise BusinessRuleError(f"Cannot ship order in status {order.status}")
    order.status = ShippingStatus.SHIPPED.value
    order.shipped_pallets = order.expected_pallets
    return order


def _transition(
    db: Session, order_id: int, target: str, *, from_: set[str]
) -> ShippingOrder:
    order = get_order(db, order_id)
    if order.status not in from_:
        raise BusinessRuleError(
            f"Cannot move order from {order.status} to {target}"
        )
    order.status = target
    return order


def mark_at_dock(db: Session, order_id: int) -> ShippingOrder:
    return _transition(db, order_id, ShippingStatus.AT_DOCK.value, from_={ShippingStatus.STAGED.value})


def generate_bol_number(db: Session, order_id: int) -> ShippingOrder:
    """Generate a Bill of Lading number for a shipping order."""
    order = get_order(db, order_id)
    if order.bol_number:
        return order
    order.bol_number = f"BOL-{order.id:07d}"
    return order


def cancel_orders(db: Session, order_id: int) -> ShippingOrder:
    """Cancel a shipping order that has not yet shipped."""
    order = get_order(db, order_id)
    if order.status == ShippingStatus.SHIPPED.value:
        raise BusinessRuleError("Cannot cancel a shipped order")
    order.status = ShippingStatus.CANCELLED.value
    return order


def open_orders(db: Session, *, carrier_id: int | None = None) -> list[ShippingOrder]:
    """List non-terminal (open) shipping orders."""
    stmt = select(ShippingOrder).where(
        ShippingOrder.status.not_in([ShippingStatus.SHIPPED.value, ShippingStatus.CANCELLED.value])
    )
    if carrier_id is not None:
        stmt = stmt.where(ShippingOrder.carrier_id == carrier_id)
    return list(db.scalars(stmt))


def shipped_totals(db: Session) -> dict[str, int]:
    """Count of shipped pallets per carrier."""
    from sqlalchemy import func

    from berth.models import Carrier

    rows = db.execute(
        select(Carrier.name, func.coalesce(func.sum(ShippingOrder.shipped_pallets), 0))
        .join(ShippingOrder, ShippingOrder.carrier_id == Carrier.id)
        .where(ShippingOrder.status == ShippingStatus.SHIPPED.value)
        .group_by(Carrier.name)
    ).all()
    return {name: int(total) for name, total in rows}


def order_count(db: Session, *, status: str | None = None) -> int:
    """Count shipping orders, optionally by status."""
    from sqlalchemy import func

    stmt = select(func.count()).select_from(ShippingOrder)
    if status is not None:
        stmt = stmt.where(ShippingOrder.status == status)
    return db.execute(stmt).scalar_one()


def shipped_units_by_sku(db: Session, order_id: int) -> dict[int, int]:
    """Map of sku_id -> total shipped quantity for an order."""
    order = get_order(db, order_id)
    result: dict[int, int] = {}
    for line in order.lines:
        result[line.sku_id] = result.get(line.sku_id, 0) + line.shipped_quantity
    return result


def total_expected_units(db: Session, order_id: int) -> int:
    """Sum of expected quantities across all lines."""
    order = get_order(db, order_id)
    return sum(ln.expected_quantity for ln in order.lines)
