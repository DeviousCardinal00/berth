"""Rate and surcharge API routes."""

from __future__ import annotations

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from berth.db import get_db
from berth.schemas.rate import RateCreate, RateRead, SurchargeCreate, SurchargeRead
from berth.services import rate as svc

router = APIRouter(tags=["rates"])


@router.get("/rates", response_model=list[RateRead])
def list_rates(active_only: bool = Query(False), db: Session = Depends(get_db)):
    return svc.list_rates(db, active_only=active_only)


@router.post("/rates", response_model=RateRead, status_code=status.HTTP_201_CREATED)
def create_rate(data: RateCreate, db: Session = Depends(get_db)):
    rate = svc.create_rate(
        db,
        code=data.code,
        name=data.name,
        rate_type=data.rate_type,
        amount_minor=data.amount_minor,
        currency=data.currency,
    )
    db.commit()
    return rate


@router.get("/surcharges", response_model=list[SurchargeRead])
def list_surcharges(active_only: bool = Query(False), db: Session = Depends(get_db)):
    return svc.list_surcharges(db, active_only=active_only)


@router.post("/surcharges", response_model=SurchargeRead, status_code=status.HTTP_201_CREATED)
def create_surcharge(data: SurchargeCreate, db: Session = Depends(get_db)):
    surcharge = svc.create_surcharge(
        db,
        code=data.code,
        name=data.name,
        kind=data.kind,
        value_minor=data.value_minor,
        applies_to=data.applies_to,
    )
    db.commit()
    return surcharge
