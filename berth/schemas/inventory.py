"""Inventory schemas."""

from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, ConfigDict


class StockLocationCreate(BaseModel):
    code: str
    name: str = ""
    location_type: str = "rack"


class StockLocationRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    code: str
    name: str
    location_type: str


class InventoryMoveCreate(BaseModel):
    sku_id: int
    from_location_id: int | None = None
    to_location_id: int | None = None
    quantity: int
    move_type: str = "internal"
    reference: str = ""


class InventoryMoveRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    sku_id: int | None
    from_location_id: int | None
    to_location_id: int | None
    quantity: int
    move_type: str
    reference: str
    created_at: datetime
