"""Tests for bulk operations and additional query features."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta

from berth.schemas.appointment import AppointmentCreate
from berth.schemas.dock import DockAssignmentRuleCreate
from berth.services import appointment as appt_svc
from berth.services import dock as dock_svc
from berth.services import rate as rate_svc
from tests.conftest import make_carrier, make_dock


def _make_appt(db, carrier, dock, offset_hours=0, trailer=""):
    start = datetime(2026, 3, 2, 8, 0, tzinfo=UTC) + timedelta(hours=offset_hours)
    appt = appt_svc.create_appointment(
        db,
        AppointmentCreate(
            carrier_id=carrier.id,
            dock_id=dock.id,
            trailer_number=trailer,
            scheduled_start=start,
            scheduled_end=start + timedelta(hours=1),
        ),
    )
    return appt


def test_bulk_cancel(db_session):
    dock = make_dock(db_session)
    carrier = make_carrier(db_session, scac="BULK")
    a1 = _make_appt(db_session, carrier, dock, 0)
    a2 = _make_appt(db_session, carrier, dock, 2)
    a3 = _make_appt(db_session, carrier, dock, 4)
    db_session.commit()
    cancelled = appt_svc.bulk_cancel(db_session, [a1.id, a2.id, a3.id])
    db_session.commit()
    assert cancelled == 3
    assert appt_svc.get_appointment(db_session, a1.id).status == "cancelled"


def test_bulk_cancel_skips_terminal(db_session):
    dock = make_dock(db_session)
    carrier = make_carrier(db_session, scac="BUL2")
    a1 = _make_appt(db_session, carrier, dock, 0)
    a2 = _make_appt(db_session, carrier, dock, 2)
    db_session.commit()
    appt_svc.cancel_appointment(db_session, a1.id)
    db_session.commit()
    cancelled = appt_svc.bulk_cancel(db_session, [a1.id, a2.id])
    db_session.commit()
    assert cancelled == 1


def test_find_by_trailer(db_session):
    dock = make_dock(db_session)
    carrier = make_carrier(db_session, scac="TRLR")
    _make_appt(db_session, carrier, dock, 0, trailer="TRAIL-ABC")
    _make_appt(db_session, carrier, dock, 2, trailer="TRAIL-XYZ")
    db_session.commit()
    found = appt_svc.find_by_trailer(db_session, "ABC")
    assert len(found) == 1
    assert found[0].trailer_number == "TRAIL-ABC"


def test_upcoming_appointments(db_session):
    dock = make_dock(db_session)
    carrier = make_carrier(db_session, scac="UPCM")
    _make_appt(db_session, carrier, dock, 0)
    _make_appt(db_session, carrier, dock, 1)
    db_session.commit()
    upcoming = appt_svc.upcoming_appointments(db_session)
    assert len(upcoming) == 2


def test_appointment_conflicts(db_session):
    dock = make_dock(db_session)
    carrier = make_carrier(db_session, scac="CNFL")
    a1 = _make_appt(db_session, carrier, dock, 0)
    db_session.commit()
    conflicts = appt_svc.appointment_conflicts(db_session, a1.id)
    assert conflicts == []


def test_toggle_assignment_rule(db_session):
    dock = make_dock(db_session)
    db_session.commit()
    rule = dock_svc.add_assignment_rule(
        db_session, DockAssignmentRuleCreate(dock_id=dock.id, operation="receiving")
    )
    db_session.commit()
    dock_svc.toggle_assignment_rule(db_session, rule.id, False)
    db_session.commit()
    assert dock_svc.find_matching_rule(db_session, operation="receiving", dock_id=dock.id) is None


def test_rate_activate_deactivate(db_session):
    rate = rate_svc.create_rate(db_session, code="ACTV", rate_type="flat", amount_minor=100)
    db_session.commit()
    rate_svc.deactivate_rate(db_session, rate.id)
    db_session.commit()
    assert rate_svc.list_rates(db_session, active_only=True) == []
    rate_svc.activate_rate(db_session, rate.id)
    db_session.commit()
    assert len(rate_svc.list_rates(db_session, active_only=True)) == 1


def test_list_rates_by_type(db_session):
    rate_svc.create_rate(db_session, code="T1", rate_type="per_minute", amount_minor=50)
    rate_svc.create_rate(db_session, code="T2", rate_type="per_minute", amount_minor=10)
    rate_svc.create_rate(db_session, code="T3", rate_type="flat", amount_minor=999)
    db_session.commit()
    typed = rate_svc.list_rates_by_type(db_session, "per_minute")
    assert [r.amount_minor for r in typed] == [10, 50]
