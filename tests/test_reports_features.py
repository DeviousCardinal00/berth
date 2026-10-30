"""Tests for report, rate tiers, notification webhook, and invoice features."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta

import pytest

from berth.errors import ValidationError
from berth.schemas.appointment import AppointmentCreate
from berth.services import appointment as appt_svc
from berth.services import invoice as invoice_svc
from berth.services import notification as notification_svc
from berth.services import rate as rate_svc
from berth.services import report as report_svc
from tests.conftest import make_carrier, make_dock


def test_tiered_rate(db_session):
    plenty = rate_svc.calculate_tiered(50, [(10, 5), (100, 2), (0, 1)])
    assert plenty == 130


def test_tiered_empty_rejected():
    with pytest.raises(ValidationError):
        rate_svc.calculate_tiered(10, [])


def test_cheapest_rate(db_session):
    rate_svc.create_rate(db_session, code="LOW", rate_type="per_minute", amount_minor=5)
    rate_svc.create_rate(db_session, code="HIGH", rate_type="per_minute", amount_minor=50)
    db_session.commit()
    cheapest = rate_svc.cheapest_rate(db_session, rate_type="per_minute")
    assert cheapest.code == "LOW"


def test_invoice_set_tax(db_session):
    carrier = make_carrier(db_session, scac="TAXC")
    invoice = invoice_svc.create_invoice(db_session, carrier_id=carrier.id)
    db_session.commit()
    invoice_svc.add_line(db_session, invoice.id, description="x", quantity=1, unit_price_minor=1000)
    db_session.commit()
    invoice_svc.set_tax(invoice, 10)
    db_session.commit()
    assert invoice.tax_minor == 100
    assert invoice.total_minor == 1100


def test_apply_credit_to_invoice(db_session):
    carrier = make_carrier(db_session, scac="CRED")
    invoice = invoice_svc.create_invoice(db_session, carrier_id=carrier.id)
    db_session.commit()
    invoice_svc.add_line(db_session, invoice.id, description="x", quantity=1, unit_price_minor=1000)
    db_session.commit()
    credit = invoice_svc.create_credit_note(
        db_session, invoice_id=None, carrier_id=carrier.id, amount_minor=400
    )
    db_session.commit()
    invoice_svc.apply_credit_to_invoice(db_session, credit.id, invoice.id)
    db_session.commit()
    assert invoice.total_minor == 600


def test_credit_note_balance(db_session):
    carrier = make_carrier(db_session, scac="BALC")
    invoice_svc.create_credit_note(
        db_session, invoice_id=None, carrier_id=carrier.id, amount_minor=250
    )
    db_session.commit()
    assert invoice_svc.credit_note_balance(db_session, carrier.id) == 250


def test_invoice_aging(db_session):
    carrier = make_carrier(db_session, scac="AGEC")
    invoice = invoice_svc.create_invoice(db_session, carrier_id=carrier.id)
    db_session.commit()
    invoice_svc.add_line(db_session, invoice.id, description="x", quantity=1, unit_price_minor=500)
    db_session.commit()
    invoice_svc.issue_invoice(db_session, invoice.id, due_at=datetime(2026, 1, 1, tzinfo=UTC))
    db_session.commit()
    aging = report_svc.invoice_aging(db_session)
    assert aging["over_90"] == 500


def test_volume_report(db_session):
    dock = make_dock(db_session)
    carrier = make_carrier(db_session, scac="VOLC")
    start = datetime(2026, 3, 2, 8, 0, tzinfo=UTC)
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
    volume = report_svc.carrier_volume_report(db_session)
    assert volume[carrier.name] == 1


def test_carrier_appointment_count(db_session):
    dock = make_dock(db_session)
    carrier = make_carrier(db_session, scac="CNTC")
    start = datetime(2026, 3, 2, 8, 0, tzinfo=UTC)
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
    assert report_svc.carrier_appointment_count(db_session, carrier.id) == 1


def test_export_carriers_csv(db_session):
    make_carrier(db_session, scac="CSVC")
    csv_text = report_svc.export_carriers_csv(db_session)
    assert csv_text.startswith("id,name,scac")


def test_export_detention_csv(db_session):
    csv_text = report_svc.export_detention_csv(db_session)
    assert csv_text.startswith("id,appointment_id,carrier_id")


def test_notification_webhook(db_session):
    note = notification_svc.enqueue_webhook(
        db_session,
        url="https://example.com/hook",
        payload='{"a":1}',
        entity_type="appointment",
        entity_id=42,
    )
    db_session.commit()
    assert note.channel == "webhook"
    pending = notification_svc.pending_for_entity(db_session, "appointment", 42)
    assert len(pending) == 1


def test_requeue_all_failed(db_session):
    note = notification_svc.enqueue(db_session, recipient="a@b.com", subject="s", body="b")
    db_session.commit()
    notification_svc.mark_failed(db_session, note.id)
    db_session.commit()
    assert notification_svc.requeue_all_failed(db_session) == 1


def test_notification_stats(db_session):
    note = notification_svc.enqueue(db_session, recipient="a@b.com", subject="s", body="b")
    db_session.commit()
    notification_svc.mark_sent(db_session, note.id)
    db_session.commit()
    stats = notification_svc.stats(db_session)
    assert stats.get("sent") == 1
