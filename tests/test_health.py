"""Tests for health/status helpers."""

from __future__ import annotations

from berth.services import health as health_svc
from tests.conftest import make_carrier, make_dock


def test_record_counts(db_session):
    make_carrier(db_session, scac="HLT1")
    make_dock(db_session, code="HLTD")
    counts = health_svc.record_counts(db_session)
    assert counts["carriers"] == 1
    assert counts["docks"] == 1


def test_total_record_count(db_session):
    make_carrier(db_session, scac="HLT2")
    make_carrier(db_session, scac="HLT3")
    assert health_svc.total_record_count(db_session) == 2


def test_system_status(db_session):
    status = health_svc.system_status(db_session)
    assert status["status"] == "ok"
    assert "records" in status
