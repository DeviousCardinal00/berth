"""Shipping order schemas."""

from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, ConfigDict


class ShippingOrderCreate(BaseModel):
    carrier_id: int | None = None
    bol_number: str = ""
    expected_pallets: int = 0


class ShippingLineCreate(BaseModel):
    sku_id: int
    expected_quantity: int


class ShippingLineRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    sku_id: int
    expected_quantity: int
    shipped_quantity: int


class ShippingOrderRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    order_number: str
    appointment_id: int | None
    carrier_id: int | None
    status: str
    bol_number: str
    expected_pallets: int
    shipped_pallets: int
    created_at: datetime
    updated_at: datetime
    lines: list[ShippingLineRead] = []


class ShipLineRequest(BaseModel):
    quantity: int
