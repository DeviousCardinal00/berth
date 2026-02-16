"""Tests for rates and surcharges."""

from __future__ import annotations

import pytest

from berth.errors import ConflictError, ValidationError
from berth.services import rate as svc


def test_create_rate(db_session):
    rate = svc.create_rate(db_session, code="FLAT", amount_minor=2500)
    db_session.commit()
    assert rate.amount_minor == 2500
    assert rate.currency == "USD"


def test_duplicate_rate(db_session):
    svc.create_rate(db_session, code="DUP")
    db_session.commit()
    with pytest.raises(ConflictError):
        svc.create_rate(db_session, code="DUP")


def test_negative_amount_rejected(db_session):
    with pytest.raises(ValidationError):
        svc.create_rate(db_session, code="NEG", amount_minor=-5)


def test_create_surcharge_flat(db_session):
    sc = svc.create_surcharge(db_session, code="FUEL", kind="flat", value_minor=150)
    db_session.commit()
    assert sc.kind == "flat"
    assert svc.apply_surcharge(sc, 1000) == 150


def test_create_surcharge_percentage(db_session):
    sc = svc.create_surcharge(db_session, code="PEAK", kind="percentage", value_minor=1250)
    db_session.commit()
    # 12.5% of 1000 = 125
    assert svc.apply_surcharge(sc, 1000) == 125


def test_invalid_surcharge_kind(db_session):
    with pytest.raises(ValidationError):
        svc.create_surcharge(db_session, code="BAD", kind="weird")


def test_calculate_per_hour(db_session):
    rate = svc.create_rate(db_session, code="HR", rate_type="per_hour", amount_minor=6000)
    db_session.commit()
    # 30 minutes at $60/hr = $30 = 3000
    assert svc.calculate_for_minutes(rate, 30) == 3000


def test_calculate_per_minute(db_session):
    rate = svc.create_rate(db_session, code="MIN", rate_type="per_minute", amount_minor=5)
    db_session.commit()
    assert svc.calculate_for_minutes(rate, 90) == 450


def test_calculate_flat(db_session):
    rate = svc.create_rate(db_session, code="FLT", rate_type="flat", amount_minor=9900)
    db_session.commit()
    assert svc.calculate_for_minutes(rate, 9999) == 9900
