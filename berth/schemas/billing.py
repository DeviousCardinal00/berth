"""Billing schemas."""

from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class BillingRuleCreate(BaseModel):
    name: str = Field(min_length=1, max_length=150)
    rule_type: str = ""
    carrier_id: int | None = None
    sku_id: int | None = None
    dock_id: int | None = None
    applies_to: str = "all"
    unit: str = ""
    rate_minor: int = 0
    minimum_charge_minor: int = 0
    effective_from: datetime | None = None
    effective_to: datetime | None = None
    active: bool = True


class BillingRuleUpdate(BaseModel):
    name: str | None = None
    rule_type: str | None = None
    carrier_id: int | None = None
    sku_id: int | None = None
    dock_id: int | None = None
    applies_to: str | None = None
    unit: str | None = None
    rate_minor: int | None = None
    minimum_charge_minor: int | None = None
    effective_from: datetime | None = None
    effective_to: datetime | None = None


class BillingRuleRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    rule_type: str
    carrier_id: int | None
    sku_id: int | None
    dock_id: int | None
    applies_to: str
    unit: str
    rate_minor: int
    minimum_charge_minor: int
    effective_from: datetime | None
    effective_to: datetime | None
    active: bool
    created_at: datetime
    updated_at: datetime


class AccessorialChargeCreate(BaseModel):
    appointment_id: int | None = None
    carrier_id: int | None = None
    code: str = Field(min_length=1, max_length=30)
    description: str = ""
    quantity: int = 1
    unit_price_minor: int = 0


class AccessorialChargeRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    appointment_id: int | None
    carrier_id: int | None
    code: str
    description: str
    quantity: int
    unit_price_minor: int
    amount_minor: int
    invoiced: bool
    created_at: datetime
    updated_at: datetime
