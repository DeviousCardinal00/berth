"""API key schemas."""

from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, ConfigDict


class APIKeyCreate(BaseModel):
    user_id: int | None = None
    label: str = ""
    expires_at: datetime | None = None


class APIKeyRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    user_id: int | None
    label: str
    key_prefix: str
    active: bool
    last_used_at: datetime | None
    created_at: datetime
    expires_at: datetime | None


class APIKeyCreated(BaseModel):
    id: int
    label: str
    key_prefix: str
    api_key: str
