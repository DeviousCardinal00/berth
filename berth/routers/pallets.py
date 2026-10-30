"""Pallet and SKU API routes."""

from __future__ import annotations

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from berth.db import get_db
from berth.schemas.pallet import (
    PalletCreate,
    PalletRead,
    PalletStatusUpdate,
    SkuCreate,
    SkuRead,
)
from berth.services import pallet as svc

router = APIRouter(prefix="/pallets", tags=["pallets"])


@router.get("/skus", response_model=list[SkuRead])
def list_skus(active_only: bool = Query(False), db: Session = Depends(get_db)):
    return svc.list_skus(db, active_only=active_only)


@router.get("/skus/{sku_id}", response_model=SkuRead)
def get_sku(sku_id: int, db: Session = Depends(get_db)):
    return svc.get_sku(db, sku_id)


@router.post("/skus", response_model=SkuRead, status_code=status.HTTP_201_CREATED)
def create_sku(data: SkuCreate, db: Session = Depends(get_db)):
    sku = svc.create_sku(
        db,
        sku=data.sku,
        description=data.description,
        unit_of_measure=data.unit_of_measure,
        weight_kg=data.weight_kg,
    )
    db.commit()
    return sku


@router.get("", response_model=list[PalletRead])
def list_pallets(
    sku_id: int | None = None, pallet_status: str | None = None, db: Session = Depends(get_db)
):
    return svc.list_pallets(db, sku_id=sku_id, status=pallet_status)


@router.get("/{pallet_id}", response_model=PalletRead)
def get_pallet(pallet_id: int, db: Session = Depends(get_db)):
    return svc.get_pallet(db, pallet_id)


@router.post("", response_model=PalletRead, status_code=status.HTTP_201_CREATED)
def create_pallet(data: PalletCreate, db: Session = Depends(get_db)):
    pallet = svc.create_pallet(db, sku_id=data.sku_id, quantity=data.quantity)
    db.commit()
    return pallet


@router.patch("/{pallet_id}", response_model=PalletRead)
def set_status(pallet_id: int, data: PalletStatusUpdate, db: Session = Depends(get_db)):
    pallet = svc.set_pallet_status(db, pallet_id, data.status)
    db.commit()
    return pallet
