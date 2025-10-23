"""Yard and yard-bay entities: physical parking/staging areas for trailers."""

from __future__ import annotations

from datetime import datetime

from sqlalchemy import Boolean, ForeignKey, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from berth.db import Base
from berth.dbtypes import UTCDateTime
from berth.timeutil import utcnow


class Yard(Base):
    __tablename__ = "yards"

    id: Mapped[int] = mapped_column(primary_key=True)
    code: Mapped[str] = mapped_column(String(20), unique=True, index=True)
    name: Mapped[str] = mapped_column(String(200), default="")
    capacity_bays: Mapped[int] = mapped_column(default=0)
    active: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[datetime] = mapped_column(UTCDateTime, default=utcnow)

    bays: Mapped[list[YardBay]] = relationship(
        back_populates="yard", cascade="all, delete-orphan"
    )


class YardBay(Base):
    __tablename__ = "yard_bays"

    id: Mapped[int] = mapped_column(primary_key=True)
    yard_id: Mapped[int] = mapped_column(ForeignKey("yards.id"), nullable=False)
    bay_number: Mapped[str] = mapped_column(String(20), nullable=False)
    occupied: Mapped[bool] = mapped_column(Boolean, default=False)
    current_trailer_number: Mapped[str] = mapped_column(String(60), default="")

    yard: Mapped[Yard] = relationship(back_populates="bays")
