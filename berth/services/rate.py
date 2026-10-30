"""Rates and surcharges."""

from __future__ import annotations

from decimal import Decimal

from sqlalchemy import select
from sqlalchemy.orm import Session

from berth.errors import ConflictError, NotFoundError, ValidationError
from berth.models import Rate, Surcharge


def list_rates(db: Session, *, active_only: bool = False) -> list[Rate]:
    stmt = select(Rate).order_by(Rate.code)
    if active_only:
        stmt = stmt.where(Rate.active.is_(True))
    return list(db.scalars(stmt))


def get_rate(db: Session, rate_id: int) -> Rate:
    rate = db.get(Rate, rate_id)
    if rate is None:
        raise NotFoundError(f"Rate {rate_id} not found")
    return rate


def get_rate_by_code(db: Session, code: str) -> Rate | None:
    return db.scalar(select(Rate).where(Rate.code == code))


def create_rate(
    db: Session,
    *,
    code: str,
    name: str = "",
    rate_type: str = "per_hour",
    amount_minor: int = 0,
    currency: str = "USD",
) -> Rate:
    if amount_minor < 0:
        raise ValidationError("amount_minor must be non-negative")
    if get_rate_by_code(db, code) is not None:
        raise ConflictError(f"Rate {code} already exists")
    rate = Rate(
        code=code,
        name=name,
        rate_type=rate_type,
        amount_minor=amount_minor,
        currency=currency.upper(),
    )
    db.add(rate)
    db.flush()
    return rate


def list_surcharges(db: Session, *, active_only: bool = False) -> list[Surcharge]:
    stmt = select(Surcharge).order_by(Surcharge.code)
    if active_only:
        stmt = stmt.where(Surcharge.active.is_(True))
    return list(db.scalars(stmt))


def get_surcharge_by_code(db: Session, code: str) -> Surcharge | None:
    return db.scalar(select(Surcharge).where(Surcharge.code == code))


def get_surcharge(db: Session, surcharge_id: int) -> Surcharge:
    surcharge = db.get(Surcharge, surcharge_id)
    if surcharge is None:
        raise NotFoundError(f"Surcharge {surcharge_id} not found")
    return surcharge


def set_surcharge_active(db: Session, surcharge_id: int, active: bool) -> Surcharge:
    surcharge = get_surcharge(db, surcharge_id)
    surcharge.active = active
    return surcharge


def create_surcharge(
    db: Session,
    *,
    code: str,
    name: str = "",
    kind: str = "flat",
    value_minor: int = 0,
    applies_to: str = "invoice",
) -> Surcharge:
    if kind not in {"flat", "percentage"}:
        raise ValidationError("kind must be flat or percentage")
    if value_minor < 0:
        raise ValidationError("value_minor must be non-negative")
    if get_surcharge_by_code(db, code) is not None:
        raise ConflictError(f"Surcharge {code} already exists")
    surcharge = Surcharge(
        code=code,
        name=name,
        kind=kind,
        value_minor=value_minor,
        applies_to=applies_to,
    )
    db.add(surcharge)
    db.flush()
    return surcharge


def apply_surcharge(surcharge: Surcharge, base_minor: int) -> int:
    """Apply a surcharge to a base minor-unit amount."""
    if surcharge.kind == "flat":
        return surcharge.value_minor
    # percentage: value_minor is stored in basis points (e.g. 1250 = 12.5%)
    return int(Decimal(base_minor) * Decimal(surcharge.value_minor) / Decimal(10000))


def calculate_for_minutes(rate: Rate, minutes: int) -> int:
    """Bill a time-based rate for a number of minutes."""
    if rate.rate_type == "per_hour":
        hours = Decimal(minutes) / Decimal(60)
        return int((Decimal(rate.amount_minor) * hours).to_integral_value())
    if rate.rate_type == "per_minute":
        return rate.amount_minor * minutes
    if rate.rate_type == "flat":
        return rate.amount_minor
    raise ValidationError(f"Unknown rate type {rate.rate_type}")


def calculate_tiered(base_minor: int, tiers: list[tuple[int, int]]) -> int:
    """Bill a progressive tiered rate.

    ``tiers`` is a list of (upto_minutes, rate_per_minute_minor), where the last
    tier may have ``upto_minutes`` of 0 (or negative) meaning "the remainder".
    """
    if not tiers:
        raise ValidationError("at least one tier is required")
    remaining = base_minor
    total = 0
    previous_bound = 0
    for bound, rate in tiers:
        if remaining <= 0:
            break
        width = remaining if bound <= 0 else min(remaining, bound - previous_bound)
        if width > 0:
            total += width * rate
            remaining -= width
        previous_bound = bound if bound > 0 else previous_bound
    return total


def cheapest_rate(db: Session, *, rate_type: str | None = None) -> Rate | None:
    """Return the lowest active rate of a given type."""
    stmt = select(Rate).where(Rate.active.is_(True))
    if rate_type is not None:
        stmt = stmt.where(Rate.rate_type == rate_type)
    rates = db.scalars(stmt).all()
    if not rates:
        return None
    return min(rates, key=lambda r: r.amount_minor)


def apply_flat_rate(db: Session, code: str) -> int:
    """Return the flat amount for a named rate."""
    rate = get_rate_by_code(db, code)
    if rate is None:
        raise NotFoundError(f"Rate {code} not found")
    return rate.amount_minor


def rate_codes(db: Session, *, active_only: bool = True) -> list[str]:
    """All rate codes, optionally only active ones."""
    rates = list_rates(db, active_only=active_only)
    return [r.code for r in rates]


def deactivate_rate(db: Session, rate_id: int) -> Rate:
    """Mark a rate as inactive."""
    rate = get_rate(db, rate_id)
    rate.active = False
    return rate


def activate_rate(db: Session, rate_id: int) -> Rate:
    """Mark a rate as active."""
    rate = get_rate(db, rate_id)
    rate.active = True
    return rate


def list_rates_by_type(db: Session, rate_type: str) -> list[Rate]:
    """List active rates of a specific type, sorted ascending by amount."""
    stmt = (
        select(Rate)
        .where(Rate.active.is_(True), Rate.rate_type == rate_type)
        .order_by(Rate.amount_minor)
    )
    return list(db.scalars(stmt))
