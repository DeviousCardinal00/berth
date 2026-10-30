"""Tests for inactive-carrier booking and dock statistics."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta

import pytest

from berth.errors import BusinessRuleError
from berth.schemas.appointment import AppointmentCreate
from berth.schemas.dock import DockCreate
from berth.services import appointment as appt_svc
from berth.services import carrier as carrier_svc
from berth.services import dock as dock_svc
from tests.conftest import make_carrier, make_dock


def test_booking_rejects_inactive_carrier(db_session):
    carrier = make_carrier(db_session, scac="INAC")
    carrier_svc.set_carrier_active(db_session, carrier.id, False)
    db_session.commit()
    start = datetime(2026, 3, 2, 8, 0, tzinfo=UTC)
    with pytest.raises(BusinessRuleError):
        appt_svc.create_appointment(
            db_session,
            AppointmentCreate(
                carrier_id=carrier.id,
                scheduled_start=start,
                scheduled_end=start + timedelta(hours=1),
            ),
        )


def test_booking_active_carrier_ok(db_session):
    carrier = make_carrier(db_session, scac="ACTC")
    start = datetime(2026, 3, 2, 8, 0, tzinfo=UTC)
    appt = appt_svc.create_appointment(
        db_session,
        AppointmentCreate(
            carrier_id=carrier.id, scheduled_start=start, scheduled_end=start + timedelta(hours=1)
        ),
    )
    db_session.commit()
    assert appt.id is not None


def test_dock_type_counts(db_session):
    dock_svc.create_dock(db_session, DockCreate(code="R1", dock_type="receiving"))
    dock_svc.create_dock(db_session, DockCreate(code="R2", dock_type="receiving"))
    dock_svc.create_dock(db_session, DockCreate(code="S1", dock_type="shipping"))
    db_session.commit()
    counts = dock_svc.dock_type_counts(db_session)
    assert counts["receiving"] == 2
    assert counts["shipping"] == 1


def test_assignment_rule_count(db_session):
    dock = make_dock(db_session)
    db_session.commit()
    from berth.schemas.dock import DockAssignmentRuleCreate

    dock_svc.add_assignment_rule(
        db_session, DockAssignmentRuleCreate(dock_id=dock.id, operation="receiving", priority=1)
    )
    dock_svc.add_assignment_rule(
        db_session, DockAssignmentRuleCreate(dock_id=dock.id, operation="shipping", priority=2)
    )
    db_session.commit()
    assert dock_svc.assignment_rule_count(db_session, dock_id=dock.id) == 2
    assert dock_svc.assignment_rule_count(db_session) == 2
