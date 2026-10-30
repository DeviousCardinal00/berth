"""Tests for extended appointment, dock, yard, and detention features."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta

import pytest

from berth.errors import BusinessRuleError
from berth.schemas.appointment import AppointmentCreate
from berth.schemas.dock import DockCreate
from berth.schemas.yard import YardCreate
from berth.services import appointment as appt_svc
from berth.services import detention as detention_svc
from berth.services import dock as dock_svc
from berth.services import gate as gate_svc
from berth.services import yard as yard_svc
from tests.conftest import make_carrier, make_dock


def _base_window():
    return datetime(2026, 3, 2, 8, 0, tzinfo=UTC)


def test_appointment_duration(db_session):
    carrier = make_carrier(db_session)
    start = _base_window()
    appt = appt_svc.create_appointment(
        db_session,
        AppointmentCreate(
            carrier_id=carrier.id,
            scheduled_start=start,
            scheduled_end=start + timedelta(minutes=90),
        ),
    )
    db_session.commit()
    assert appt_svc.appointment_duration_minutes(appt) == 90


def test_reschedule_appointment(db_session):
    dock = make_dock(db_session)
    carrier = make_carrier(db_session, scac="RESC")
    start = _base_window()
    appt = appt_svc.create_appointment(
        db_session,
        AppointmentCreate(
            carrier_id=carrier.id,
            dock_id=dock.id,
            scheduled_start=start,
            scheduled_end=start + timedelta(hours=1),
        ),
    )
    db_session.commit()
    new_start = start + timedelta(hours=4)
    appt_svc.reschedule(db_session, appt.id, new_start, new_start + timedelta(hours=1))
    db_session.commit()
    updated = appt_svc.get_appointment(db_session, appt.id)
    assert updated.scheduled_start == new_start


def test_reschedule_terminal_rejected(db_session):
    dock = make_dock(db_session)
    carrier = make_carrier(db_session, scac="TERM")
    start = _base_window()
    appt = appt_svc.create_appointment(
        db_session,
        AppointmentCreate(
            carrier_id=carrier.id,
            dock_id=dock.id,
            scheduled_start=start,
            scheduled_end=start + timedelta(hours=1),
        ),
    )
    db_session.commit()
    appt_svc.cancel_appointment(db_session, appt.id)
    db_session.commit()
    with pytest.raises(BusinessRuleError):
        appt_svc.reschedule(db_session, appt.id, start, start + timedelta(hours=1))


def test_count_by_status(db_session):
    make_carrier(db_session)
    start = _base_window()
    appt_svc.create_appointment(
        db_session,
        AppointmentCreate(
            carrier_id=make_carrier(db_session, scac="CNT2").id,
            scheduled_start=start,
            scheduled_end=start + timedelta(hours=1),
        ),
    )
    db_session.commit()
    counts = appt_svc.count_by_status(db_session)
    assert counts.get("requested", 0) >= 1


def test_assign_dock_wrong_operation_rejected(db_session):
    dock = dock_svc.create_dock(db_session, DockCreate(code="RECV", dock_type="receiving"))
    db_session.commit()
    carrier = make_carrier(db_session, scac="WRNG")
    start = _base_window()
    appt = appt_svc.create_appointment(
        db_session,
        AppointmentCreate(
            carrier_id=carrier.id,
            operation="shipping",
            scheduled_start=start,
            scheduled_end=start + timedelta(hours=1),
        ),
    )
    db_session.commit()
    appt_svc.schedule_appointment(db_session, appt.id)
    db_session.commit()
    with pytest.raises(BusinessRuleError):
        appt_svc.assign_dock(db_session, appt.id, dock.id)


def test_dock_is_free(db_session):
    dock = make_dock(db_session)
    start = _base_window()
    assert dock_svc.is_dock_free(db_session, dock.id, start, start + timedelta(hours=1)) is True


def test_dock_busy_after_appointment(db_session):
    dock = make_dock(db_session)
    carrier = make_carrier(db_session, scac="BUSY")
    start = _base_window()
    appt_svc.create_appointment(
        db_session,
        AppointmentCreate(
            carrier_id=carrier.id,
            dock_id=dock.id,
            scheduled_start=start,
            scheduled_end=start + timedelta(hours=1),
        ),
    )
    db_session.commit()
    assert dock_svc.is_dock_free(db_session, dock.id, start, start + timedelta(hours=1)) is False


def test_docks_for_operation(db_session):
    dock_svc.create_dock(db_session, DockCreate(code="R1", dock_type="receiving"))
    dock_svc.create_dock(db_session, DockCreate(code="S1", dock_type="shipping"))
    dock_svc.create_dock(db_session, DockCreate(code="D1", dock_type="dual"))
    db_session.commit()
    receiving = dock_svc.docks_for_operation(db_session, "receiving")
    assert {d.code for d in receiving} == {"R1", "D1"}


def test_yard_occupancy(db_session):
    yard = yard_svc.create_yard(db_session, YardCreate(code="YOCC"))
    db_session.commit()
    bay1 = yard_svc.add_bay(db_session, yard.id, "A1")
    yard_svc.add_bay(db_session, yard.id, "A2")
    db_session.commit()
    assert yard_svc.occupancy_percent(db_session, yard.id) == 0.0
    yard_svc.assign_trailer_to_bay(db_session, bay1.id, "T1")
    db_session.commit()
    assert yard_svc.occupancy_percent(db_session, yard.id) == 50.0


def test_yard_find_trailer(db_session):
    yard = yard_svc.create_yard(db_session, YardCreate(code="YTRL"))
    db_session.commit()
    bay = yard_svc.add_bay(db_session, yard.id, "B1")
    db_session.commit()
    yard_svc.assign_trailer_to_bay(db_session, bay.id, "TRAILER-9")
    db_session.commit()
    found = yard_svc.find_trailer(db_session, yard.id, "TRAILER-9")
    assert found is not None
    assert found.id == bay.id
    assert yard_svc.find_trailer(db_session, yard.id, "NOPE") is None


def test_detention_rounded(db_session):
    dock = make_dock(db_session)
    carrier = make_carrier(db_session, scac="DETR")
    start = _base_window()
    appt = appt_svc.create_appointment(
        db_session,
        AppointmentCreate(
            carrier_id=carrier.id,
            dock_id=dock.id,
            scheduled_start=start,
            scheduled_end=start + timedelta(hours=1),
        ),
    )
    appt_svc.assign_dock(db_session, appt.id)
    gate_svc.check_in(db_session, appt.id, at=start)
    db_session.commit()
    record = detention_svc.compute_detention_rounded(
        db_session,
        appt.id,
        free_minutes=0,
        rate_per_increment_minor=100,
        increment_minutes=15,
        end_at=start + timedelta(minutes=20),
    )
    db_session.commit()
    assert record.billable_minutes == 30
    assert record.amount_minor == 3000


def test_detention_round_to_minutes():
    assert detention_svc.round_to_minutes(1, 15) == 15
    assert detention_svc.round_to_minutes(15, 15) == 15
    assert detention_svc.round_to_minutes(16, 15) == 30


def test_unbilled_total(db_session):
    dock = make_dock(db_session)
    carrier = make_carrier(db_session, scac="UNBL")
    start = _base_window()
    appt = appt_svc.create_appointment(
        db_session,
        AppointmentCreate(
            carrier_id=carrier.id,
            dock_id=dock.id,
            scheduled_start=start,
            scheduled_end=start + timedelta(hours=1),
        ),
    )
    appt_svc.assign_dock(db_session, appt.id)
    gate_svc.check_in(db_session, appt.id, at=start)
    db_session.commit()
    detention_svc.compute_detention(
        db_session,
        appt.id,
        free_minutes=0,
        rate_per_minute_minor=10,
        end_at=start + timedelta(minutes=30),
    )
    db_session.commit()
    assert detention_svc.unbilled_total_for_carrier(db_session, carrier.id) == 300
