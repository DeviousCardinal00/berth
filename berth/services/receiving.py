"""Receiving service: inbound load receipt against purchase expectations."""

from __future__ import annotations

from itertools import count

from sqlalchemy import select
from sqlalchemy.orm import Session

from berth.errors import BusinessRuleError, NotFoundError, ValidationError
from berth.models import ReceivingOrder, ReceivingOrderLine, ReceivingStatus, Sku

_order_counter = count(100001)


def _next_number() -> str:
    return f"RO-{next(_order_counter)}"


def list_orders(
    db: Session, *, carrier_id: int | None = None, status: str | None = None
) -> list[ReceivingOrder]:
    stmt = select(ReceivingOrder).order_by(ReceivingOrder.created_at)
    if carrier_id is not None:
        stmt = stmt.where(ReceivingOrder.carrier_id == carrier_id)
    if status is not None:
        stmt = stmt.where(ReceivingOrder.status == status)
    return list(db.scalars(stmt))


def get_order(db: Session, order_id: int) -> ReceivingOrder:
    order = db.get(ReceivingOrder, order_id)
    if order is None:
        raise NotFoundError(f"Receiving order {order_id} not found")
    return order


def create_order(
    db: Session, *, carrier_id: int | None = None, expected_pallets: int = 0
) -> ReceivingOrder:
    order = ReceivingOrder(
        order_number=_next_number(),
        carrier_id=carrier_id,
        expected_pallets=expected_pallets,
        status=ReceivingStatus.DRAFT.value,
    )
    db.add(order)
    db.flush()
    return order


def add_line(
    db: Session, order_id: int, *, sku_id: int, expected_quantity: int
) -> ReceivingOrderLine:
    order = get_order(db, order_id)
    if order.status not in {ReceivingStatus.DRAFT.value, ReceivingStatus.IN_TRANSIT.value}:
        raise BusinessRuleError(f"Cannot add lines to order in status {order.status}")
    sku = db.get(Sku, sku_id)
    if sku is None:
        raise NotFoundError(f"SKU {sku_id} not found")
    if expected_quantity < 0:
        raise ValidationError("expected_quantity must be non-negative")
    line = ReceivingOrderLine(
        order_id=order.id, sku_id=sku_id, expected_quantity=expected_quantity
    )
    db.add(line)
    db.flush()
    return line


def start_transit(db: Session, order_id: int) -> ReceivingOrder:
    order = _transition(db, order_id, ReceivingStatus.IN_TRANSIT.value, from_={ReceivingStatus.DRAFT.value})
    return order


def mark_at_dock(db: Session, order_id: int) -> ReceivingOrder:
    return _transition(db, order_id, ReceivingStatus.AT_DOCK.value, from_={ReceivingStatus.IN_TRANSIT.value})


def receive_line(db: Session, order_id: int, line_id: int, quantity: int) -> ReceivingOrderLine:
    order = get_order(db, order_id)
    if order.status not in {ReceivingStatus.AT_DOCK.value, ReceivingStatus.IN_TRANSIT.value}:
        raise BusinessRuleError(f"Cannot receive against order in status {order.status}")
    line = db.get(ReceivingOrderLine, line_id)
    if line is None or line.order_id != order.id:
        raise NotFoundError(f"Line {line_id} not found on order {order_id}")
    if quantity < 0:
        raise ValidationError("quantity must be non-negative")
    if line.received_quantity + quantity > line.expected_quantity:
        raise BusinessRuleError("Received quantity exceeds expected quantity")
    line.received_quantity += quantity
    return line


def finalize_receiving(db: Session, order_id: int) -> ReceivingOrder:
    order = get_order(db, order_id)
    if order.status not in {ReceivingStatus.AT_DOCK.value, ReceivingStatus.IN_TRANSIT.value}:
        raise BusinessRuleError(f"Cannot finalize order in status {order.status}")
    for line in order.lines:
        if line.received_quantity < line.expected_quantity:
            raise BusinessRuleError(
                f"Line {line.id} is short ({line.received_quantity}/{line.expected_quantity})"
            )
    order.status = ReceivingStatus.RECEIVED.value
    order.received_pallets = order.expected_pallets
    return order


def overage_unit_count(db: Session, order_id: int) -> int:
    order = get_order(db, order_id)
    return sum(ln.received_quantity - ln.expected_quantity for ln in order.lines)


def discrepancy_report(db: Session, order_id: int) -> list[dict]:
    """Per-line receiving discrepancy (expected vs received)."""
    order = get_order(db, order_id)
    report = []
    for line in order.lines:
        report.append(
            {
                "line_id": line.id,
                "sku_id": line.sku_id,
                "expected": line.expected_quantity,
                "received": line.received_quantity,
                "difference": line.received_quantity - line.expected_quantity,
            }
        )
    return report


def is_fully_received(db: Session, order_id: int) -> bool:
    """True if every line has been fully received."""
    order = get_order(db, order_id)
    return all(ln.received_quantity >= ln.expected_quantity for ln in order.lines)


def total_received_units(db: Session, order_id: int) -> int:
    """Sum of received quantities across all lines."""
    order = get_order(db, order_id)
    return sum(ln.received_quantity for ln in order.lines)


def close_with_shortage(db: Session, order_id: int, *, tolerance: int = 0) -> ReceivingOrder:
    """Close a receiving order allowing shortages within a tolerance."""
    order = get_order(db, order_id)
    for line in order.lines:
        short = line.expected_quantity - line.received_quantity
        if short > tolerance:
            raise BusinessRuleError(
                f"Line {line.id} is short by {short} units (tolerance {tolerance})"
            )
    order.status = ReceivingStatus.RECEIVED.value
    order.received_pallets = order.expected_pallets
    return order


def cancel_order(db: Session, order_id: int) -> ReceivingOrder:
    """Cancel a receiving order that has not begun receiving."""
    order = get_order(db, order_id)
    if order.status == ReceivingStatus.RECEIVED.value:
        raise BusinessRuleError("Cannot cancel a received order")
    order.status = ReceivingStatus.CANCELLED.value
    return order


def order_count(db: Session, *, status: str | None = None) -> int:
    """Count receiving orders, optionally by status."""
    from sqlalchemy import func

    stmt = select(func.count()).select_from(ReceivingOrder)
    if status is not None:
        stmt = stmt.where(ReceivingOrder.status == status)
    return db.execute(stmt).scalar_one()


def received_units_by_sku(db: Session, order_id: int) -> dict[int, int]:
    """Map of sku_id -> total received quantity for an order."""
    order = get_order(db, order_id)
    result: dict[int, int] = {}
    for line in order.lines:
        result[line.sku_id] = result.get(line.sku_id, 0) + line.received_quantity
    return result


def total_expected_units(db: Session, order_id: int) -> int:
    """Sum of expected quantities across all lines."""
    order = get_order(db, order_id)
    return sum(ln.expected_quantity for ln in order.lines)


def _transition(
    db: Session, order_id: int, target: str, *, from_: set[str]
) -> ReceivingOrder:
    order = get_order(db, order_id)
    if order.status not in from_:
        raise BusinessRuleError(
            f"Cannot move order from {order.status} to {target}"
        )
    order.status = target
    return order
