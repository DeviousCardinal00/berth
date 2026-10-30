"""Receiving API routes."""

from __future__ import annotations

from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from berth.db import get_db
from berth.schemas.receiving import (
    ReceiveLineRequest,
    ReceivingLineCreate,
    ReceivingLineRead,
    ReceivingOrderCreate,
    ReceivingOrderRead,
)
from berth.services import receiving as svc

router = APIRouter(prefix="/receiving", tags=["receiving"])


@router.get("", response_model=list[ReceivingOrderRead])
def list_orders(
    carrier_id: int | None = None, order_status: str | None = None, db: Session = Depends(get_db)
):
    return svc.list_orders(db, carrier_id=carrier_id, status=order_status)


@router.get("/{order_id}", response_model=ReceivingOrderRead)
def get_order(order_id: int, db: Session = Depends(get_db)):
    return svc.get_order(db, order_id)


@router.post("", response_model=ReceivingOrderRead, status_code=status.HTTP_201_CREATED)
def create_order(data: ReceivingOrderCreate, db: Session = Depends(get_db)):
    order = svc.create_order(db, carrier_id=data.carrier_id, expected_pallets=data.expected_pallets)
    db.commit()
    return order


@router.post(
    "/{order_id}/lines", response_model=ReceivingLineRead, status_code=status.HTTP_201_CREATED
)
def add_line(order_id: int, data: ReceivingLineCreate, db: Session = Depends(get_db)):
    line = svc.add_line(db, order_id, sku_id=data.sku_id, expected_quantity=data.expected_quantity)
    db.commit()
    return line


@router.post("/{order_id}/start", response_model=ReceivingOrderRead)
def start(order_id: int, db: Session = Depends(get_db)):
    order = svc.start_transit(db, order_id)
    db.commit()
    return order


@router.post("/{order_id}/at-dock", response_model=ReceivingOrderRead)
def at_dock(order_id: int, db: Session = Depends(get_db)):
    order = svc.mark_at_dock(db, order_id)
    db.commit()
    return order


@router.post("/{order_id}/lines/{line_id}/receive", response_model=ReceivingLineRead)
def receive_line(
    order_id: int, line_id: int, data: ReceiveLineRequest, db: Session = Depends(get_db)
):
    line = svc.receive_line(db, order_id, line_id, data.quantity)
    db.commit()
    return line


@router.post("/{order_id}/finalize", response_model=ReceivingOrderRead)
def finalize(order_id: int, db: Session = Depends(get_db)):
    order = svc.finalize_receiving(db, order_id)
    db.commit()
    return order


@router.get("/{order_id}/discrepancy")
def discrepancy(order_id: int, db: Session = Depends(get_db)):
    return svc.discrepancy_report(db, order_id)


@router.post("/{order_id}/cancel", response_model=ReceivingOrderRead)
def cancel(order_id: int, db: Session = Depends(get_db)):
    order = svc.cancel_order(db, order_id)
    db.commit()
    return order


@router.post("/{order_id}/close-short", response_model=ReceivingOrderRead)
def close_short(order_id: int, tolerance: int = 0, db: Session = Depends(get_db)):
    order = svc.close_with_shortage(db, order_id, tolerance=tolerance)
    db.commit()
    return order
