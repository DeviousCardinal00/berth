"""Cost schemas."""

from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class CostCenterCreate(BaseModel):
    code: str = Field(min_length=1, max_length=20)
    name: str = ""
    gl_account: str = ""
    active: bool = True


class CostCenterUpdate(BaseModel):
    name: str | None = None
    gl_account: str | None = None
    active: bool | None = None


class CostCenterRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    code: str
    name: str
    gl_account: str
    active: bool
    created_at: datetime
    updated_at: datetime


class CostEntryCreate(BaseModel):
    center_id: int
    appointment_id: int | None = None
    description: str = ""
    amount_minor: int = 0
    entry_date: datetime | None = None


class CostEntryRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    center_id: int
    appointment_id: int | None
    description: str
    amount_minor: int
    entry_date: datetime | None
    posted: bool
    created_at: datetime
    updated_at: datetime
