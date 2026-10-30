"""Tests for invoices and credit notes."""

from __future__ import annotations

import pytest

from berth.errors import BusinessRuleError, ValidationError
from berth.services import invoice as svc
from tests.conftest import make_carrier


def test_create_invoice(db_session):
    carrier = make_carrier(db_session, scac="INVC")
    invoice = svc.create_invoice(db_session, carrier_id=carrier.id)
    db_session.commit()
    assert invoice.invoice_number.startswith("INV-")
    assert invoice.status == "draft"


def test_add_line_recalculates(db_session):
    carrier = make_carrier(db_session, scac="INV2")
    invoice = svc.create_invoice(db_session, carrier_id=carrier.id)
    db_session.commit()
    svc.add_line(db_session, invoice.id, description="Detention", quantity=3, unit_price_minor=100)
    db_session.commit()
    updated = svc.get_invoice(db_session, invoice.id)
    assert updated.subtotal_minor == 300
    assert updated.total_minor == 300


def test_add_line_negative_rejected(db_session):
    carrier = make_carrier(db_session, scac="INV3")
    invoice = svc.create_invoice(db_session, carrier_id=carrier.id)
    db_session.commit()
    with pytest.raises(ValidationError):
        svc.add_line(db_session, invoice.id, description="x", quantity=-1, unit_price_minor=1)


def test_issue_invoice(db_session):
    carrier = make_carrier(db_session, scac="INV4")
    invoice = svc.create_invoice(db_session, carrier_id=carrier.id)
    db_session.commit()
    svc.add_line(db_session, invoice.id, description="x", quantity=1, unit_price_minor=500)
    db_session.commit()
    svc.issue_invoice(db_session, invoice.id)
    db_session.commit()
    assert svc.get_invoice(db_session, invoice.id).status == "issued"


def test_issue_non_draft_rejected(db_session):
    carrier = make_carrier(db_session, scac="INV5")
    invoice = svc.create_invoice(db_session, carrier_id=carrier.id)
    db_session.commit()
    svc.issue_invoice(db_session, invoice.id)
    db_session.commit()
    with pytest.raises(BusinessRuleError):
        svc.issue_invoice(db_session, invoice.id)


def test_pay_invoice(db_session):
    carrier = make_carrier(db_session, scac="INV6")
    invoice = svc.create_invoice(db_session, carrier_id=carrier.id)
    db_session.commit()
    svc.issue_invoice(db_session, invoice.id)
    db_session.commit()
    svc.record_payment(db_session, invoice.id)
    db_session.commit()
    assert svc.get_invoice(db_session, invoice.id).status == "paid"


def test_void_paid_invoice_rejected(db_session):
    carrier = make_carrier(db_session, scac="INV7")
    invoice = svc.create_invoice(db_session, carrier_id=carrier.id)
    db_session.commit()
    svc.issue_invoice(db_session, invoice.id)
    svc.record_payment(db_session, invoice.id)
    db_session.commit()
    with pytest.raises(BusinessRuleError):
        svc.void_invoice(db_session, invoice.id)


def test_mark_overdue(db_session):
    carrier = make_carrier(db_session, scac="INV8")
    invoice = svc.create_invoice(db_session, carrier_id=carrier.id)
    db_session.commit()
    svc.issue_invoice(db_session, invoice.id)
    db_session.commit()
    svc.mark_overdue(db_session, invoice.id)
    db_session.commit()
    assert svc.get_invoice(db_session, invoice.id).status == "overdue"


def test_create_credit_note(db_session):
    carrier = make_carrier(db_session, scac="INV9")
    note = svc.create_credit_note(
        db_session, invoice_id=None, carrier_id=carrier.id, amount_minor=250
    )
    db_session.commit()
    assert note.credit_number.startswith("CN-")
    assert note.amount_minor == 250


def test_credit_note_amount_positive(db_session):
    carrier = make_carrier(db_session, scac="INVA")
    with pytest.raises(ValidationError):
        svc.create_credit_note(db_session, invoice_id=None, carrier_id=carrier.id, amount_minor=0)


def test_apply_surcharge(db_session):
    carrier = make_carrier(db_session, scac="INVB")
    from berth.services import rate as rate_svc

    sc = rate_svc.create_surcharge(db_session, code="SC1", kind="flat", value_minor=50)
    db_session.commit()
    invoice = svc.create_invoice(db_session, carrier_id=carrier.id)
    db_session.commit()
    svc.add_line(db_session, invoice.id, description="base", quantity=1, unit_price_minor=1000)
    db_session.commit()
    svc.apply_surcharge(db_session, invoice.id, sc.id)
    db_session.commit()
    updated = svc.get_invoice(db_session, invoice.id)
    assert updated.total_minor == 1050
