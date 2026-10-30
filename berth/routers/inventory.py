"""Inventory API routes."""

from __future__ import annotations

from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from berth.db import get_db
from berth.schemas.inventory import (
    InventoryMoveCreate,
    InventoryMoveRead,
    StockLocationCreate,
    StockLocationRead,
)
from berth.services import inventory as svc

router = APIRouter(prefix="/inventory", tags=["inventory"])


@router.get("/locations", response_model=list[StockLocationRead])
def list_locations(db: Session = Depends(get_db)):
    return svc.list_locations(db)


@router.post("/locations", response_model=StockLocationRead, status_code=status.HTTP_201_CREATED)
def create_location(data: StockLocationCreate, db: Session = Depends(get_db)):
    loc = svc.create_location(db, code=data.code, name=data.name, location_type=data.location_type)
    db.commit()
    return loc


@router.get("/moves", response_model=list[InventoryMoveRead])
def list_moves(
    sku_id: int | None = None, location_id: int | None = None, db: Session = Depends(get_db)
):
    return svc.list_moves(db, sku_id=sku_id, location_id=location_id)


@router.post("/moves", response_model=InventoryMoveRead, status_code=status.HTTP_201_CREATED)
def record_move(data: InventoryMoveCreate, db: Session = Depends(get_db)):
    move = svc.record_move(
        db,
        sku_id=data.sku_id,
        from_location_id=data.from_location_id,
        to_location_id=data.to_location_id,
        quantity=data.quantity,
        move_type=data.move_type,
        reference=data.reference,
    )
    db.commit()
    return move


@router.get("/on-hand/{sku_id}/{location_id}")
def on_hand(sku_id: int, location_id: int, db: Session = Depends(get_db)):
    return {
        "sku_id": sku_id,
        "location_id": location_id,
        "quantity": svc.on_hand(db, sku_id, location_id),
    }


@router.get("/locations/{location_id}/summary")
def location_summary(location_id: int, db: Session = Depends(get_db)):
    return svc.location_summary(db, location_id)


@router.post("/moves/{move_id}/reverse", response_model=InventoryMoveRead)
def reverse_move(move_id: int, db: Session = Depends(get_db)):
    move = svc.reverse_move(db, move_id)
    db.commit()
    return move
