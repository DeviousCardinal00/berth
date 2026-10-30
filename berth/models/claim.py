"""Cargo damage claims: filed against carriers for damaged freight."""

from __future__ import annotations

from datetime import datetime

from sqlalchemy import ForeignKey, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from berth.db import Base
from berth.dbtypes import UTCDateTime
from berth.timeutil import utcnow


class DamageClaim(Base):
    __tablename__ = "damage_claims"

    id: Mapped[int] = mapped_column(primary_key=True)
    claim_number: Mapped[str] = mapped_column(String(60), unique=True, index=True)
    appointment_id: Mapped[int | None] = mapped_column(
        ForeignKey("appointments.id"), nullable=True
    )
    carrier_id: Mapped[int | None] = mapped_column(
        ForeignKey("carriers.id"), nullable=True
    )
    damage_type: Mapped[str] = mapped_column(String(40), default="")
    description: Mapped[str] = mapped_column(String(500), default="")
    estimated_cost_minor: Mapped[int] = mapped_column(default=0)
    status: Mapped[str] = mapped_column(String(20), default="open")
    filed_at: Mapped[datetime | None] = mapped_column(UTCDateTime, nullable=True)
    resolved_at: Mapped[datetime | None] = mapped_column(UTCDateTime, nullable=True)
    resolution: Mapped[str] = mapped_column(String(500), default="")
    created_at: Mapped[datetime] = mapped_column(UTCDateTime, default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(
        UTCDateTime, default=utcnow, onupdate=utcnow
    )

    photos: Mapped[list[ClaimPhoto]] = relationship(
        back_populates="claim", cascade="all, delete-orphan"
    )


class ClaimPhoto(Base):
    __tablename__ = "claim_photos"

    id: Mapped[int] = mapped_column(primary_key=True)
    claim_id: Mapped[int] = mapped_column(
        ForeignKey("damage_claims.id"), nullable=False
    )
    url: Mapped[str] = mapped_column(String(500), default="")
    caption: Mapped[str] = mapped_column(String(200), default="")
    taken_at: Mapped[datetime] = mapped_column(UTCDateTime, default=utcnow)

    claim: Mapped[DamageClaim] = relationship(back_populates="photos")
