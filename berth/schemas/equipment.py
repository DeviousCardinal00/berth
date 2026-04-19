"""Equipment schemas."""

from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class EquipmentCreate(BaseModel):
    asset_number: str = Field(min_length=1, max_length=60)
    equipment_type: str = "trailer"
    license_plate: str = ""
    vin: str = ""
    make: str = ""
    model: str = ""
    year: int = 0
    carrier_id: int | None = None
    status: str = "available"
    is_temperature_controlled: bool = False
    temperature_setpoint_c: float = 0.0
    max_weight_kg: int = 0
    current_location: str = ""
    notes: str = ""


class EquipmentUpdate(BaseModel):
    equipment_type: str | None = None
    license_plate: str | None = None
    vin: str | None = None
    make: str | None = None
    model: str | None = None
    year: int | None = None
    carrier_id: int | None = None
    status: str | None = None
    is_temperature_controlled: bool | None = None
    temperature_setpoint_c: float | None = None
    max_weight_kg: int | None = None
    current_location: str | None = None
    notes: str | None = None


class EquipmentRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    asset_number: str
    equipment_type: str
    license_plate: str
    vin: str
    make: str
    model: str
    year: int
    carrier_id: int | None
    status: str
    is_temperature_controlled: bool
    temperature_setpoint_c: float
    max_weight_kg: int
    current_location: str
    notes: str
    created_at: datetime
    updated_at: datetime


class EquipmentMovementCreate(BaseModel):
    equipment_id: int
    from_location: str = ""
    to_location: str = ""
    moved_by: str = ""
    appointment_id: int | None = None
    notes: str = ""


class EquipmentMovementRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    equipment_id: int
    from_location: str
    to_location: str
    moved_at: datetime
    moved_by: str
    appointment_id: int | None
    notes: str


class EquipmentMaintenanceCreate(BaseModel):
    equipment_id: int
    maintenance_type: str = ""
    description: str = ""
    scheduled_at: datetime | None = None
    odometer_km: int = 0
    cost_minor: int = 0
    vendor: str = ""


class EquipmentMaintenanceRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    equipment_id: int
    maintenance_type: str
    description: str
    scheduled_at: datetime | None
    completed_at: datetime | None
    odometer_km: int
    cost_minor: int
    vendor: str
    status: str
    created_at: datetime
