"""Tests for invoice history and timeline reports."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta

from berth.schemas.appointment import AppointmentCreate
from berth.services import appointment as appt_svc
from berth.services import invoice as invoice_svc
from berth.services import report as report_svc
from tests.conftest import make_carrier, make_dock


def test_invoice_history(db_session):
    carrier = make_carrier(db_session, scac="HIST")
    invoice_svc.create_invoice(db_session, carrier_id=carrier.id)
    invoice_svc.create_invoice(db_session, carrier_id=carrier.id)
    db_session.commit()
    history = invoice_svc.invoice_history(db_session, carrier.id)
    assert len(history) == 2


def test_total_outstanding(db_session):
    carrier = make_carrier(db_session, scac="OUTS")
    invoice = invoice_svc.create_invoice(db_session, carrier_id=carrier.id)
    db_session.commit()
    invoice_svc.add_line(db_session, invoice.id, description="x", quantity=1, unit_price_minor=750)
    db_session.commit()
    invoice_svc.issue_invoice(db_session, invoice.id)
    db_session.commit()
    assert invoice_svc.total_outstanding(db_session, carrier.id) == 750


def test_total_outstanding_zero_when_paid(db_session):
    carrier = make_carrier(db_session, scac="OUTP")
    invoice = invoice_svc.create_invoice(db_session, carrier_id=carrier.id)
    db_session.commit()
    invoice_svc.add_line(db_session, invoice.id, description="x", quantity=1, unit_price_minor=750)
    db_session.commit()
    invoice_svc.issue_invoice(db_session, invoice.id)
    invoice_svc.record_payment(db_session, invoice.id)
    db_session.commit()
    assert invoice_svc.total_outstanding(db_session, carrier.id) == 0


def test_invoice_count_by_status(db_session):
    carrier = make_carrier(db_session, scac="CNTS")
    invoice_svc.create_invoice(db_session, carrier_id=carrier.id)
    db_session.commit()
    counts = invoice_svc.count_by_status(db_session)
    assert counts.get("draft", 0) == 1


def test_hourly_timeline(db_session):
    dock = make_dock(db_session)
    carrier = make_carrier(db_session, scac="TMLN")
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
    timeline = report_svc.hourly_timeline(db_session, start)
    assert timeline["08:00"] == 1
    assert timeline["09:00"] == 0


def test_top_carriers_by_appointments(db_session):
    dock = make_dock(db_session)
    c1 = make_carrier(db_session, name="Top Carrier A", scac="TOP1")
    c2 = make_carrier(db_session, name="Top Carrier B", scac="TOP2")
    start = datetime(2026, 3, 2, 8, 0, tzinfo=UTC)
    for i, carrier in enumerate((c1, c1, c2)):
        appt_svc.create_appointment(
            db_session,
            AppointmentCreate(
                carrier_id=carrier.id,
                dock_id=dock.id,
                scheduled_start=start + timedelta(hours=i),
                scheduled_end=start + timedelta(hours=i + 1),
            ),
        )
    db_session.commit()
    top = report_svc.top_carriers_by_appointments(db_session, limit=1)
    assert top[0][0] == c1.name
    assert top[0][1] == 2
