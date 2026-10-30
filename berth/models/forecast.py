"""Forecast entities: volume snapshots and per-day buckets.

A ``ForecastSnapshot`` captures a projected volume window (e.g. upcoming
appointments, receiving, or shipping) for a number of days. Each
``ForecastBucket`` holds forecasted vs actual counts for a single day.
"""

from __future__ import annotations

from datetime import datetime

from sqlalchemy import ForeignKey, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from berth.db import Base
from berth.dbtypes import UTCDateTime
from berth.timeutil import utcnow


class ForecastSnapshot(Base):
    __tablename__ = "forecast_snapshots"

    id: Mapped[int] = mapped_column(primary_key=True)
    snapshot_type: Mapped[str] = mapped_column(String(30), default="")
    horizon_days: Mapped[int] = mapped_column(default=7)
    generated_at: Mapped[datetime] = mapped_column(UTCDateTime, default=utcnow)
    notes: Mapped[str] = mapped_column(String(300), default="")

    buckets: Mapped[list[ForecastBucket]] = relationship(
        back_populates="snapshot", cascade="all, delete-orphan"
    )


class ForecastBucket(Base):
    """A single day's forecasted vs actual volume within a snapshot."""

    __tablename__ = "forecast_buckets"

    id: Mapped[int] = mapped_column(primary_key=True)
    snapshot_id: Mapped[int] = mapped_column(
        ForeignKey("forecast_snapshots.id"), nullable=False
    )
    bucket_date: Mapped[datetime | None] = mapped_column(UTCDateTime, nullable=True)
    forecasted_count: Mapped[int] = mapped_column(default=0)
    actual_count: Mapped[int] = mapped_column(default=0)
    lower_count: Mapped[int] = mapped_column(default=0)
    upper_count: Mapped[int] = mapped_column(default=0)

    snapshot: Mapped[ForecastSnapshot] = relationship(back_populates="buckets")
