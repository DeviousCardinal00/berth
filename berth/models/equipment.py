"""Equipment entities: trailers, chassis, tractors, and containers.

Physical assets that move through the yard. Trailers are the primary unit
scheduled on appointments and tracked against docks and yard bays.
"""

from __future__ import annotations

from datetime import datetime
from enum import Enum

from sqlalchemy import Boolean, ForeignKey, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from berth.db import Base
from berth.dbtypes import UTCDateTime
from berth.timeutil import utcnow


class EquipmentType(str, Enum):
    TRAILER = "trailer"
    CHASSIS = "chassis"
    TRACTOR = "tractor"
    CONTAINER = "container"
    VAN = "van"
    REEFER = "reefer"
    FLATBED = "flatbed"
    TANKER = "tanker"


class EquipmentStatus(str, Enum):
    AVAILABLE = "available"
    IN_USE = "in_use"
    IN_TRANSIT = "in_transit"
    OUT_OF_SERVICE = "out_of_service"
    RETIRED = "retired"


class Equipment(Base):
    __tablename__ = "equipment"

    id: Mapped[int] = mapped_column(primary_key=True)
    asset_number: Mapped[str] = mapped_column(String(60), unique=True, index=True)
    equipment_type: Mapped[str] = mapped_column(
        String(20), default=EquipmentType.TRAILER.value
    )
    license_plate: Mapped[str] = mapped_column(String(30), default="")
    vin: Mapped[str] = mapped_column(String(30), default="")
    make: Mapped[str] = mapped_column(String(60), default="")
    model: Mapped[str] = mapped_column(String(60), default="")
    year: Mapped[int] = mapped_column(default=0)
    carrier_id: Mapped[int | None] = mapped_column(ForeignKey("carriers.id"), nullable=True)
    status: Mapped[str] = mapped_column(String(20), default=EquipmentStatus.AVAILABLE.value)
    is_temperature_controlled: Mapped[bool] = mapped_column(Boolean, default=False)
    temperature_setpoint_c: Mapped[float] = mapped_column(default=0.0)
    max_weight_kg: Mapped[int] = mapped_column(default=0)
    current_location: Mapped[str] = mapped_column(String(120), default="")
    notes: Mapped[str] = mapped_column(String(500), default="")
    created_at: Mapped[datetime] = mapped_column(UTCDateTime, default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(
        UTCDateTime, default=utcnow, onupdate=utcnow
    )

    movements: Mapped[list[EquipmentMovement]] = relationship(
        back_populates="equipment", cascade="all, delete-orphan"
    )
    maintenance: Mapped[list[EquipmentMaintenance]] = relationship(
        back_populates="equipment", cascade="all, delete-orphan"
    )


class EquipmentMovement(Base):
    """Audit trail of equipment moving between locations/docks/yards."""

    __tablename__ = "equipment_movements"

    id: Mapped[int] = mapped_column(primary_key=True)
    equipment_id: Mapped[int] = mapped_column(ForeignKey("equipment.id"), nullable=False)
    from_location: Mapped[str] = mapped_column(String(120), default="")
    to_location: Mapped[str] = mapped_column(String(120), default="")
    moved_at: Mapped[datetime] = mapped_column(UTCDateTime, default=utcnow)
    moved_by: Mapped[str] = mapped_column(String(80), default="")
    appointment_id: Mapped[int | None] = mapped_column(
        ForeignKey("appointments.id"), nullable=True
    )
    notes: Mapped[str] = mapped_column(String(500), default="")

    equipment: Mapped[Equipment] = relationship(back_populates="movements")


class EquipmentMaintenance(Base):
    """Scheduled and completed maintenance events for equipment."""

    __tablename__ = "equipment_maintenance"

    id: Mapped[int] = mapped_column(primary_key=True)
    equipment_id: Mapped[int] = mapped_column(ForeignKey("equipment.id"), nullable=False)
    maintenance_type: Mapped[str] = mapped_column(String(40), default="")
    description: Mapped[str] = mapped_column(String(500), default="")
    scheduled_at: Mapped[datetime | None] = mapped_column(UTCDateTime, nullable=True)
    completed_at: Mapped[datetime | None] = mapped_column(UTCDateTime, nullable=True)
    odometer_km: Mapped[int] = mapped_column(default=0)
    cost_minor: Mapped[int] = mapped_column(default=0)
    vendor: Mapped[str] = mapped_column(String(120), default="")
    status: Mapped[str] = mapped_column(String(20), default="scheduled")
    created_at: Mapped[datetime] = mapped_column(UTCDateTime, default=utcnow)

    equipment: Mapped[Equipment] = relationship(back_populates="maintenance")
