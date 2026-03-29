"""Immutable audit log of every state-changing action."""

from __future__ import annotations

import json
from datetime import datetime

from sqlalchemy import Index, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from berth.db import Base
from berth.dbtypes import UTCDateTime
from berth.timeutil import utcnow


class AuditLog(Base):
    __tablename__ = "audit_logs"
    __table_args__ = (Index("ix_audit_entity", "entity_type", "entity_id"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    entity_type: Mapped[str] = mapped_column(String(60), index=True)
    entity_id: Mapped[int] = mapped_column(index=True)
    action: Mapped[str] = mapped_column(String(60))
    user_id: Mapped[int | None] = mapped_column(nullable=True)
    changes: Mapped[str] = mapped_column(Text, default="{}")
    created_at: Mapped[datetime] = mapped_column(UTCDateTime, default=utcnow)

    def set_changes(self, data: dict) -> None:
        self.changes = json.dumps(data, default=str)

    @property
    def changes_dict(self) -> dict:
        try:
            return json.loads(self.changes)
        except (json.JSONDecodeError, TypeError):
            return {}
