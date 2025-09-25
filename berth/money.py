"""Money handling.

All monetary values are stored and manipulated as integer minor units (cents).
This avoids floating point drift in billing and finance code.
"""

from __future__ import annotations

from decimal import ROUND_HALF_UP, Decimal
from typing import Any

_MINOR_FACTORS = {"USD": 100, "EUR": 100, "GBP": 100, "CAD": 100}


def minor_factor(currency: str) -> int:
    """Return the number of minor units per major unit for a currency."""
    return _MINOR_FACTORS.get(currency.upper(), 100)


def to_minor(amount: Decimal | float | int | str, currency: str = "USD") -> int:
    """Convert a major-unit amount to integer minor units (cents)."""
    factor = minor_factor(currency)
    value = Decimal(str(amount))
    return int((value * factor).to_integral_value(rounding=ROUND_HALF_UP))


def from_minor(amount: int, currency: str = "USD") -> Decimal:
    """Convert integer minor units back to a major-unit Decimal."""
    factor = minor_factor(currency)
    return (Decimal(amount) / factor).quantize(Decimal("0.01"))


def format_minor(amount: int, currency: str = "USD") -> str:
    """Format minor units as a human-readable currency string."""
    return f"{currency.upper()} {from_minor(amount, currency):,.2f}"


def add_minor(left: int, right: int) -> int:
    """Add two minor-unit values."""
    return left + right


def sub_minor(left: int, right: int) -> int:
    """Subtract two minor-unit values."""
    return left - right


def mul_minor(amount: int, multiplier: Decimal) -> int:
    """Multiply a minor-unit value by a decimal multiplier, rounding to cents."""
    return int((Decimal(amount) * multiplier).to_integral_value(rounding=ROUND_HALF_UP))


def div_minor(amount: int, divisor: int) -> int:
    """Integer-divide a minor-unit value, truncating toward zero."""
    return amount // divisor


def rate_minor(amount: int, percentage: Decimal, currency: str = "USD") -> int:
    """Apply a percentage surcharge (e.g. 12.5 for 12.5%) to minor units."""
    factor = minor_factor(currency)
    base = Decimal(amount) / factor
    result = base * (percentage / Decimal(100))
    return int((result * factor).to_integral_value(rounding=ROUND_HALF_UP))


def validate_minor(value: Any) -> int:
    """Validate that a value is a non-negative integer minor-unit amount."""
    if isinstance(value, bool):
        raise ValueError("amount must be an integer, not a boolean")
    if not isinstance(value, int):
        raise ValueError("amount must be an integer minor-unit value")
    if value < 0:
        raise ValueError("amount must be non-negative")
    return value


_FX_RATES: dict[tuple[str, str], Decimal] = {
    ("USD", "EUR"): Decimal("0.92"),
    ("EUR", "USD"): Decimal("1.087"),
    ("USD", "GBP"): Decimal("0.79"),
    ("GBP", "USD"): Decimal("1.266"),
    ("USD", "CAD"): Decimal("1.35"),
    ("CAD", "USD"): Decimal("0.741"),
}


def convert_minor(amount: int, from_currency: str, to_currency: str) -> int:
    """Convert a minor-unit amount between currencies using fixed rates."""
    frm = from_currency.upper()
    to = to_currency.upper()
    if frm == to:
        return amount
    rate = _FX_RATES.get((frm, to))
    if rate is None:
        raise ValueError(f"No FX rate for {frm} -> {to}")
    return int((Decimal(amount) * rate).to_integral_value(rounding=ROUND_HALF_UP))


def set_fx_rate(from_currency: str, to_currency: str, rate: Decimal) -> None:
    """Register (or override) a fixed FX rate."""
    _FX_RATES[(from_currency.upper(), to_currency.upper())] = rate


def available_currencies() -> list[str]:
    """Return the sorted list of currencies with defined minor factors."""
    return sorted(_MINOR_FACTORS.keys())
