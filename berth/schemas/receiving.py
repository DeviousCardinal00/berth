"""Receiving order schemas."""

from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, ConfigDict


class ReceivingOrderCreate(BaseModel):
    carrier_id: int | None = None
    expected_pallets: int = 0


class ReceivingLineCreate(BaseModel):
    sku_id: int
    expected_quantity: int


class ReceivingLineRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    sku_id: int
    expected_quantity: int
    received_quantity: int


class ReceivingOrderRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    order_number: str
    appointment_id: int | None
    carrier_id: int | None
    status: str
    expected_pallets: int
    received_pallets: int
    created_at: datetime
    updated_at: datetime
    lines: list[ReceivingLineRead] = []


class ReceiveLineRequest(BaseModel):
    quantity: int
