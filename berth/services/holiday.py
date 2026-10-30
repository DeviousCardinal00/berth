"""Holidays and opening hours."""

from __future__ import annotations

from datetime import date, datetime
from datetime import time as dtime

from sqlalchemy import select
from sqlalchemy.orm import Session

from berth.errors import ConflictError, NotFoundError
from berth.models import Holiday, OpeningHours


def list_holidays(db: Session, *, year: int | None = None) -> list[Holiday]:
    stmt = select(Holiday).order_by(Holiday.holiday_date)
    if year is not None:
        start = date(year, 1, 1)
        end = date(year + 1, 1, 1)
        stmt = stmt.where(Holiday.holiday_date >= start, Holiday.holiday_date < end)
    return list(db.scalars(stmt))


def add_holiday(db: Session, *, name: str, holiday_date: date, recurring: bool = False) -> Holiday:
    existing = db.scalar(select(Holiday).where(Holiday.holiday_date == holiday_date))
    if existing is not None:
        raise ConflictError(f"Holiday for {holiday_date} already exists")
    holiday = Holiday(name=name, holiday_date=holiday_date, recurring=recurring)
    db.add(holiday)
    db.flush()
    return holiday


def remove_holiday(db: Session, holiday_id: int) -> None:
    holiday = db.get(Holiday, holiday_id)
    if holiday is None:
        raise NotFoundError(f"Holiday {holiday_id} not found")
    db.delete(holiday)


def is_holiday(db: Session, day: date) -> bool:
    return db.scalar(select(Holiday).where(Holiday.holiday_date == day)) is not None


def set_opening_hours(
    db: Session,
    *,
    day_of_week: int,
    open_time: dtime | None = None,
    close_time: dtime | None = None,
    closed: bool = False,
) -> OpeningHours:
    if not 0 <= day_of_week <= 6:
        raise NotFoundError(f"Invalid day_of_week {day_of_week} (0=Mon..6=Sun)")
    existing = db.scalar(select(OpeningHours).where(OpeningHours.day_of_week == day_of_week))
    if existing is not None:
        existing.open_time = open_time
        existing.close_time = close_time
        existing.closed = closed
        return existing
    hours = OpeningHours(
        day_of_week=day_of_week, open_time=open_time, close_time=close_time, closed=closed
    )
    db.add(hours)
    db.flush()
    return hours


def list_opening_hours(db: Session) -> list[OpeningHours]:
    return list(db.scalars(select(OpeningHours).order_by(OpeningHours.day_of_week)))


def is_open(db: Session, dt: datetime) -> bool:
    """Determine if the warehouse is open at the given UTC datetime."""
    day_of_week = dt.weekday()
    if is_holiday(db, dt.date()):
        return False
    hours = db.scalar(select(OpeningHours).where(OpeningHours.day_of_week == day_of_week))
    if hours is None or hours.closed:
        return False
    if hours.open_time is None or hours.close_time is None:
        return True
    current = dt.time()
    open_t = (
        hours.open_time
        if isinstance(hours.open_time, dtime)
        else dtime.fromisoformat(str(hours.open_time))
    )
    close_t = (
        hours.close_time
        if isinstance(hours.close_time, dtime)
        else dtime.fromisoformat(str(hours.close_time))
    )
    if open_t <= close_t:
        return open_t <= current < close_t
    return current >= open_t or current < close_t


def matches_recurring_holiday(holiday: Holiday, day: date) -> bool:
    """Return True if a recurring holiday falls on the given date (ignoring year)."""
    return (
        holiday.recurring
        and holiday.holiday_date.month == day.month
        and holiday.holiday_date.day == day.day
    )


def is_holiday_with_recurring(db: Session, day: date) -> bool:
    """Check holidays including recurring (year-independent) matches."""
    holidays = db.scalars(select(Holiday)).all()
    for holiday in holidays:
        if holiday.holiday_date == day:
            return True
        if matches_recurring_holiday(holiday, day):
            return True
    return False


def holidays_in_year(db: Session, year: int) -> list[Holiday]:
    """Return all specific + recurring holidays that fall in a given year."""
    specific = list_holidays(db, year=year)
    recurring = [h for h in db.scalars(select(Holiday).where(Holiday.recurring.is_(True)))]
    return sorted(
        set(specific) | set(recurring), key=lambda h: (h.holiday_date.month, h.holiday_date.day)
    )
