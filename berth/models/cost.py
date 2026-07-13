"""Cost entities: cost centers and general-ledger chargeback entries.

Cost centers group expenses by business unit; cost entries record chargebacks
(tracked in minor currency units) against appointments and GL accounts.
"""

from __future__ import annotations

from datetime import datetime

from sqlalchemy import Boolean, ForeignKey, Integer, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from berth.db import Base
from berth.dbtypes import UTCDateTime
from berth.timeutil import utcnow


class CostCenter(Base):
    __tablename__ = "cost_centers"

    id: Mapped[int] = mapped_column(primary_key=True)
    code: Mapped[str] = mapped_column(String(20), unique=True, index=True)
    name: Mapped[str] = mapped_column(String(200), default="")
    gl_account: Mapped[str] = mapped_column(String(40), default="")
    active: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[datetime] = mapped_column(UTCDateTime, default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(
        UTCDateTime, default=utcnow, onupdate=utcnow
    )

    entries: Mapped[list[CostEntry]] = relationship(
        back_populates="center", cascade="all, delete-orphan"
    )


class CostEntry(Base):
    """A single chargeback/expense recorded against a cost center."""

    __tablename__ = "cost_entries"

    id: Mapped[int] = mapped_column(primary_key=True)
    center_id: Mapped[int] = mapped_column(
        ForeignKey("cost_centers.id"), nullable=False
    )
    appointment_id: Mapped[int | None] = mapped_column(
        ForeignKey("appointments.id"), nullable=True
    )
    description: Mapped[str] = mapped_column(String(300), default="")
    amount_minor: Mapped[int] = mapped_column(Integer, default=0)
    entry_date: Mapped[datetime | None] = mapped_column(UTCDateTime, nullable=True)
    posted: Mapped[bool] = mapped_column(Boolean, default=False)
    created_at: Mapped[datetime] = mapped_column(UTCDateTime, default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(
        UTCDateTime, default=utcnow, onupdate=utcnow
    )

    center: Mapped[CostCenter] = relationship(back_populates="entries")
