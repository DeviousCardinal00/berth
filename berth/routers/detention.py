"""Detention and demurrage API routes."""

from __future__ import annotations

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from berth.db import get_db
from berth.schemas.detention import (
    DemurrageCompute,
    DetentionCompute,
    DetentionRecordRead,
)
from berth.services import detention as svc

router = APIRouter(prefix="/detention", tags=["detention"])


@router.get("", response_model=list[DetentionRecordRead])
def list_records(
    carrier_id: int | None = None,
    kind: str | None = None,
    invoiced: bool | None = None,
    db: Session = Depends(get_db),
):
    return svc.list_records(db, carrier_id=carrier_id, kind=kind, invoiced=invoiced)


@router.get("/{record_id}", response_model=DetentionRecordRead)
def get_record(record_id: int, db: Session = Depends(get_db)):
    return svc.get_record(db, record_id)


@router.post(
    "/appointments/{appointment_id}",
    response_model=DetentionRecordRead,
    status_code=status.HTTP_201_CREATED,
)
def compute_detention(appointment_id: int, data: DetentionCompute, db: Session = Depends(get_db)):
    record = svc.compute_detention(
        db,
        appointment_id,
        free_minutes=data.free_minutes,
        rate_per_minute_minor=data.rate_per_minute_minor,
        end_at=data.end_at,
    )
    db.commit()
    return record


@router.post("/demurrage", response_model=DetentionRecordRead, status_code=status.HTTP_201_CREATED)
def compute_demurrage(data: DemurrageCompute, db: Session = Depends(get_db)):
    record = svc.compute_demurrage(
        db,
        data.carrier_id,
        free_days=data.free_days,
        rate_per_day_minor=data.rate_per_day_minor,
        start_at=data.start_at,
        end_at=data.end_at,
    )
    db.commit()
    return record


@router.post(
    "/demurrage/daily", response_model=DetentionRecordRead, status_code=status.HTTP_201_CREATED
)
def compute_demurrage_daily(data: DemurrageCompute, db: Session = Depends(get_db)):
    record = svc.compute_demurrage_daily(
        db,
        data.carrier_id,
        free_days=data.free_days,
        rate_per_day_minor=data.rate_per_day_minor,
        start_at=data.start_at,
        end_at=data.end_at,
    )
    db.commit()
    return record


@router.get("/outstanding/{carrier_id}")
def outstanding(carrier_id: int, db: Session = Depends(get_db)):
    return {
        "carrier_id": carrier_id,
        "total_minor": svc.outstanding_total_minor(db, carrier_id=carrier_id),
    }


@router.post("/{record_id}/mark-invoiced", response_model=DetentionRecordRead)
def mark_invoiced(record_id: int, invoice_id: int = Query(...), db: Session = Depends(get_db)):
    record = svc.mark_invoiced(db, record_id, invoice_id)
    db.commit()
    return record
