"""Dock entity and dock assignment rules."""

from __future__ import annotations

from datetime import datetime
from enum import Enum

from sqlalchemy import Boolean, ForeignKey, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from berth.db import Base
from berth.dbtypes import UTCDateTime
from berth.timeutil import utcnow


class DockType(str, Enum):
    RECEIVING = "receiving"
    SHIPPING = "shipping"
    DUAL = "dual"


class Dock(Base):
    __tablename__ = "docks"

    id: Mapped[int] = mapped_column(primary_key=True)
    code: Mapped[str] = mapped_column(String(20), unique=True, index=True)
    name: Mapped[str] = mapped_column(String(200), default="")
    dock_type: Mapped[str] = mapped_column(String(20), default=DockType.DUAL.value)
    active: Mapped[bool] = mapped_column(Boolean, default=True)
    allow_live_unload: Mapped[bool] = mapped_column(Boolean, default=False)
    allow_drop: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[datetime] = mapped_column(UTCDateTime, default=utcnow)


class DockAssignmentRule(Base):
    __tablename__ = "dock_assignment_rules"
    __table_args__ = (UniqueConstraint("dock_id", "priority", name="uq_dock_rule_priority"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    dock_id: Mapped[int] = mapped_column(ForeignKey("docks.id"), nullable=False)
    carrier_id: Mapped[int | None] = mapped_column(ForeignKey("carriers.id"), nullable=True)
    operation: Mapped[str | None] = mapped_column(String(20), nullable=True)
    trailer_type: Mapped[str | None] = mapped_column(String(50), nullable=True)
    priority: Mapped[int] = mapped_column(default=0)
    enabled: Mapped[bool] = mapped_column(Boolean, default=True)
