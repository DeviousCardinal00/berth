"""Appointment schemas."""

from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class AppointmentCreate(BaseModel):
    carrier_id: int
    operation: str = Field(default="receiving", pattern=r"^(receiving|shipping)$")
    dock_id: int | None = None
    yard_id: int | None = None
    trailer_number: str = ""
    trailer_type: str = ""
    scheduled_start: datetime
    scheduled_end: datetime
    notes: str = ""


class AppointmentUpdate(BaseModel):
    dock_id: int | None = None
    yard_id: int | None = None
    trailer_number: str | None = None
    trailer_type: str | None = None
    scheduled_start: datetime | None = None
    scheduled_end: datetime | None = None
    notes: str | None = None


class AppointmentRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    carrier_id: int
    operation: str
    dock_id: int | None
    yard_id: int | None
    trailer_number: str
    trailer_type: str
    status: str
    scheduled_start: datetime
    scheduled_end: datetime
    checked_in_at: datetime | None
    checked_out_at: datetime | None
    completed_at: datetime | None
    notes: str
    created_at: datetime
    updated_at: datetime


class AppointmentStatusRead(BaseModel):
    id: int
    status: str
