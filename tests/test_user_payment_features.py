"""Tests for user management and partial invoice payments."""

from __future__ import annotations

import pytest

from berth.errors import BusinessRuleError
from berth.services import invoice as invoice_svc
from berth.services import user as user_svc
from tests.conftest import make_carrier


def test_change_role(db_session):
    role_a = user_svc.create_role(db_session, name="roledispatch")
    role_b = user_svc.create_role(db_session, name="rolefinance")
    db_session.commit()
    user = user_svc.create_user(db_session, username="changer", role_id=role_a.id)
    db_session.commit()
    user_svc.change_role(db_session, user.id, role_b.id)
    db_session.commit()
    assert user_svc.get_user(db_session, user.id).role_id == role_b.id


def test_deactivate_user(db_session):
    user = user_svc.create_user(db_session, username="sleepy")
    db_session.commit()
    user_svc.set_user_active(db_session, user.id, False)
    db_session.commit()
    assert user_svc.list_active_users(db_session) == []


def test_list_active_users(db_session):
    a = user_svc.create_user(db_session, username="active1")
    b = user_svc.create_user(db_session, username="active2")
    db_session.commit()
    user_svc.set_user_active(db_session, b.id, False)
    db_session.commit()
    assert [u.id for u in user_svc.list_active_users(db_session)] == [a.id]


def test_count_users(db_session):
    user_svc.create_user(db_session, username="u1")
    user_svc.create_user(db_session, username="u2")
    db_session.commit()
    assert user_svc.count_users(db_session) == 2


def test_user_permissions(db_session):
    role = user_svc.create_role(db_session, name="roleadmin", permissions=["a:write"])
    db_session.commit()
    user = user_svc.create_user(db_session, username="permuser", role_id=role.id)
    db_session.commit()
    assert user_svc.user_permissions(db_session, user.id) == ["a:write"]


def test_user_permissions_no_role(db_session):
    user = user_svc.create_user(db_session, username="norole")
    db_session.commit()
    assert user_svc.user_permissions(db_session, user.id) == []


def test_partial_payment(db_session):
    carrier = make_carrier(db_session, scac="PARP")
    invoice = invoice_svc.create_invoice(db_session, carrier_id=carrier.id)
    db_session.commit()
    invoice_svc.add_line(db_session, invoice.id, description="x", quantity=1, unit_price_minor=1000)
    db_session.commit()
    invoice_svc.issue_invoice(db_session, invoice.id)
    db_session.commit()
    invoice_svc.record_partial_payment(db_session, invoice.id, 400)
    db_session.commit()
    updated = invoice_svc.get_invoice(db_session, invoice.id)
    assert updated.status == "issued"
    assert updated.amount_paid_minor == 400
    assert invoice_svc.outstanding_balance(updated) == 600


def test_partial_payment_completes(db_session):
    carrier = make_carrier(db_session, scac="PARC")
    invoice = invoice_svc.create_invoice(db_session, carrier_id=carrier.id)
    db_session.commit()
    invoice_svc.add_line(db_session, invoice.id, description="x", quantity=1, unit_price_minor=1000)
    db_session.commit()
    invoice_svc.issue_invoice(db_session, invoice.id)
    db_session.commit()
    invoice_svc.record_partial_payment(db_session, invoice.id, 1000)
    db_session.commit()
    updated = invoice_svc.get_invoice(db_session, invoice.id)
    assert updated.status == "paid"
    assert invoice_svc.outstanding_balance(updated) == 0


def test_partial_payment_overpay_rejected(db_session):
    carrier = make_carrier(db_session, scac="PARO")
    invoice = invoice_svc.create_invoice(db_session, carrier_id=carrier.id)
    db_session.commit()
    invoice_svc.add_line(db_session, invoice.id, description="x", quantity=1, unit_price_minor=500)
    db_session.commit()
    invoice_svc.issue_invoice(db_session, invoice.id)
    db_session.commit()
    with pytest.raises(BusinessRuleError):
        invoice_svc.record_partial_payment(db_session, invoice.id, 600)


def test_partial_payment_zero_rejected(db_session):
    carrier = make_carrier(db_session, scac="PARZ")
    invoice = invoice_svc.create_invoice(db_session, carrier_id=carrier.id)
    db_session.commit()
    invoice_svc.add_line(db_session, invoice.id, description="x", quantity=1, unit_price_minor=500)
    db_session.commit()
    invoice_svc.issue_invoice(db_session, invoice.id)
    db_session.commit()
    from berth.errors import ValidationError

    with pytest.raises(ValidationError):
        invoice_svc.record_partial_payment(db_session, invoice.id, 0)
