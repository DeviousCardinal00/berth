"""Location entities: facilities, warehouse zones, and staging locations.

Facilities are the physical warehouses or yards. Each facility is divided into
warehouse zones (e.g. dry, cold, hazmat) which are further subdivided into
individual staging locations (aisle/rack/level slots) used to hold pallets.
"""

from __future__ import annotations

from datetime import datetime

from sqlalchemy import Boolean, ForeignKey, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from berth.db import Base
from berth.dbtypes import UTCDateTime
from berth.timeutil import utcnow


class Facility(Base):
    """A physical warehouse or yard site."""

    __tablename__ = "facilities"

    id: Mapped[int] = mapped_column(primary_key=True)
    code: Mapped[str] = mapped_column(String(20), unique=True, index=True)
    name: Mapped[str] = mapped_column(String(200), default="")
    address_line1: Mapped[str] = mapped_column(String(200), default="")
    city: Mapped[str] = mapped_column(String(100), default="")
    state: Mapped[str] = mapped_column(String(50), default="")
    postal: Mapped[str] = mapped_column(String(20), default="")
    active: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[datetime] = mapped_column(UTCDateTime, default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(
        UTCDateTime, default=utcnow, onupdate=utcnow
    )

    zones: Mapped[list[WarehouseZone]] = relationship(
        back_populates="facility", cascade="all, delete-orphan"
    )


class WarehouseZone(Base):
    """A storage zone within a facility (dry, cold, hazmat, etc.)."""

    __tablename__ = "warehouse_zones"

    id: Mapped[int] = mapped_column(primary_key=True)
    facility_id: Mapped[int] = mapped_column(
        ForeignKey("facilities.id"), nullable=False
    )
    name: Mapped[str] = mapped_column(String(120), default="")
    zone_type: Mapped[str] = mapped_column(String(30), default="")
    capacity_bays: Mapped[int] = mapped_column(default=0)
    active: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[datetime] = mapped_column(UTCDateTime, default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(
        UTCDateTime, default=utcnow, onupdate=utcnow
    )

    facility: Mapped[Facility] = relationship(back_populates="zones")
    staging_locations: Mapped[list[StagingLocation]] = relationship(
        back_populates="zone", cascade="all, delete-orphan"
    )


class StagingLocation(Base):
    """A single staging slot (aisle/rack/level) inside a warehouse zone."""

    __tablename__ = "staging_locations"

    id: Mapped[int] = mapped_column(primary_key=True)
    zone_id: Mapped[int] = mapped_column(
        ForeignKey("warehouse_zones.id"), nullable=False
    )
    location_code: Mapped[str] = mapped_column(String(30), unique=True, index=True)
    aisle: Mapped[str] = mapped_column(String(20), default="")
    rack: Mapped[str] = mapped_column(String(20), default="")
    level: Mapped[str] = mapped_column(String(20), default="")
    occupied: Mapped[bool] = mapped_column(Boolean, default=False)
    notes: Mapped[str] = mapped_column(String(300), default="")
    created_at: Mapped[datetime] = mapped_column(UTCDateTime, default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(
        UTCDateTime, default=utcnow, onupdate=utcnow
    )

    zone: Mapped[WarehouseZone] = relationship(back_populates="staging_locations")
