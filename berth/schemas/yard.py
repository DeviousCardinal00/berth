"""Yard schemas."""

from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class YardBayCreate(BaseModel):
    bay_number: str = Field(min_length=1, max_length=20)


class YardBayRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    bay_number: str
    occupied: bool
    current_trailer_number: str


class YardCreate(BaseModel):
    code: str = Field(min_length=1, max_length=20)
    name: str = ""
    capacity_bays: int = 0
    active: bool = True


class YardRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    code: str
    name: str
    capacity_bays: int
    active: bool
    created_at: datetime
    bays: list[YardBayRead] = []
