"""Tests for driver domain."""

from __future__ import annotations

from datetime import timedelta

import pytest

from berth.errors import ConflictError, NotFoundError
from berth.schemas.driver import DriverCreate, DriverUpdate, HosLogCreate
from berth.services import driver as svc
from berth.timeutil import utcnow


def test_create_driver(db_session):
    d = svc.create_driver(db_session, DriverCreate(cdl_number="CDL111"))
    db_session.commit()
    assert d.id is not None
    assert d.cdl_number == "CDL111"


def test_cdl_uppercased(db_session):
    d = svc.create_driver(db_session, DriverCreate(cdl_number="cdl222"))
    assert d.cdl_number == "CDL222"


def test_duplicate_cdl_conflict(db_session):
    svc.create_driver(db_session, DriverCreate(cdl_number="DUPC"))
    db_session.commit()
    with pytest.raises(ConflictError):
        svc.create_driver(db_session, DriverCreate(cdl_number="dupc"))


def test_get_driver_not_found(db_session):
    with pytest.raises(NotFoundError):
        svc.get_driver(db_session, 9999)


def test_update_driver(db_session):
    d = svc.create_driver(db_session, DriverCreate(cdl_number="UPDD"))
    db_session.commit()
    svc.update_driver(db_session, d.id, DriverUpdate(first_name="Jane", last_name="Doe"))
    db_session.commit()
    assert svc.get_driver(db_session, d.id).first_name == "Jane"


def test_set_status(db_session):
    d = svc.create_driver(db_session, DriverCreate(cdl_number="STAT"))
    db_session.commit()
    svc.set_driver_status(db_session, d.id, "suspended")
    db_session.commit()
    assert svc.get_driver(db_session, d.id).status == "suspended"


def test_start_hos_closes_open(db_session):
    d = svc.create_driver(db_session, DriverCreate(cdl_number="HOS1"))
    db_session.commit()
    now = utcnow()
    first = svc.start_hos_log(
        db_session, HosLogCreate(driver_id=d.id, status="driving", start_at=now)
    )
    db_session.commit()
    svc.start_hos_log(
        db_session, HosLogCreate(driver_id=d.id, status="off_duty", start_at=now)
    )
    db_session.commit()
    from berth.models import HosLog

    first_log = db_session.get(HosLog, first.id)
    assert first_log.end_at is not None


def test_end_hos_log(db_session):
    d = svc.create_driver(db_session, DriverCreate(cdl_number="HOS2"))
    db_session.commit()
    log = svc.start_hos_log(
        db_session,
        HosLogCreate(driver_id=d.id, status="on_duty", start_at=utcnow()),
    )
    db_session.commit()
    svc.end_hos_log(db_session, log.id)
    db_session.commit()
    from berth.models import HosLog

    assert db_session.get(HosLog, log.id).end_at is not None


def test_hos_available_minutes(db_session):
    d = svc.create_driver(db_session, DriverCreate(cdl_number="HOS3"))
    db_session.commit()
    now = utcnow()
    svc.start_hos_log(
        db_session,
        HosLogCreate(driver_id=d.id, status="driving", start_at=now - timedelta(hours=4)),
    )
    db_session.commit()
    available = svc.hos_available_minutes(db_session, d.id)
    assert available <= 14 * 60
    assert available > 0


def test_counts(db_session):
    svc.create_driver(db_session, DriverCreate(cdl_number="CNT1", status="active"))
    svc.create_driver(db_session, DriverCreate(cdl_number="CNT2", status="off_duty"))
    db_session.commit()
    counts = svc.driver_counts_by_status(db_session)
    assert counts["active"] == 1
    assert counts["off_duty"] == 1
