"""Location schemas."""

from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class FacilityCreate(BaseModel):
    code: str = Field(min_length=1, max_length=20)
    name: str = ""
    address_line1: str = ""
    city: str = ""
    state: str = ""
    postal: str = ""
    active: bool = True


class FacilityUpdate(BaseModel):
    name: str | None = None
    address_line1: str | None = None
    city: str | None = None
    state: str | None = None
    postal: str | None = None
    active: bool | None = None


class FacilityRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    code: str
    name: str
    address_line1: str
    city: str
    state: str
    postal: str
    active: bool
    created_at: datetime
    updated_at: datetime


class WarehouseZoneCreate(BaseModel):
    facility_id: int
    name: str = Field(min_length=1, max_length=120)
    zone_type: str = ""
    capacity_bays: int = 0
    active: bool = True


class WarehouseZoneUpdate(BaseModel):
    name: str | None = None
    zone_type: str | None = None
    capacity_bays: int | None = None
    active: bool | None = None


class WarehouseZoneRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    facility_id: int
    name: str
    zone_type: str
    capacity_bays: int
    active: bool
    created_at: datetime
    updated_at: datetime


class StagingLocationCreate(BaseModel):
    zone_id: int
    location_code: str = Field(min_length=1, max_length=30)
    aisle: str = ""
    rack: str = ""
    level: str = ""
    occupied: bool = False
    notes: str = ""


class StagingLocationUpdate(BaseModel):
    aisle: str | None = None
    rack: str | None = None
    level: str | None = None
    occupied: bool | None = None
    notes: str | None = None


class StagingLocationRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    zone_id: int
    location_code: str
    aisle: str
    rack: str
    level: str
    occupied: bool
    notes: str
    created_at: datetime
    updated_at: datetime
