"""Tests for cross-domain analytics helpers."""

from __future__ import annotations

from datetime import timedelta

from berth.services import analytics
from berth.timeutil import utcnow
from tests.conftest import make_carrier


def _make_appointment(db_session, carrier, status="completed"):

    from berth.schemas.appointment import AppointmentCreate
    from berth.services import appointment as apt_svc

    start = utcnow() - timedelta(hours=2)
    data = AppointmentCreate(
        carrier_id=carrier.id,
        operation="receiving",
        scheduled_start=start,
        scheduled_end=start + timedelta(hours=1),
    )
    appt = apt_svc.create_appointment(db_session, data)
    appt.status = status
    if status == "completed":
        appt.completed_at = utcnow()
    db_session.commit()
    return appt


def test_cancellation_rate_zero_when_empty(db_session):
    assert analytics.cancellation_rate(db_session) == 0.0


def test_cancellation_rate(db_session):
    carrier = make_carrier(db_session)
    _make_appointment(db_session, carrier, status="completed")
    _make_appointment(db_session, carrier, status="cancelled")
    rate = analytics.cancellation_rate(db_session)
    assert rate == 0.5


def test_on_time_percentage(db_session):
    carrier = make_carrier(db_session)
    _make_appointment(db_session, carrier, status="completed")
    _make_appointment(db_session, carrier, status="cancelled")
    assert analytics.on_time_percentage(db_session) == 0.5


def test_appointments_in_last_days(db_session):
    carrier = make_carrier(db_session)
    _make_appointment(db_session, carrier, status="completed")
    assert analytics.appointments_in_last_days(db_session, 1) == 1
    assert analytics.appointments_in_last_days(db_session, 30) == 1


def test_equipment_utilization_empty(db_session):
    result = analytics.equipment_utilization(db_session)
    assert result["in_use"] == 0.0
    assert result["available"] == 0.0


def test_equipment_utilization(db_session):
    from berth.schemas.equipment import EquipmentCreate
    from berth.services import equipment as svc

    svc.create_equipment(db_session, EquipmentCreate(asset_number="U1", status="in_use"))
    svc.create_equipment(db_session, EquipmentCreate(asset_number="U2", status="available"))
    db_session.commit()
    result = analytics.equipment_utilization(db_session)
    assert result["in_use"] == 0.5
    assert result["available"] == 0.5


def test_active_driver_count(db_session):
    from berth.schemas.driver import DriverCreate
    from berth.services import driver as svc

    svc.create_driver(db_session, DriverCreate(cdl_number="ADC1", status="active"))
    svc.create_driver(db_session, DriverCreate(cdl_number="ADC2", status="off_duty"))
    db_session.commit()
    assert analytics.active_driver_count(db_session) == 1


def test_volume_by_weekday_keys(db_session):
    result = analytics.volume_by_weekday(db_session)
    assert set(result.keys()) == {
        "Monday",
        "Tuesday",
        "Wednesday",
        "Thursday",
        "Friday",
        "Saturday",
        "Sunday",
    }


def test_inventory_turnover_empty(db_session):
    result = analytics.inventory_turnover(db_session)
    assert result["received_orders"] == 0
    assert result["shipped_orders"] == 0


def test_kpi_summary_keys(db_session):
    result = analytics.kpi_summary(db_session)
    assert "appointments" in result
    assert "cancellation_rate" in result
    assert "on_time_percentage" in result
    assert "revenue_minor" in result
    assert "outstanding_receivables_minor" in result
    assert "active_drivers" in result
    assert "equipment_utilization" in result
    assert "throughput_per_hour" in result


def test_daily_activity_series_length(db_session):
    series = analytics.daily_activity_series(db_session, days=14)
    assert len(series) == 15
    assert all(set(d.keys()) == {"date", "count"} for d in series)


def test_monthly_revenue_series_empty(db_session):
    series = analytics.monthly_revenue_series(db_session)
    assert series == []


def test_detention_cost_by_carrier_empty(db_session):
    assert analytics.detention_cost_by_carrier(db_session) == {}
