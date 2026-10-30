"""Holiday, opening hours, and time zone API routes."""

from __future__ import annotations

from datetime import datetime

from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from berth.db import get_db
from berth.schemas.holiday import (
    HolidayCreate,
    HolidayRead,
    OpeningHoursCreate,
    OpeningHoursRead,
    TimeZoneCreate,
    TimeZoneRead,
)
from berth.services import holiday as holiday_svc
from berth.services import timezone as tz_svc

router = APIRouter(tags=["schedule"])


@router.get("/holidays", response_model=list[HolidayRead])
def list_holidays(year: int | None = None, db: Session = Depends(get_db)):
    return holiday_svc.list_holidays(db, year=year)


@router.post("/holidays", response_model=HolidayRead, status_code=status.HTTP_201_CREATED)
def add_holiday(data: HolidayCreate, db: Session = Depends(get_db)):
    holiday = holiday_svc.add_holiday(
        db, name=data.name, holiday_date=data.holiday_date, recurring=data.recurring
    )
    db.commit()
    return holiday


@router.delete("/holidays/{holiday_id}", status_code=status.HTTP_204_NO_CONTENT)
def remove_holiday(holiday_id: int, db: Session = Depends(get_db)):
    holiday_svc.remove_holiday(db, holiday_id)
    db.commit()
    return None


@router.get("/holidays/check/{day}")
def is_holiday(day, db: Session = Depends(get_db)):
    from datetime import date

    d = date.fromisoformat(day)
    return {"date": day, "is_holiday": holiday_svc.is_holiday(db, d)}


@router.get("/opening-hours", response_model=list[OpeningHoursRead])
def list_opening_hours(db: Session = Depends(get_db)):
    return holiday_svc.list_opening_hours(db)


@router.post("/opening-hours", response_model=OpeningHoursRead)
def set_opening_hours(data: OpeningHoursCreate, db: Session = Depends(get_db)):
    hours = holiday_svc.set_opening_hours(
        db,
        day_of_week=data.day_of_week,
        open_time=data.open_time,
        close_time=data.close_time,
        closed=data.closed,
    )
    db.commit()
    return hours


@router.get("/timezones", response_model=list[TimeZoneRead])
def list_timezones(db: Session = Depends(get_db)):
    return tz_svc.list_configs(db)


@router.post("/timezones", response_model=TimeZoneRead, status_code=status.HTTP_201_CREATED)
def create_timezone(data: TimeZoneCreate, db: Session = Depends(get_db)):
    config = tz_svc.create_config(db, code=data.code, iana_name=data.iana_name, active=data.active)
    db.commit()
    return config


@router.post("/timezones/convert/{code}")
def convert_timezone(code: str, at: datetime, db: Session = Depends(get_db)):
    local = tz_svc.convert(db, code, at)
    return {"code": code, "utc": at.isoformat(), "local": local.isoformat()}
