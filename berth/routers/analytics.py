"""Analytics API routes."""

from __future__ import annotations

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from berth.db import get_db
from berth.services import analytics

router = APIRouter(prefix="/analytics", tags=["analytics"])


@router.get("/kpi")
def kpi_summary(days: int = Query(30, ge=1), db: Session = Depends(get_db)):
    return analytics.kpi_summary(db, days=days)


@router.get("/volume/by-weekday")
def volume_by_weekday(days: int = Query(90, ge=1), db: Session = Depends(get_db)):
    return analytics.volume_by_weekday(db, days=days)


@router.get("/volume/daily-series")
def daily_activity_series(days: int = Query(14, ge=1), db: Session = Depends(get_db)):
    return analytics.daily_activity_series(db, days=days)


@router.get("/revenue/monthly-series")
def monthly_revenue_series(months: int = Query(6, ge=1), db: Session = Depends(get_db)):
    return analytics.monthly_revenue_series(db, months=months)


@router.get("/carriers/concentration")
def carrier_concentration(limit: int = Query(3, ge=1), db: Session = Depends(get_db)):
    return analytics.carrier_concentration(db, limit=limit)


@router.get("/carriers/detention-costs")
def detention_cost_by_carrier(days: int = Query(30, ge=1), db: Session = Depends(get_db)):
    return analytics.detention_cost_by_carrier(db, days=days)


@router.get("/inventory/turnover")
def inventory_turnover(days: int = Query(90, ge=1), db: Session = Depends(get_db)):
    return analytics.inventory_turnover(db, days=days)
