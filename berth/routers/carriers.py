"""Carrier API routes."""

from __future__ import annotations

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from berth.db import get_db
from berth.schemas.carrier import (
    CarrierContactCreate,
    CarrierContactRead,
    CarrierCreate,
    CarrierRead,
    CarrierUpdate,
)
from berth.services import carrier as svc

router = APIRouter(prefix="/carriers", tags=["carriers"])


@router.get("", response_model=list[CarrierRead])
def list_carriers(
    active_only: bool = Query(False),
    q: str | None = None,
    db: Session = Depends(get_db),
):
    if q:
        return svc.search_carriers(db, q)
    return svc.list_carriers(db, active_only=active_only)


@router.get("/summary/{carrier_id}")
def carrier_summary(carrier_id: int, db: Session = Depends(get_db)):
    return svc.carrier_summary(db, carrier_id)


@router.get("/{carrier_id}", response_model=CarrierRead)
def get_carrier(carrier_id: int, db: Session = Depends(get_db)):
    return svc.get_carrier(db, carrier_id)


@router.post("", response_model=CarrierRead, status_code=status.HTTP_201_CREATED)
def create_carrier(data: CarrierCreate, db: Session = Depends(get_db)):
    carrier = svc.create_carrier(db, data)
    db.commit()
    return carrier


@router.patch("/{carrier_id}", response_model=CarrierRead)
def update_carrier(carrier_id: int, data: CarrierUpdate, db: Session = Depends(get_db)):
    carrier = svc.update_carrier(db, carrier_id, data)
    db.commit()
    return carrier


@router.delete("/{carrier_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_carrier(carrier_id: int, db: Session = Depends(get_db)):
    svc.delete_carrier(db, carrier_id)
    db.commit()
    return None


@router.post(
    "/{carrier_id}/contacts", response_model=CarrierContactRead, status_code=status.HTTP_201_CREATED
)
def add_contact(carrier_id: int, data: CarrierContactCreate, db: Session = Depends(get_db)):
    contact = svc.add_contact(
        db, carrier_id, name=data.name, email=data.email, phone=data.phone, role=data.role
    )
    db.commit()
    return contact


@router.delete("/{carrier_id}/contacts/{contact_id}", status_code=status.HTTP_204_NO_CONTENT)
def remove_contact(carrier_id: int, contact_id: int, db: Session = Depends(get_db)):
    svc.remove_contact(db, carrier_id, contact_id)
    db.commit()
    return None
