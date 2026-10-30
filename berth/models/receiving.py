"""Receiving orders: inbound loads with line items."""

from __future__ import annotations

from datetime import datetime
from enum import Enum

from sqlalchemy import ForeignKey, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from berth.db import Base
from berth.dbtypes import UTCDateTime
from berth.timeutil import utcnow


class ReceivingStatus(str, Enum):
    DRAFT = "draft"
    IN_TRANSIT = "in_transit"
    AT_DOCK = "at_dock"
    RECEIVED = "received"
    CANCELLED = "cancelled"


class ReceivingOrder(Base):
    __tablename__ = "receiving_orders"

    id: Mapped[int] = mapped_column(primary_key=True)
    order_number: Mapped[str] = mapped_column(String(60), unique=True, index=True)
    appointment_id: Mapped[int | None] = mapped_column(
        ForeignKey("appointments.id"), nullable=True
    )
    carrier_id: Mapped[int | None] = mapped_column(ForeignKey("carriers.id"), nullable=True)
    status: Mapped[str] = mapped_column(String(20), default=ReceivingStatus.DRAFT.value)
    expected_pallets: Mapped[int] = mapped_column(default=0)
    received_pallets: Mapped[int] = mapped_column(default=0)
    created_at: Mapped[datetime] = mapped_column(UTCDateTime, default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(
        UTCDateTime, default=utcnow, onupdate=utcnow
    )

    lines: Mapped[list[ReceivingOrderLine]] = relationship(
        back_populates="order", cascade="all, delete-orphan"
    )


class ReceivingOrderLine(Base):
    __tablename__ = "receiving_order_lines"

    id: Mapped[int] = mapped_column(primary_key=True)
    order_id: Mapped[int] = mapped_column(ForeignKey("receiving_orders.id"), nullable=False)
    sku_id: Mapped[int] = mapped_column(ForeignKey("skus.id"), nullable=False)
    expected_quantity: Mapped[int] = mapped_column(default=0)
    received_quantity: Mapped[int] = mapped_column(default=0)

    order: Mapped[ReceivingOrder] = relationship(back_populates="lines")
