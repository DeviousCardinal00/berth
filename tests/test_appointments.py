"""Tests for appointment domain."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta

import pytest

from berth.errors import BusinessRuleError, ConflictError, ValidationError
from berth.schemas.appointment import AppointmentCreate, AppointmentUpdate
from berth.services import appointment as svc
from tests.conftest import make_carrier, make_dock


def _window():
    start = datetime(2026, 3, 2, 8, 0, tzinfo=UTC)
    return start, start + timedelta(hours=2)


def _create_appt(db, **kw):
    start, end = _window()
    carrier_id = kw.pop("carrier_id", None)
    if carrier_id is None:
        carrier_id = make_carrier(db, scac=kw.pop("scac", "APPT")).id
    dock_id = kw.pop("dock_id", None)
    data = AppointmentCreate(
        carrier_id=carrier_id,
        dock_id=dock_id,
        scheduled_start=start,
        scheduled_end=end,
        **kw,
    )
    appt = svc.create_appointment(db, data)
    db.commit()
    return appt


def test_create_appointment(db_session):
    appt = _create_appt(db_session)
    assert appt.status == "requested"
    assert appt.operation == "receiving"


def test_create_appointment_invalid_operation(db_session):
    with pytest.raises(Exception):
        _create_appt(db_session, operation="flying")


def test_create_appointment_end_before_start(db_session):
    carrier_id = make_carrier(db_session).id
    start, end = _window()
    with pytest.raises(ValidationError):
        svc.create_appointment(
            db_session,
            AppointmentCreate(
                carrier_id=carrier_id, scheduled_start=end, scheduled_end=start
            ),
        )


def test_create_appointment_unknown_carrier(db_session):
    start, end = _window()
    with pytest.raises(Exception):
        svc.create_appointment(
            db_session,
            AppointmentCreate(carrier_id=999, scheduled_start=start, scheduled_end=end),
        )


def test_overlap_conflict(db_session):
    dock = make_dock(db_session)
    _create_appt(db_session, dock_id=dock.id)
    with pytest.raises(ConflictError):
        _create_appt(db_session, scac="OVLP", dock_id=dock.id)


def test_non_overlapping_ok(db_session):
    dock = make_dock(db_session)
    _create_appt(db_session, dock_id=dock.id)
    start, end = _window()
    carrier_id = make_carrier(db_session, scac="OVL2").id
    appt = svc.create_appointment(
        db_session,
        AppointmentCreate(
            carrier_id=carrier_id,
            dock_id=dock.id,
            scheduled_start=end,
            scheduled_end=end + timedelta(hours=1),
        ),
    )
    db_session.commit()
    assert appt.id is not None


def test_schedule_transition(db_session):
    appt = _create_appt(db_session)
    svc.schedule_appointment(db_session, appt.id)
    db_session.commit()
    assert svc.get_appointment(db_session, appt.id).status == "scheduled"


def test_invalid_transition(db_session):
    appt = _create_appt(db_session)
    with pytest.raises(BusinessRuleError):
        svc.complete_appointment(db_session, appt.id)


def test_cancel_appointment(db_session):
    appt = _create_appt(db_session)
    svc.cancel_appointment(db_session, appt.id)
    db_session.commit()
    assert svc.get_appointment(db_session, appt.id).status == "cancelled"
    with pytest.raises(BusinessRuleError):
        svc.schedule_appointment(db_session, appt.id)


def test_assign_dock_explicit(db_session):
    dock = make_dock(db_session)
    appt = _create_appt(db_session)
    svc.assign_dock(db_session, appt.id, dock.id)
    db_session.commit()
    updated = svc.get_appointment(db_session, appt.id)
    assert updated.dock_id == dock.id
    assert updated.status == "assigned"


def test_assign_dock_automatic(db_session):
    dock = make_dock(db_session)
    appt = _create_appt(db_session)
    svc.assign_dock(db_session, appt.id)
    db_session.commit()
    updated = svc.get_appointment(db_session, appt.id)
    assert updated.dock_id == dock.id


def test_list_filter_by_status(db_session):
    appt = _create_appt(db_session)
    svc.schedule_appointment(db_session, appt.id)
    db_session.commit()
    scheduled = svc.list_appointments(db_session, status="scheduled")
    assert [a.id for a in scheduled] == [appt.id]


def test_list_filter_by_date(db_session):
    _create_appt(db_session)
    db_session.commit()
    start, _ = _window()
    before = svc.list_appointments(db_session, date_to=start)
    after = svc.list_appointments(db_session, date_from=start)
    assert len(before) == 0
    assert len(after) == 1


def test_update_appointment(db_session):
    appt = _create_appt(db_session)
    svc.update_appointment(db_session, appt.id, AppointmentUpdate(trailer_number="T123"))
    db_session.commit()
    assert svc.get_appointment(db_session, appt.id).trailer_number == "T123"


def test_update_terminal_rejected(db_session):
    appt = _create_appt(db_session)
    svc.cancel_appointment(db_session, appt.id)
    db_session.commit()
    with pytest.raises(BusinessRuleError):
        svc.update_appointment(db_session, appt.id, AppointmentUpdate(trailer_number="X"))
