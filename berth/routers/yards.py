"""Yard API routes."""

from __future__ import annotations

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from berth.db import get_db
from berth.schemas.yard import YardBayRead, YardCreate, YardRead
from berth.services import yard as svc

router = APIRouter(prefix="/yards", tags=["yards"])


@router.get("", response_model=list[YardRead])
def list_yards(active_only: bool = Query(False), db: Session = Depends(get_db)):
    return svc.list_yards(db, active_only=active_only)


@router.get("/{yard_id}", response_model=YardRead)
def get_yard(yard_id: int, db: Session = Depends(get_db)):
    return svc.get_yard(db, yard_id)


@router.post("", response_model=YardRead, status_code=status.HTTP_201_CREATED)
def create_yard(data: YardCreate, db: Session = Depends(get_db)):
    yard = svc.create_yard(db, data)
    db.commit()
    return yard


@router.delete("/{yard_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_yard(yard_id: int, db: Session = Depends(get_db)):
    svc.delete_yard(db, yard_id)
    db.commit()
    return None


@router.post("/{yard_id}/bays", response_model=YardBayRead, status_code=status.HTTP_201_CREATED)
def add_bay(yard_id: int, bay_number: str, db: Session = Depends(get_db)):
    bay = svc.add_bay(db, yard_id, bay_number)
    db.commit()
    return bay


@router.post("/bays/{bay_id}/assign", response_model=YardBayRead)
def assign_trailer(bay_id: int, trailer_number: str, db: Session = Depends(get_db)):
    bay = svc.assign_trailer_to_bay(db, bay_id, trailer_number)
    db.commit()
    return bay


@router.post("/bays/{bay_id}/release", response_model=YardBayRead)
def release_bay(bay_id: int, db: Session = Depends(get_db)):
    bay = svc.release_bay(db, bay_id)
    db.commit()
    return bay
