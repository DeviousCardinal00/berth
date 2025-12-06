"""Tests for detention and demurrage billing."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta

import pytest

from berth.errors import ValidationError
from berth.schemas.appointment import AppointmentCreate
from berth.services import appointment as appt_svc
from berth.services import detention as svc
from berth.services import gate as gate_svc
from tests.conftest import make_carrier, make_dock


def _checked_in_appt(db):
    dock = make_dock(db)
    carrier = make_carrier(db)
    start = datetime(2026, 3, 2, 8, 0, tzinfo=UTC)
    appt = appt_svc.create_appointment(
        db,
        AppointmentCreate(
            carrier_id=carrier.id,
            dock_id=dock.id,
            scheduled_start=start,
            scheduled_end=start + timedelta(hours=1),
        ),
    )
    appt_svc.assign_dock(db, appt.id)
    gate_svc.check_in(db, appt.id, at=start)
    db.commit()
    return appt


def test_detention_within_free_time_is_zero(db_session):
    appt = _checked_in_appt(db_session)
    record = svc.compute_detention(
        db_session,
        appt.id,
        free_minutes=120,
        rate_per_minute_minor=5,
        end_at=appt.checked_in_at + timedelta(minutes=60),
    )
    db_session.commit()
    assert record.billable_minutes == 0
    assert record.amount_minor == 0


def test_detention_bills_minutes_over_free(db_session):
    appt = _checked_in_appt(db_session)
    record = svc.compute_detention(
        db_session,
        appt.id,
        free_minutes=30,
        rate_per_minute_minor=10,
        end_at=appt.checked_in_at + timedelta(minutes=90),
    )
    db_session.commit()
    assert record.billable_minutes == 60
    assert record.amount_minor == 600


def test_detention_negative_free_rejected(db_session):
    appt = _checked_in_appt(db_session)
    with pytest.raises(ValidationError):
        svc.compute_detention(db_session, appt.id, free_minutes=-5, rate_per_minute_minor=1)


def test_detention_end_before_start_rejected(db_session):
    appt = _checked_in_appt(db_session)
    with pytest.raises(ValidationError):
        svc.compute_detention(
            db_session,
            appt.id,
            free_minutes=0,
            rate_per_minute_minor=1,
            end_at=appt.checked_in_at - timedelta(minutes=5),
        )


def test_demurrage_days_over_free(db_session):
    carrier = make_carrier(db_session, scac="DEMC")
    start = datetime(2026, 3, 1, tzinfo=UTC)
    record = svc.compute_demurrage(
        db_session,
        carrier.id,
        free_days=2,
        rate_per_day_minor=5000,
        start_at=start,
        end_at=start + timedelta(days=5),
    )
    db_session.commit()
    assert record.billable_minutes == 3
    assert record.amount_minor == 15000


def test_outstanding_total(db_session):
    appt = _checked_in_appt(db_session)
    svc.compute_detention(
        db_session,
        appt.id,
        free_minutes=0,
        rate_per_minute_minor=10,
        end_at=appt.checked_in_at + timedelta(minutes=30),
    )
    db_session.commit()
    assert svc.outstanding_total_minor(db_session, carrier_id=appt.carrier_id) == 300


def test_mark_invoiced(db_session):
    appt = _checked_in_appt(db_session)
    record = svc.compute_detention(
        db_session,
        appt.id,
        free_minutes=0,
        rate_per_minute_minor=10,
        end_at=appt.checked_in_at + timedelta(minutes=10),
    )
    db_session.commit()
    svc.mark_invoiced(db_session, record.id, 77)
    db_session.commit()
    updated = svc.get_record(db_session, record.id)
    assert updated.invoiced is True
    assert updated.invoice_id == 77
    assert svc.outstanding_total_minor(db_session, carrier_id=appt.carrier_id) == 0
