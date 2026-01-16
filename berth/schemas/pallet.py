"""Pallet and SKU schemas."""

from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, ConfigDict


class SkuCreate(BaseModel):
    sku: str
    description: str = ""
    unit_of_measure: str = "EA"
    weight_kg: float = 0.0


class SkuRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    sku: str
    description: str
    unit_of_measure: str
    weight_kg: float
    active: bool
    created_at: datetime


class PalletCreate(BaseModel):
    sku_id: int | None = None
    quantity: int = 0


class PalletRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    pallet_number: str
    sku_id: int | None
    quantity: int
    status: str
    location_id: int | None
    created_at: datetime
    updated_at: datetime


class PalletStatusUpdate(BaseModel):
    status: str
