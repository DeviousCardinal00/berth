"""Tests for money, validation, and time utility helpers."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from decimal import Decimal

import pytest

from berth import money, timeutil
from berth.errors import ValidationError
from berth.validation import (
    normalize_currency,
    validate_non_negative,
    validate_one_of,
    validate_positive,
    validate_scac,
    validate_trailer_number,
    validate_within,
)


def test_to_minor_rounds_half_up():
    assert money.to_minor("1.005") == 101
    assert money.to_minor("1.001") == 100
    assert money.to_minor(Decimal("2.999")) == 300


def test_from_minor():
    assert money.from_minor(12345) == Decimal("123.45")


def test_format_minor():
    assert money.format_minor(12345) == "USD 123.45"


def test_mul_minor():
    assert money.mul_minor(1000, Decimal("1.5")) == 1500


def test_rate_minor():
    assert money.rate_minor(10000, Decimal("12.5")) == 1250


def test_convert_minor_identity():
    assert money.convert_minor(500, "USD", "USD") == 500


def test_convert_minor_usd_to_eur():
    assert money.convert_minor(10000, "USD", "EUR") == 9200


def test_convert_minor_unknown_rate():
    with pytest.raises(ValueError):
        money.convert_minor(100, "XXX", "YYY")


def test_available_currencies():
    assert "USD" in money.available_currencies()


def test_validate_scac():
    assert validate_scac("ab12") == "AB12"
    with pytest.raises(ValidationError):
        validate_scac("a")
    with pytest.raises(ValidationError):
        validate_scac("abcde")


def test_validate_trailer_number():
    assert validate_trailer_number("TR-123") == "TR-123"


def test_validate_positive():
    assert validate_positive(5) == 5
    with pytest.raises(ValidationError):
        validate_positive(0)


def test_validate_non_negative():
    assert validate_non_negative(0) == 0
    with pytest.raises(ValidationError):
        validate_non_negative(-1)


def test_validate_within():
    assert validate_within(5, 1, 10) == 5
    with pytest.raises(ValidationError):
        validate_within(11, 1, 10)


def test_validate_one_of():
    assert validate_one_of("a", {"a", "b"}) == "a"
    with pytest.raises(ValidationError):
        validate_one_of("c", {"a", "b"})


def test_normalize_currency():
    assert normalize_currency("usd") == "USD"
    with pytest.raises(ValidationError):
        normalize_currency("US")


def test_utcnow_is_aware():
    now = timeutil.utcnow()
    assert now.tzinfo is not None


def test_ensure_aware_naive():
    naive = datetime(2026, 1, 1, 12, 0)
    aware = timeutil.ensure_aware(naive)
    assert aware.tzinfo is not None
    assert aware.utcoffset().total_seconds() == 0


def test_to_local_chicago():
    dt = datetime(2026, 3, 2, 12, 0, tzinfo=UTC)
    local = timeutil.to_local(dt, "America/Chicago")
    assert local.hour == 6


def test_business_days_between():
    start = datetime(2026, 3, 2, tzinfo=UTC)  # Monday
    end = datetime(2026, 3, 9, tzinfo=UTC)  # next Monday
    assert timeutil.business_days_between(start, end) == 5


def test_add_business_day_skips_weekend():
    friday = datetime(2026, 3, 6, 12, 0, tzinfo=UTC)
    monday = timeutil.add_business_day(friday)
    assert monday.weekday() == 0


def test_within_window():
    start = datetime(2026, 1, 1, tzinfo=UTC)
    end = datetime(2026, 1, 2, tzinfo=UTC)
    assert timeutil.within_window(start + timedelta(hours=1), start, end) is True
    assert timeutil.within_window(end, start, end) is False
