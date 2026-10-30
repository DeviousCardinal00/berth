"""Tests for holiday recurring, gate trailer verification, and invoice line ops."""

from __future__ import annotations

from datetime import UTC, date, datetime, time, timedelta

import pytest

from berth.errors import BusinessRuleError
from berth.schemas.appointment import AppointmentCreate
from berth.services import appointment as appt_svc
from berth.services import gate as gate_svc
from berth.services import holiday as holiday_svc
from berth.services import invoice as invoice_svc
from berth.services import rate as rate_svc
from tests.conftest import make_carrier, make_dock


def test_recurring_holiday_matches_any_year(db_session):
    holiday_svc.add_holiday(
        db_session, name="New Year", holiday_date=date(2025, 1, 1), recurring=True
    )
    db_session.commit()
    assert holiday_svc.is_holiday_with_recurring(db_session, date(2030, 1, 1)) is True
    assert holiday_svc.is_holiday_with_recurring(db_session, date(2030, 7, 4)) is False


def test_holidays_in_year_includes_recurring(db_session):
    holiday_svc.add_holiday(
        db_session, name="Recurring", holiday_date=date(2020, 12, 25), recurring=True
    )
    holiday_svc.add_holiday(db_session, name="Specific", holiday_date=date(2026, 8, 1))
    db_session.commit()
    result = holiday_svc.holidays_in_year(db_session, 2026)
    assert len(result) == 2


def test_overnight_opening_hours(db_session):
    holiday_svc.set_opening_hours(
        db_session, day_of_week=0, open_time=time(18, 0), close_time=time(6, 0)
    )
    db_session.commit()
    late_night = datetime(2026, 3, 2, 22, 0, tzinfo=UTC)
    assert holiday_svc.is_open(db_session, late_night) is True


def test_gate_verify_trailer_match(db_session):
    dock = make_dock(db_session)
    carrier = make_carrier(db_session, scac="VTRA")
    start = datetime(2026, 3, 2, 8, 0, tzinfo=UTC)
    appt = appt_svc.create_appointment(
        db_session,
        AppointmentCreate(
            carrier_id=carrier.id,
            dock_id=dock.id,
            trailer_number="TR-42",
            scheduled_start=start,
            scheduled_end=start + timedelta(hours=1),
        ),
    )
    appt_svc.assign_dock(db_session, appt.id)
    db_session.commit()
    assert gate_svc.verify_trailer(db_session, appt.id, "tr-42") is True
    assert gate_svc.verify_trailer(db_session, appt.id, "tr-99") is False


def test_gate_check_in_wrong_trailer_rejected(db_session):
    dock = make_dock(db_session)
    carrier = make_carrier(db_session, scac="WTRA")
    start = datetime(2026, 3, 2, 8, 0, tzinfo=UTC)
    appt = appt_svc.create_appointment(
        db_session,
        AppointmentCreate(
            carrier_id=carrier.id,
            dock_id=dock.id,
            trailer_number="TR-42",
            scheduled_start=start,
            scheduled_end=start + timedelta(hours=1),
        ),
    )
    appt_svc.assign_dock(db_session, appt.id)
    db_session.commit()
    with pytest.raises(BusinessRuleError):
        gate_svc.check_in_with_trailer(db_session, appt.id, "WRONG")


def test_invoice_remove_line(db_session):
    carrier = make_carrier(db_session, scac="RMLN")
    invoice = invoice_svc.create_invoice(db_session, carrier_id=carrier.id)
    db_session.commit()
    line = invoice_svc.add_line(
        db_session, invoice.id, description="a", quantity=1, unit_price_minor=100
    )
    db_session.commit()
    invoice_svc.add_line(db_session, invoice.id, description="b", quantity=2, unit_price_minor=50)
    db_session.commit()
    fresh = invoice_svc.get_invoice(db_session, invoice.id)
    assert fresh.total_minor == 200
    invoice_svc.remove_line(db_session, invoice.id, line.id)
    db_session.commit()
    assert invoice_svc.get_invoice(db_session, invoice.id).total_minor == 100


def test_invoice_line_count(db_session):
    carrier = make_carrier(db_session, scac="LINC")
    invoice = invoice_svc.create_invoice(db_session, carrier_id=carrier.id)
    db_session.commit()
    invoice_svc.add_line(db_session, invoice.id, description="a", quantity=1, unit_price_minor=10)
    db_session.commit()
    assert invoice_svc.line_count(invoice) == 1


def test_surcharge_activate_deactivate(db_session):
    sc = rate_svc.create_surcharge(db_session, code="FUEL2", kind="flat", value_minor=100)
    db_session.commit()
    rate_svc.set_surcharge_active(db_session, sc.id, False)
    db_session.commit()
    assert rate_svc.list_surcharges(db_session, active_only=True) == []
    rate_svc.set_surcharge_active(db_session, sc.id, True)
    db_session.commit()
    assert len(rate_svc.list_surcharges(db_session, active_only=True)) == 1
