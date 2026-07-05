"""Forecast schemas."""

from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class ForecastSnapshotCreate(BaseModel):
    snapshot_type: str = Field(default="", max_length=30)
    horizon_days: int = 7
    notes: str = Field(default="", max_length=300)


class ForecastSnapshotRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    snapshot_type: str
    horizon_days: int
    generated_at: datetime
    notes: str


class ForecastBucketCreate(BaseModel):
    snapshot_id: int
    bucket_date: datetime | None = None
    forecasted_count: int = 0
    actual_count: int = 0
    lower_count: int = 0
    upper_count: int = 0


class ForecastBucketRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    snapshot_id: int
    bucket_date: datetime | None
    forecasted_count: int
    actual_count: int
    lower_count: int
    upper_count: int
