"""Holiday entity and opening-hours windows."""

from __future__ import annotations

from datetime import date, datetime

from sqlalchemy import Date, String, Time
from sqlalchemy.orm import Mapped, mapped_column

from berth.db import Base
from berth.dbtypes import UTCDateTime
from berth.timeutil import utcnow


class Holiday(Base):
    __tablename__ = "holidays"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(120), default="")
    holiday_date: Mapped[date] = mapped_column(Date, nullable=False, index=True)
    recurring: Mapped[bool] = mapped_column(default=False)
    created_at: Mapped[datetime] = mapped_column(UTCDateTime, default=utcnow)


class OpeningHours(Base):
    __tablename__ = "opening_hours"

    id: Mapped[int] = mapped_column(primary_key=True)
    day_of_week: Mapped[int] = mapped_column(nullable=False)  # 0=Mon .. 6=Sun
    open_time: Mapped[str | None] = mapped_column(Time, nullable=True)
    close_time: Mapped[str | None] = mapped_column(Time, nullable=True)
    closed: Mapped[bool] = mapped_column(default=False)
