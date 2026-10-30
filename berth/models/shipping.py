"""Shipping orders: outbound loads with line items."""

from __future__ import annotations

from datetime import datetime
from enum import Enum

from sqlalchemy import ForeignKey, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from berth.db import Base
from berth.dbtypes import UTCDateTime
from berth.timeutil import utcnow


class ShippingStatus(str, Enum):
    DRAFT = "draft"
    PICKING = "picking"
    STAGED = "staged"
    AT_DOCK = "at_dock"
    SHIPPED = "shipped"
    CANCELLED = "cancelled"


class ShippingOrder(Base):
    __tablename__ = "shipping_orders"

    id: Mapped[int] = mapped_column(primary_key=True)
    order_number: Mapped[str] = mapped_column(String(60), unique=True, index=True)
    appointment_id: Mapped[int | None] = mapped_column(
        ForeignKey("appointments.id"), nullable=True
    )
    carrier_id: Mapped[int | None] = mapped_column(ForeignKey("carriers.id"), nullable=True)
    status: Mapped[str] = mapped_column(String(20), default=ShippingStatus.DRAFT.value)
    bol_number: Mapped[str] = mapped_column(String(60), default="")
    expected_pallets: Mapped[int] = mapped_column(default=0)
    shipped_pallets: Mapped[int] = mapped_column(default=0)
    created_at: Mapped[datetime] = mapped_column(UTCDateTime, default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(
        UTCDateTime, default=utcnow, onupdate=utcnow
    )

    lines: Mapped[list[ShippingOrderLine]] = relationship(
        back_populates="order", cascade="all, delete-orphan"
    )


class ShippingOrderLine(Base):
    __tablename__ = "shipping_order_lines"

    id: Mapped[int] = mapped_column(primary_key=True)
    order_id: Mapped[int] = mapped_column(ForeignKey("shipping_orders.id"), nullable=False)
    sku_id: Mapped[int] = mapped_column(ForeignKey("skus.id"), nullable=False)
    expected_quantity: Mapped[int] = mapped_column(default=0)
    shipped_quantity: Mapped[int] = mapped_column(default=0)

    order: Mapped[ShippingOrder] = relationship(back_populates="lines")
