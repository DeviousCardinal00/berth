"""Tests for dock domain and assignment rules."""

from __future__ import annotations

import pytest

from berth.errors import ConflictError, NotFoundError, ValidationError
from berth.models import Dock
from berth.schemas.carrier import CarrierCreate
from berth.schemas.dock import DockAssignmentRuleCreate, DockCreate
from berth.services import carrier as carrier_svc
from berth.services import dock as svc


def test_create_dock(db_session):
    dock = svc.create_dock(db_session, DockCreate(code="D1", name="Dock One"))
    db_session.commit()
    assert dock.code == "D1"
    assert dock.active is True


def test_create_dock_invalid_type(db_session):
    with pytest.raises(ValidationError):
        svc.create_dock(db_session, DockCreate(code="D2", dock_type="bogus"))


def test_create_duplicate_dock_code(db_session):
    svc.create_dock(db_session, DockCreate(code="D3"))
    db_session.commit()
    with pytest.raises(ConflictError):
        svc.create_dock(db_session, DockCreate(code="d3"))


def test_get_dock_not_found(db_session):
    with pytest.raises(NotFoundError):
        svc.get_dock(db_session, 4321)


def test_update_dock(db_session):
    dock = svc.create_dock(db_session, DockCreate(code="D4"))
    db_session.commit()
    from berth.schemas.dock import DockUpdate

    svc.update_dock(db_session, dock.id, DockUpdate(name="Renamed"))
    db_session.commit()
    assert svc.get_dock(db_session, dock.id).name == "Renamed"


def test_assign_rule_and_match(db_session):
    dock = svc.create_dock(db_session, DockCreate(code="D5"))
    carrier = carrier_svc.create_carrier(db_session, CarrierCreate(name="C", scac="RULC"))
    db_session.commit()
    rule = svc.add_assignment_rule(
        db_session, DockAssignmentRuleCreate(dock_id=dock.id, carrier_id=carrier.id, priority=10)
    )
    db_session.commit()
    match = svc.find_matching_rule(db_session, carrier_id=carrier.id, dock_id=dock.id)
    assert match is not None
    assert match.id == rule.id


def test_rule_no_match_different_carrier(db_session):
    dock = svc.create_dock(db_session, DockCreate(code="D6"))
    carrier = carrier_svc.create_carrier(db_session, CarrierCreate(name="C", scac="RUL2"))
    db_session.commit()
    svc.add_assignment_rule(
        db_session, DockAssignmentRuleCreate(dock_id=dock.id, carrier_id=carrier.id, priority=1)
    )
    db_session.commit()
    assert svc.find_matching_rule(db_session, carrier_id=999, dock_id=dock.id) is None


def test_rule_priority_order(db_session):
    dock = svc.create_dock(db_session, DockCreate(code="D7"))
    db_session.commit()
    svc.add_assignment_rule(
        db_session, DockAssignmentRuleCreate(dock_id=dock.id, operation="receiving", priority=1)
    )
    high = svc.add_assignment_rule(
        db_session, DockAssignmentRuleCreate(dock_id=dock.id, operation=None, priority=100)
    )
    db_session.commit()
    match = svc.find_matching_rule(
        db_session, carrier_id=None, operation="receiving", dock_id=dock.id
    )
    assert match.id == high.id


def test_catchall_rule_matches_any(db_session):
    dock = svc.create_dock(db_session, DockCreate(code="D8"))
    db_session.commit()
    rule = svc.add_assignment_rule(db_session, DockAssignmentRuleCreate(dock_id=dock.id))
    db_session.commit()
    assert (
        svc.find_matching_rule(db_session, carrier_id=5, operation="shipping", dock_id=dock.id).id
        == rule.id
    )


def test_delete_rule(db_session):
    dock = svc.create_dock(db_session, DockCreate(code="D9"))
    db_session.commit()
    rule = svc.add_assignment_rule(
        db_session, DockAssignmentRuleCreate(dock_id=dock.id, operation="shipping")
    )
    db_session.commit()
    svc.delete_assignment_rule(db_session, rule.id)
    db_session.commit()
    assert svc.list_assignment_rules(db_session) == []


def test_delete_dock(db_session):
    dock = svc.create_dock(db_session, DockCreate(code="DA"))
    db_session.commit()
    svc.delete_dock(db_session, dock.id)
    db_session.commit()
    assert db_session.get(Dock, dock.id) is None
