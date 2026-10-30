"""Forecast service: volume forecasting snapshots, buckets, and accuracy."""

from __future__ import annotations

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from berth.errors import NotFoundError
from berth.models import AuditLog, ForecastBucket, ForecastSnapshot


def create_snapshot(
    db: Session,
    snapshot_type: str,
    horizon_days: int = 7,
) -> ForecastSnapshot:
    snapshot = ForecastSnapshot(snapshot_type=snapshot_type, horizon_days=horizon_days)
    db.add(snapshot)
    db.flush()
    _audit(db, "create", "forecast_snapshot", snapshot.id, None, {"type": snapshot_type})
    return snapshot


def add_bucket(
    db: Session,
    snapshot_id: int,
    bucket_date,
    forecasted_count: int,
    actual_count: int = 0,
) -> ForecastBucket:
    get_snapshot(db, snapshot_id)
    bucket = ForecastBucket(
        snapshot_id=snapshot_id,
        bucket_date=bucket_date,
        forecasted_count=forecasted_count,
        actual_count=actual_count,
    )
    db.add(bucket)
    db.flush()
    return bucket


def get_snapshot(db: Session, snapshot_id: int) -> ForecastSnapshot:
    snapshot = db.get(ForecastSnapshot, snapshot_id)
    if snapshot is None:
        raise NotFoundError(f"Forecast snapshot {snapshot_id} not found")
    return snapshot


def list_snapshots(db: Session, snapshot_type: str | None = None) -> list[ForecastSnapshot]:
    stmt = select(ForecastSnapshot).order_by(ForecastSnapshot.generated_at.desc())
    if snapshot_type:
        stmt = stmt.where(ForecastSnapshot.snapshot_type == snapshot_type)
    return list(db.scalars(stmt))


def get_bucket(db: Session, bucket_id: int) -> ForecastBucket:
    bucket = db.get(ForecastBucket, bucket_id)
    if bucket is None:
        raise NotFoundError(f"Forecast bucket {bucket_id} not found")
    return bucket


def set_actual(db: Session, bucket_id: int, actual_count: int) -> ForecastBucket:
    bucket = get_bucket(db, bucket_id)
    bucket.actual_count = actual_count
    return bucket


def snapshot_accuracy(db: Session, snapshot_id: int) -> float | None:
    """Mean absolute percentage error across buckets with actuals; None if none."""
    get_snapshot(db, snapshot_id)
    buckets = list(
        db.scalars(
            select(ForecastBucket).where(ForecastBucket.snapshot_id == snapshot_id)
        )
    )
    errors: list[float] = []
    for b in buckets:
        if b.actual_count > 0:
            errors.append(abs(b.forecasted_count - b.actual_count) / b.actual_count * 100)
    if not errors:
        return None
    return sum(errors) / len(errors)


def total_forecasted(db: Session, snapshot_id: int) -> int:
    get_snapshot(db, snapshot_id)
    result = db.scalar(
        select(func.coalesce(func.sum(ForecastBucket.forecasted_count), 0)).where(
            ForecastBucket.snapshot_id == snapshot_id
        )
    )
    return int(result or 0)


def buckets_by_date(db: Session, snapshot_id: int) -> dict[str, int]:
    get_snapshot(db, snapshot_id)
    buckets = db.scalars(
        select(ForecastBucket).where(ForecastBucket.snapshot_id == snapshot_id)
    ).all()
    return {
        b.bucket_date.date().isoformat(): b.forecasted_count
        for b in buckets
        if b.bucket_date is not None
    }


def _audit(
    db: Session,
    action: str,
    entity_type: str,
    entity_id: int,
    user_id: int | None,
    changes: dict,
) -> None:
    log = AuditLog(
        entity_type=entity_type, entity_id=entity_id, action=action, user_id=user_id
    )
    log.set_changes(changes)
    db.add(log)
