"""Dock schemas."""

from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class DockCreate(BaseModel):
    code: str = Field(min_length=1, max_length=20)
    name: str = ""
    dock_type: str = "dual"
    allow_live_unload: bool = False
    allow_drop: bool = True
    active: bool = True


class DockUpdate(BaseModel):
    name: str | None = None
    dock_type: str | None = None
    allow_live_unload: bool | None = None
    allow_drop: bool | None = None
    active: bool | None = None


class DockRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    code: str
    name: str
    dock_type: str
    active: bool
    allow_live_unload: bool
    allow_drop: bool
    created_at: datetime


class DockAssignmentRuleCreate(BaseModel):
    dock_id: int
    carrier_id: int | None = None
    operation: str | None = None
    trailer_type: str | None = None
    priority: int = 0
    enabled: bool = True


class DockAssignmentRuleRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    dock_id: int
    carrier_id: int | None
    operation: str | None
    trailer_type: str | None
    priority: int
    enabled: bool
