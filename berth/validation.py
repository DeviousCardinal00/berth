"""Shared input validation helpers used across domains."""

from __future__ import annotations

import re

from berth.errors import ValidationError

SCAC_RE = re.compile(r"^[A-Za-z0-9]{2,4}$")
TRAILER_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9\- ]{0,59}$")
POSTAL_RE = re.compile(r"^[A-Za-z0-9\- ]{3,10}$")


def validate_scac(scac: str) -> str:
    """Validate and normalize a carrier SCAC code."""
    if not SCAC_RE.match(scac or ""):
        raise ValidationError("SCAC must be 2-4 alphanumeric characters")
    return scac.upper()


def validate_trailer_number(number: str) -> str:
    """Validate a trailer/license number."""
    if number and not TRAILER_RE.match(number):
        raise ValidationError("Trailer number must be alphanumeric")
    return number


def validate_postal(code: str) -> str:
    """Validate a postal code."""
    if code and not POSTAL_RE.match(code):
        raise ValidationError("Invalid postal code")
    return code


def validate_non_negative(value: int, field: str = "value") -> int:
    """Ensure an integer is non-negative."""
    if value < 0:
        raise ValidationError(f"{field} must be non-negative")
    return value


def validate_positive(value: int, field: str = "value") -> int:
    """Ensure an integer is strictly positive."""
    if value <= 0:
        raise ValidationError(f"{field} must be positive")
    return value


def validate_within(value: int, low: int, high: int, field: str = "value") -> int:
    """Ensure an integer falls within an inclusive range."""
    if not low <= value <= high:
        raise ValidationError(f"{field} must be between {low} and {high}")
    return value


def validate_one_of(value: str, allowed: set[str], field: str = "value") -> str:
    """Ensure a string is one of an allowed set."""
    if value not in allowed:
        raise ValidationError(f"{field} must be one of {sorted(allowed)}")
    return value


def normalize_currency(currency: str) -> str:
    """Normalize a currency code to uppercase, validating length."""
    code = (currency or "USD").upper()
    if not re.match(r"^[A-Z]{3}$", code):
        raise ValidationError("Currency must be a 3-letter ISO code")
    return code
