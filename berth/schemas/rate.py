"""Rate and surcharge schemas."""

from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, ConfigDict


class RateCreate(BaseModel):
    code: str
    name: str = ""
    rate_type: str = "per_hour"
    amount_minor: int = 0
    currency: str = "USD"


class RateRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    code: str
    name: str
    rate_type: str
    amount_minor: int
    currency: str
    active: bool
    created_at: datetime


class SurchargeCreate(BaseModel):
    code: str
    name: str = ""
    kind: str = "flat"
    value_minor: int = 0
    applies_to: str = "invoice"


class SurchargeRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    code: str
    name: str
    kind: str
    value_minor: int
    applies_to: str
    active: bool
    created_at: datetime
