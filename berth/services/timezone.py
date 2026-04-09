"""Warehouse time-zone configuration."""

from __future__ import annotations

from datetime import datetime
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from sqlalchemy import select
from sqlalchemy.orm import Session

from berth.errors import ConflictError, NotFoundError, ValidationError
from berth.models import TimeZoneConfig
from berth.timeutil import to_local


def list_configs(db: Session) -> list[TimeZoneConfig]:
    return list(db.scalars(select(TimeZoneConfig).order_by(TimeZoneConfig.code)))


def get_config(db: Session, config_id: int) -> TimeZoneConfig:
    config = db.get(TimeZoneConfig, config_id)
    if config is None:
        raise NotFoundError(f"Time zone config {config_id} not found")
    return config


def get_by_code(db: Session, code: str) -> TimeZoneConfig | None:
    return db.scalar(select(TimeZoneConfig).where(TimeZoneConfig.code == code))


def create_config(db: Session, *, code: str, iana_name: str, active: bool = True) -> TimeZoneConfig:
    if get_by_code(db, code) is not None:
        raise ConflictError(f"Time zone config {code} already exists")
    _validate_iana(iana_name)
    config = TimeZoneConfig(code=code, iana_name=iana_name, active=active)
    db.add(config)
    db.flush()
    return config


def convert(db: Session, code: str, dt: datetime) -> datetime:
    """Convert a UTC datetime to the warehouse's local time."""
    config = get_by_code(db, code)
    if config is None:
        raise NotFoundError(f"Time zone config {code} not found")
    return to_local(dt, config.iana_name)


def active_timezone(db: Session) -> TimeZoneConfig | None:
    return db.scalar(select(TimeZoneConfig).where(TimeZoneConfig.active.is_(True)).limit(1))


def _validate_iana(name: str) -> None:
    try:
        ZoneInfo(name)
    except ZoneInfoNotFoundError:
        raise ValidationError(f"Unknown IANA time zone {name}") from None


def local_now_for(db: Session, code: str) -> datetime:
    """Current local time in the configured time zone."""
    config = get_by_code(db, code)
    if config is None:
        raise NotFoundError(f"Time zone config {code} not found")
    return datetime.now(ZoneInfo(config.iana_name))


def utc_offset_hours(db: Session, code: str) -> float:
    """Current UTC offset (hours) for a configured time zone."""
    config = get_by_code(db, code)
    if config is None:
        raise NotFoundError(f"Time zone config {code} not found")
    local = datetime.now(ZoneInfo(config.iana_name))
    offset = local.utcoffset()
    return round(offset.total_seconds() / 3600.0, 2) if offset else 0.0


def list_active(db: Session) -> list[TimeZoneConfig]:
    """Convenience alias returning only active configs."""
    return list(db.scalars(select(TimeZoneConfig).where(TimeZoneConfig.active.is_(True))))
