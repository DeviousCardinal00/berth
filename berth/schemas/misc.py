"""Audit log and notification schemas."""

from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, ConfigDict


class AuditLogRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    entity_type: str
    entity_id: int
    action: str
    user_id: int | None
    changes: str
    created_at: datetime


class NotificationCreate(BaseModel):
    recipient: str
    subject: str = ""
    body: str = ""
    channel: str = "email"
    entity_type: str = ""
    entity_id: int = 0


class NotificationRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    recipient: str
    channel: str
    subject: str
    body: str
    status: str
    retry_count: int
    entity_type: str
    entity_id: int
    created_at: datetime
    sent_at: datetime | None
