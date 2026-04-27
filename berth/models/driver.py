"""Driver entities: drivers, their credentials, and hours-of-service logs."""

from __future__ import annotations

from datetime import datetime
from enum import Enum

from sqlalchemy import ForeignKey, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from berth.db import Base
from berth.dbtypes import UTCDateTime
from berth.timeutil import utcnow


class DriverStatus(str, Enum):
    ACTIVE = "active"
    ON_DUTY = "on_duty"
    OFF_DUTY = "off_duty"
    SUSPENDED = "suspended"
    TERMINATED = "terminated"


class Driver(Base):
    __tablename__ = "drivers"

    id: Mapped[int] = mapped_column(primary_key=True)
    first_name: Mapped[str] = mapped_column(String(80), default="")
    last_name: Mapped[str] = mapped_column(String(80), default="")
    cdl_number: Mapped[str] = mapped_column(String(40), unique=True, index=True)
    phone: Mapped[str] = mapped_column(String(30), default="")
    email: Mapped[str] = mapped_column(String(320), default="")
    home_terminal: Mapped[str] = mapped_column(String(120), default="")
    carrier_id: Mapped[int | None] = mapped_column(ForeignKey("carriers.id"), nullable=True)
    status: Mapped[str] = mapped_column(String(20), default=DriverStatus.ACTIVE.value)
    license_expiry: Mapped[datetime | None] = mapped_column(UTCDateTime, nullable=True)
    medical_card_expiry: Mapped[datetime | None] = mapped_column(UTCDateTime, nullable=True)
    created_at: Mapped[datetime] = mapped_column(UTCDateTime, default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(
        UTCDateTime, default=utcnow, onupdate=utcnow
    )

    assignments: Mapped[list[DriverAssignment]] = relationship(
        back_populates="driver", cascade="all, delete-orphan"
    )
    hos_logs: Mapped[list[HosLog]] = relationship(
        back_populates="driver", cascade="all, delete-orphan"
    )
    endorsements: Mapped[list[DriverEndorsement]] = relationship(
        back_populates="driver", cascade="all, delete-orphan"
    )


class AssignmentStatus(str, Enum):
    PLANNED = "planned"
    ASSIGNED = "assigned"
    DISPATCHED = "dispatched"
    COMPLETED = "completed"
    CANCELLED = "cancelled"


class DriverAssignment(Base):
    __tablename__ = "driver_assignments"

    id: Mapped[int] = mapped_column(primary_key=True)
    driver_id: Mapped[int] = mapped_column(ForeignKey("drivers.id"), nullable=False)
    equipment_id: Mapped[int | None] = mapped_column(ForeignKey("equipment.id"), nullable=True)
    appointment_id: Mapped[int | None] = mapped_column(
        ForeignKey("appointments.id"), nullable=True
    )
    status: Mapped[str] = mapped_column(String(20), default=AssignmentStatus.PLANNED.value)
    trip_origin: Mapped[str] = mapped_column(String(120), default="")
    trip_destination: Mapped[str] = mapped_column(String(120), default="")
    planned_departure: Mapped[datetime | None] = mapped_column(UTCDateTime, nullable=True)
    planned_arrival: Mapped[datetime | None] = mapped_column(UTCDateTime, nullable=True)
    notes: Mapped[str] = mapped_column(String(500), default="")
    created_at: Mapped[datetime] = mapped_column(UTCDateTime, default=utcnow)

    driver: Mapped[Driver] = relationship(back_populates="assignments")


class HosStatus(str, Enum):
    OFF_DUTY = "off_duty"
    SLEEPER = "sleeper"
    DRIVING = "driving"
    ON_DUTY_NOT_DRIVING = "on_duty"


class HosLog(Base):
    __tablename__ = "hos_logs"

    id: Mapped[int] = mapped_column(primary_key=True)
    driver_id: Mapped[int] = mapped_column(ForeignKey("drivers.id"), nullable=False)
    status: Mapped[str] = mapped_column(String(20), default=HosStatus.OFF_DUTY.value)
    start_at: Mapped[datetime] = mapped_column(UTCDateTime, nullable=False)
    end_at: Mapped[datetime | None] = mapped_column(UTCDateTime, nullable=True)
    location: Mapped[str] = mapped_column(String(120), default="")
    notes: Mapped[str] = mapped_column(String(300), default="")
    created_at: Mapped[datetime] = mapped_column(UTCDateTime, default=utcnow)

    driver: Mapped[Driver] = relationship(back_populates="hos_logs")


class DriverEndorsement(Base):
    __tablename__ = "driver_endorsements"

    id: Mapped[int] = mapped_column(primary_key=True)
    driver_id: Mapped[int] = mapped_column(ForeignKey("drivers.id"), nullable=False)
    code: Mapped[str] = mapped_column(String(10), default="")
    description: Mapped[str] = mapped_column(String(200), default="")
    issued_at: Mapped[datetime | None] = mapped_column(UTCDateTime, nullable=True)
    expires_at: Mapped[datetime | None] = mapped_column(UTCDateTime, nullable=True)

    driver: Mapped[Driver] = relationship(back_populates="endorsements")
