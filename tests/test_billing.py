"""Tests for billing domain."""

from __future__ import annotations

import pytest

from berth.errors import ConflictError, NotFoundError
from berth.schemas.billing import (
    AccessorialChargeCreate,
    BillingRuleCreate,
    BillingRuleUpdate,
)
from berth.services import billing as svc


def test_create_rule(db_session):
    rule = svc.create_rule(
        db_session, BillingRuleCreate(name="Detention", rule_type="detention", unit="per_hour")
    )
    db_session.commit()
    assert rule.id is not None
    assert rule.name == "Detention"
    assert rule.active is True
    assert rule.rate_minor == 0


def test_update_rate(db_session):
    rule = svc.create_rule(db_session, BillingRuleCreate(name="Storage", rule_type="storage"))
    db_session.commit()
    svc.update_rule(db_session, rule.id, BillingRuleUpdate(rate_minor=450))
    db_session.commit()
    assert svc.get_rule(db_session, rule.id).rate_minor == 450


def test_set_inactive(db_session):
    rule = svc.create_rule(db_session, BillingRuleCreate(name="Throughput"))
    db_session.commit()
    svc.set_rule_active(db_session, rule.id, False)
    db_session.commit()
    assert svc.get_rule(db_session, rule.id).active is False


def test_get_rule_not_found(db_session):
    with pytest.raises(NotFoundError):
        svc.get_rule(db_session, 9999)


def test_list_rules_active_only(db_session):
    svc.create_rule(db_session, BillingRuleCreate(name="Active Rule"))
    svc.create_rule(db_session, BillingRuleCreate(name="Inactive Rule", active=False))
    db_session.commit()
    active = svc.list_rules(db_session, active_only=True)
    names = {r.name for r in active}
    assert "Active Rule" in names
    assert "Inactive Rule" not in names


def test_create_charge_computes_amount(db_session):
    charge = svc.create_charge(
        db_session,
        AccessorialChargeCreate(
            code="LUM", description="Lumper", quantity=4, unit_price_minor=2500
        ),
    )
    db_session.commit()
    assert charge.amount_minor == 10000


def test_mark_invoiced(db_session):
    charge = svc.create_charge(
        db_session, AccessorialChargeCreate(code="WAIT", quantity=2, unit_price_minor=100)
    )
    db_session.commit()
    svc.mark_invoiced(db_session, charge.id)
    db_session.commit()
    assert svc.get_charge(db_session, charge.id).invoiced is True


def test_mark_invoiced_conflict(db_session):
    charge = svc.create_charge(db_session, AccessorialChargeCreate(code="FUEL"))
    db_session.commit()
    svc.mark_invoiced(db_session, charge.id)
    db_session.commit()
    with pytest.raises(ConflictError):
        svc.mark_invoiced(db_session, charge.id)


def test_list_charges_by_appointment(db_session):
    svc.create_charge(db_session, AccessorialChargeCreate(appointment_id=1, code="A"))
    svc.create_charge(db_session, AccessorialChargeCreate(appointment_id=1, code="B"))
    svc.create_charge(db_session, AccessorialChargeCreate(appointment_id=2, code="C"))
    db_session.commit()
    assert len(svc.list_charges(db_session, appointment_id=1)) == 2
    assert len(svc.list_charges(db_session, appointment_id=2)) == 1


def test_counts_by_type(db_session):
    svc.create_rule(db_session, BillingRuleCreate(name="D1", rule_type="detention"))
    svc.create_rule(db_session, BillingRuleCreate(name="D2", rule_type="detention"))
    svc.create_rule(db_session, BillingRuleCreate(name="S1", rule_type="storage"))
    db_session.commit()
    counts = svc.rule_counts_by_type(db_session)
    assert counts["detention"] == 2
    assert counts["storage"] == 1


def test_total_uninvoiced_charges(db_session):
    svc.create_charge(
        db_session, AccessorialChargeCreate(code="X", quantity=5, unit_price_minor=100)
    )
    svc.create_charge(
        db_session, AccessorialChargeCreate(code="Y", quantity=1, unit_price_minor=300)
    )
    db_session.commit()
    assert svc.total_uninvoiced_charges(db_session) == 800
