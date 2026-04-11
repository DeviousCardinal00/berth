"""Tests for SKU CSV export and timezone offset helpers."""

from __future__ import annotations

from berth.services import pallet as pallet_svc
from berth.services import report as report_svc
from berth.services import timezone as tz_svc


def test_export_skus_csv(db_session):
    pallet_svc.create_sku(db_session, sku="SKUCSV1", description="Widget")
    db_session.commit()
    csv_text = report_svc.export_skus_csv(db_session)
    assert csv_text.startswith("id,sku,description")
    assert "Widget" in csv_text


def test_export_skus_via_dispatch(db_session):
    pallet_svc.create_sku(db_session, sku="SKUCSV2")
    db_session.commit()
    csv_text = report_svc.export_csv(db_session, "skus")
    assert "SKUCSV2" in csv_text


def test_timezone_offset_hours(db_session):
    tz_svc.create_config(db_session, code="chi", iana_name="America/Chicago")
    db_session.commit()
    offset = tz_svc.utc_offset_hours(db_session, "chi")
    assert offset in (-6.0, -5.0)  # CST or CDT depending on time of year


def test_timezone_list_active(db_session):
    tz_svc.create_config(db_session, code="active1", iana_name="UTC", active=True)
    tz_svc.create_config(db_session, code="active2", iana_name="UTC", active=False)
    db_session.commit()
    active = tz_svc.list_active(db_session)
    assert len(active) == 1
    assert active[0].code == "active1"


def test_local_now_for(db_session):
    tz_svc.create_config(db_session, code="utc", iana_name="UTC")
    db_session.commit()
    local = tz_svc.local_now_for(db_session, "utc")
    assert local.tzinfo is not None
