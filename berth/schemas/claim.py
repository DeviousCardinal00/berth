"""Damage claim schemas."""

from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class DamageClaimCreate(BaseModel):
    claim_number: str = Field(min_length=1, max_length=60)
    appointment_id: int | None = None
    carrier_id: int | None = None
    damage_type: str = ""
    description: str = ""
    estimated_cost_minor: int = 0
    status: str = "open"


class DamageClaimUpdate(BaseModel):
    appointment_id: int | None = None
    carrier_id: int | None = None
    damage_type: str | None = None
    description: str | None = None
    estimated_cost_minor: int | None = None
    status: str | None = None


class DamageClaimRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    claim_number: str
    appointment_id: int | None
    carrier_id: int | None
    damage_type: str
    description: str
    estimated_cost_minor: int
    status: str
    filed_at: datetime | None
    resolved_at: datetime | None
    resolution: str
    created_at: datetime
    updated_at: datetime


class ClaimPhotoCreate(BaseModel):
    claim_id: int
    url: str = ""
    caption: str = ""


class ClaimPhotoRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    claim_id: int
    url: str
    caption: str
    taken_at: datetime
