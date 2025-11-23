"""Tests for gate check-in/out."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta

import pytest

from berth.errors import BusinessRuleError
from berth.schemas.appointment import AppointmentCreate
from berth.services import appointment as appt_svc
from berth.services import gate as svc
from tests.conftest import make_carrier, make_dock


def _make_appt(db):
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
    db.commit()
    return appt


def test_check_in_assigns_and_stamps(db_session):
    appt = _make_appt(db_session)
    svc.check_in(db_session, appt.id)
    db_session.commit()
    updated = appt_svc.get_appointment(db_session, appt.id)
    assert updated.status == "checked_in"
    assert updated.checked_in_at is not None


def test_double_check_in_rejected(db_session):
    appt = _make_appt(db_session)
    svc.check_in(db_session, appt.id)
    db_session.commit()
    with pytest.raises(BusinessRuleError):
        svc.check_in(db_session, appt.id)


def test_check_in_cancelled_rejected(db_session):
    appt = _make_appt(db_session)
    appt_svc.cancel_appointment(db_session, appt.id)
    db_session.commit()
    with pytest.raises(BusinessRuleError):
        svc.check_in(db_session, appt.id)


def test_arrive_at_dock(db_session):
    appt = _make_appt(db_session)
    svc.check_in(db_session, appt.id)
    db_session.commit()
    svc.arrive_at_dock(db_session, appt.id)
    db_session.commit()
    assert appt_svc.get_appointment(db_session, appt.id).status == "at_dock"


def test_arrive_without_check_in_rejected(db_session):
    appt = _make_appt(db_session)
    with pytest.raises(BusinessRuleError):
        svc.arrive_at_dock(db_session, appt.id)


def test_check_out_completes(db_session):
    appt = _make_appt(db_session)
    svc.check_in(db_session, appt.id)
    db_session.commit()
    svc.check_out(db_session, appt.id)
    db_session.commit()
    updated = appt_svc.get_appointment(db_session, appt.id)
    assert updated.status == "completed"
    assert updated.checked_out_at is not None


def test_dwell_minutes(db_session):
    appt = _make_appt(db_session)
    checked_at = datetime(2026, 3, 2, 8, 0, tzinfo=UTC)
    svc.check_in(db_session, appt.id, at=checked_at)
    db_session.commit()
    updated = appt_svc.get_appointment(db_session, appt.id)
    now = checked_at + timedelta(minutes=75)
    assert svc.dwell_minutes(updated, now=now) == 75
