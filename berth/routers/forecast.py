"""Forecast API routes."""

from __future__ import annotations

from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from berth.db import get_db
from berth.schemas.forecast import (
    ForecastBucketCreate,
    ForecastBucketRead,
    ForecastSnapshotCreate,
    ForecastSnapshotRead,
)
from berth.services import forecast as svc

router = APIRouter(prefix="/forecast", tags=["forecast"])


@router.post("", response_model=ForecastSnapshotRead, status_code=status.HTTP_201_CREATED)
def create_snapshot(data: ForecastSnapshotCreate, db: Session = Depends(get_db)):
    snapshot = svc.create_snapshot(
        db, data.snapshot_type, horizon_days=data.horizon_days
    )
    db.commit()
    return snapshot


@router.post("/buckets", response_model=ForecastBucketRead, status_code=status.HTTP_201_CREATED)
def add_bucket(data: ForecastBucketCreate, db: Session = Depends(get_db)):
    bucket = svc.add_bucket(
        db,
        data.snapshot_id,
        data.bucket_date,
        data.forecasted_count,
        actual_count=data.actual_count,
    )
    db.commit()
    return bucket


@router.get("", response_model=list[ForecastSnapshotRead])
def list_snapshots(snapshot_type: str | None = None, db: Session = Depends(get_db)):
    return svc.list_snapshots(db, snapshot_type=snapshot_type)


@router.get("/{snapshot_id}", response_model=ForecastSnapshotRead)
def get_snapshot(snapshot_id: int, db: Session = Depends(get_db)):
    return svc.get_snapshot(db, snapshot_id)


@router.patch("/buckets/{bucket_id}/actual", response_model=ForecastBucketRead)
def set_actual(bucket_id: int, actual_count: int, db: Session = Depends(get_db)):
    bucket = svc.set_actual(db, bucket_id, actual_count)
    db.commit()
    return bucket


@router.get("/{snapshot_id}/accuracy")
def snapshot_accuracy(snapshot_id: int, db: Session = Depends(get_db)):
    return {"accuracy": svc.snapshot_accuracy(db, snapshot_id)}


@router.get("/{snapshot_id}/totals")
def total_forecasted(snapshot_id: int, db: Session = Depends(get_db)):
    return {"total_forecasted": svc.total_forecasted(db, snapshot_id)}


@router.get("/{snapshot_id}/buckets")
def buckets_by_date(snapshot_id: int, db: Session = Depends(get_db)):
    return svc.buckets_by_date(db, snapshot_id)
