"""Dispatch schemas."""

from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class LoadStopCreate(BaseModel):
    location: str = ""
    appointment_id: int | None = None
    action: str = ""
    scheduled_at: datetime | None = None


class LoadStopRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    plan_id: int
    stop_sequence: int
    location: str
    appointment_id: int | None
    action: str
    scheduled_at: datetime | None
    completed: bool
    completed_at: datetime | None


class DispatchPlanCreate(BaseModel):
    plan_number: str = Field(min_length=1, max_length=60)
    carrier_id: int | None = None
    driver_id: int | None = None
    equipment_id: int | None = None
    status: str = "draft"
    planned_departure: datetime | None = None
    planned_arrival: datetime | None = None
    origin: str = ""
    destination: str = ""
    total_distance_km: int = 0
    notes: str = ""


class DispatchPlanUpdate(BaseModel):
    carrier_id: int | None = None
    driver_id: int | None = None
    equipment_id: int | None = None
    status: str | None = None
    planned_departure: datetime | None = None
    planned_arrival: datetime | None = None
    origin: str | None = None
    destination: str | None = None
    total_distance_km: int | None = None
    notes: str | None = None


class DispatchPlanRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    plan_number: str
    carrier_id: int | None
    driver_id: int | None
    equipment_id: int | None
    status: str
    planned_departure: datetime | None
    planned_arrival: datetime | None
    origin: str
    destination: str
    total_distance_km: int
    notes: str
    created_at: datetime
    updated_at: datetime
