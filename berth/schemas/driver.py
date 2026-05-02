"""Driver schemas."""

from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class DriverCreate(BaseModel):
    first_name: str = ""
    last_name: str = ""
    cdl_number: str = Field(min_length=1, max_length=40)
    phone: str = ""
    email: str = ""
    home_terminal: str = ""
    carrier_id: int | None = None
    status: str = "active"
    license_expiry: datetime | None = None
    medical_card_expiry: datetime | None = None


class DriverUpdate(BaseModel):
    first_name: str | None = None
    last_name: str | None = None
    phone: str | None = None
    email: str | None = None
    home_terminal: str | None = None
    carrier_id: int | None = None
    status: str | None = None
    license_expiry: datetime | None = None
    medical_card_expiry: datetime | None = None


class DriverRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    first_name: str
    last_name: str
    cdl_number: str
    phone: str
    email: str
    home_terminal: str
    carrier_id: int | None
    status: str
    license_expiry: datetime | None
    medical_card_expiry: datetime | None
    created_at: datetime
    updated_at: datetime


class DriverAssignmentCreate(BaseModel):
    driver_id: int
    equipment_id: int | None = None
    appointment_id: int | None = None
    trip_origin: str = ""
    trip_destination: str = ""
    planned_departure: datetime | None = None
    planned_arrival: datetime | None = None
    notes: str = ""


class DriverAssignmentRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    driver_id: int
    equipment_id: int | None
    appointment_id: int | None
    status: str
    trip_origin: str
    trip_destination: str
    planned_departure: datetime | None
    planned_arrival: datetime | None
    notes: str
    created_at: datetime


class HosLogCreate(BaseModel):
    driver_id: int
    status: str = "off_duty"
    start_at: datetime
    end_at: datetime | None = None
    location: str = ""
    notes: str = ""


class HosLogRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    driver_id: int
    status: str
    start_at: datetime
    end_at: datetime | None
    location: str
    notes: str
    created_at: datetime


class DriverEndorsementCreate(BaseModel):
    driver_id: int
    code: str = ""
    description: str = ""
    issued_at: datetime | None = None
    expires_at: datetime | None = None
