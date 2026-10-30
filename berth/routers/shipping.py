"""Shipping API routes."""

from __future__ import annotations

from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from berth.db import get_db
from berth.schemas.shipping import (
    ShipLineRequest,
    ShippingLineCreate,
    ShippingLineRead,
    ShippingOrderCreate,
    ShippingOrderRead,
)
from berth.services import shipping as svc

router = APIRouter(prefix="/shipping", tags=["shipping"])


@router.get("", response_model=list[ShippingOrderRead])
def list_orders(
    carrier_id: int | None = None, order_status: str | None = None, db: Session = Depends(get_db)
):
    return svc.list_orders(db, carrier_id=carrier_id, status=order_status)


@router.get("/{order_id}", response_model=ShippingOrderRead)
def get_order(order_id: int, db: Session = Depends(get_db)):
    return svc.get_order(db, order_id)


@router.post("", response_model=ShippingOrderRead, status_code=status.HTTP_201_CREATED)
def create_order(data: ShippingOrderCreate, db: Session = Depends(get_db)):
    order = svc.create_order(
        db,
        carrier_id=data.carrier_id,
        bol_number=data.bol_number,
        expected_pallets=data.expected_pallets,
    )
    db.commit()
    return order


@router.post(
    "/{order_id}/lines", response_model=ShippingLineRead, status_code=status.HTTP_201_CREATED
)
def add_line(order_id: int, data: ShippingLineCreate, db: Session = Depends(get_db)):
    line = svc.add_line(db, order_id, sku_id=data.sku_id, expected_quantity=data.expected_quantity)
    db.commit()
    return line


@router.post("/{order_id}/start", response_model=ShippingOrderRead)
def start(order_id: int, db: Session = Depends(get_db)):
    order = svc.start_picking(db, order_id)
    db.commit()
    return order


@router.post("/{order_id}/lines/{line_id}/ship", response_model=ShippingLineRead)
def ship_line(order_id: int, line_id: int, data: ShipLineRequest, db: Session = Depends(get_db)):
    line = svc.ship_line(db, order_id, line_id, data.quantity)
    db.commit()
    return line


@router.post("/{order_id}/stage", response_model=ShippingOrderRead)
def stage(order_id: int, db: Session = Depends(get_db)):
    order = svc.stage(db, order_id)
    db.commit()
    return order


@router.post("/{order_id}/ship", response_model=ShippingOrderRead)
def ship(order_id: int, db: Session = Depends(get_db)):
    order = svc.mark_shipped(db, order_id)
    db.commit()
    return order


@router.post("/{order_id}/at-dock", response_model=ShippingOrderRead)
def at_dock(order_id: int, db: Session = Depends(get_db)):
    order = svc.mark_at_dock(db, order_id)
    db.commit()
    return order


@router.post("/{order_id}/bol", response_model=ShippingOrderRead)
def generate_bol(order_id: int, db: Session = Depends(get_db)):
    order = svc.generate_bol_number(db, order_id)
    db.commit()
    return order


@router.post("/{order_id}/cancel", response_model=ShippingOrderRead)
def cancel(order_id: int, db: Session = Depends(get_db)):
    order = svc.cancel_orders(db, order_id)
    db.commit()
    return order
