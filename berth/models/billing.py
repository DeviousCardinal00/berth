"""Billing entities: billing rules, rate cards, and accessorial charges.

Billing rules encode how fees are computed for detention, storage, and
throughput. Accessorial charges are one-off line items attached to an
appointment or carrier (e.g. lumper fees, fuel surcharge, waiting time).
"""

from __future__ import annotations

from datetime import datetime

from sqlalchemy import Boolean, ForeignKey, String
from sqlalchemy.orm import Mapped, mapped_column

from berth.db import Base
from berth.dbtypes import UTCDateTime
from berth.timeutil import utcnow


class BillingRule(Base):
    """A pricing rule / rate card entry for an accessorial fee structure."""

    __tablename__ = "billing_rules"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(150))
    rule_type: Mapped[str] = mapped_column(String(30), default="")
    carrier_id: Mapped[int | None] = mapped_column(
        ForeignKey("carriers.id"), nullable=True
    )
    sku_id: Mapped[int | None] = mapped_column(ForeignKey("skus.id"), nullable=True)
    dock_id: Mapped[int | None] = mapped_column(ForeignKey("docks.id"), nullable=True)
    applies_to: Mapped[str] = mapped_column(String(30), default="all")
    unit: Mapped[str] = mapped_column(String(20), default="")
    rate_minor: Mapped[int] = mapped_column(default=0)
    minimum_charge_minor: Mapped[int] = mapped_column(default=0)
    effective_from: Mapped[datetime | None] = mapped_column(UTCDateTime, nullable=True)
    effective_to: Mapped[datetime | None] = mapped_column(UTCDateTime, nullable=True)
    active: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[datetime] = mapped_column(UTCDateTime, default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(
        UTCDateTime, default=utcnow, onupdate=utcnow
    )


class AccessorialCharge(Base):
    """A concrete charge line item, typically tied to an appointment."""

    __tablename__ = "accessorial_charges"

    id: Mapped[int] = mapped_column(primary_key=True)
    appointment_id: Mapped[int | None] = mapped_column(
        ForeignKey("appointments.id"), nullable=True
    )
    carrier_id: Mapped[int | None] = mapped_column(
        ForeignKey("carriers.id"), nullable=True
    )
    code: Mapped[str] = mapped_column(String(30))
    description: Mapped[str] = mapped_column(String(300), default="")
    quantity: Mapped[int] = mapped_column(default=1)
    unit_price_minor: Mapped[int] = mapped_column(default=0)
    amount_minor: Mapped[int] = mapped_column(default=0)
    invoiced: Mapped[bool] = mapped_column(Boolean, default=False)
    created_at: Mapped[datetime] = mapped_column(UTCDateTime, default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(
        UTCDateTime, default=utcnow, onupdate=utcnow
    )
