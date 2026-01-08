"""Holiday, opening hours, and time zone schemas."""

from __future__ import annotations

from datetime import date, time

from pydantic import BaseModel, ConfigDict


class HolidayCreate(BaseModel):
    name: str = ""
    holiday_date: date
    recurring: bool = False


class HolidayRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    holiday_date: date
    recurring: bool


class OpeningHoursCreate(BaseModel):
    day_of_week: int
    open_time: time | None = None
    close_time: time | None = None
    closed: bool = False


class OpeningHoursRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    day_of_week: int
    open_time: time | None
    close_time: time | None
    closed: bool


class TimeZoneCreate(BaseModel):
    code: str
    iana_name: str
    active: bool = True


class TimeZoneRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    code: str
    iana_name: str
    active: bool
