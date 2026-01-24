"""Inventory: stock locations and inventory moves."""

from __future__ import annotations

from datetime import datetime

from sqlalchemy import ForeignKey, String
from sqlalchemy.orm import Mapped, mapped_column

from berth.db import Base
from berth.dbtypes import UTCDateTime
from berth.timeutil import utcnow


class StockLocation(Base):
    __tablename__ = "stock_locations"

    id: Mapped[int] = mapped_column(primary_key=True)
    code: Mapped[str] = mapped_column(String(60), unique=True, index=True)
    name: Mapped[str] = mapped_column(String(200), default="")
    location_type: Mapped[str] = mapped_column(String(30), default="rack")


class InventoryMove(Base):
    __tablename__ = "inventory_moves"

    id: Mapped[int] = mapped_column(primary_key=True)
    sku_id: Mapped[int | None] = mapped_column(ForeignKey("skus.id"), nullable=True)
    from_location_id: Mapped[int | None] = mapped_column(
        ForeignKey("stock_locations.id"), nullable=True
    )
    to_location_id: Mapped[int | None] = mapped_column(
        ForeignKey("stock_locations.id"), nullable=True
    )
    quantity: Mapped[int] = mapped_column(default=0)
    move_type: Mapped[str] = mapped_column(String(30), default="internal")
    reference: Mapped[str] = mapped_column(String(120), default="")
    created_at: Mapped[datetime] = mapped_column(UTCDateTime, default=utcnow)
