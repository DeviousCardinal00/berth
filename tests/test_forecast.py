"""Tests for forecast domain."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta

import pytest

from berth.errors import NotFoundError
from berth.services import forecast as svc


def _date(days_from_now: int) -> datetime:
    return datetime.now(UTC) + timedelta(days=days_from_now)


def _make_snapshot(db_session, *, snapshot_type: str = "appointments", horizon_days: int = 7):
    snapshot = svc.create_snapshot(db_session, snapshot_type, horizon_days=horizon_days)
    db_session.commit()
    return snapshot


def test_create_snapshot(db_session):
    snapshot = _make_snapshot(db_session)
    assert snapshot.id is not None
    assert snapshot.snapshot_type == "appointments"
    assert snapshot.horizon_days == 7
    assert snapshot.generated_at is not None


def test_add_bucket(db_session):
    snapshot = _make_snapshot(db_session)
    bucket = svc.add_bucket(db_session, snapshot.id, _date(1), 10)
    db_session.commit()
    assert bucket.id is not None
    assert bucket.forecasted_count == 10
    assert bucket.actual_count == 0


def test_get_snapshot_not_found(db_session):
    with pytest.raises(NotFoundError):
        svc.get_snapshot(db_session, 9999)


def test_list_snapshots_filtered_by_type(db_session):
    _make_snapshot(db_session, snapshot_type="receiving")
    _make_snapshot(db_session, snapshot_type="shipping")
    _make_snapshot(db_session, snapshot_type="receiving")

    receiving = svc.list_snapshots(db_session, snapshot_type="receiving")
    assert len(receiving) == 2
    all_snaps = svc.list_snapshots(db_session)
    assert len(all_snaps) == 3


def test_set_actual(db_session):
    snapshot = _make_snapshot(db_session)
    bucket = svc.add_bucket(db_session, snapshot.id, _date(1), 10)
    db_session.commit()
    svc.set_actual(db_session, bucket.id, 12)
    db_session.commit()
    assert svc.get_bucket(db_session, bucket.id).actual_count == 12


def test_accuracy_returns_float_when_actuals_exist(db_session):
    snapshot = _make_snapshot(db_session)
    bucket = svc.add_bucket(db_session, snapshot.id, _date(1), 10)
    svc.add_bucket(db_session, snapshot.id, _date(2), 20)
    db_session.commit()
    svc.set_actual(db_session, bucket.id, 12)
    db_session.commit()
    acc = svc.snapshot_accuracy(db_session, snapshot.id)
    assert acc is not None
    assert acc > 0


def test_accuracy_returns_none_when_no_actuals(db_session):
    snapshot = _make_snapshot(db_session)
    svc.add_bucket(db_session, snapshot.id, _date(1), 10)
    db_session.commit()
    assert svc.snapshot_accuracy(db_session, snapshot.id) is None


def test_total_forecasted_sum(db_session):
    snapshot = _make_snapshot(db_session)
    svc.add_bucket(db_session, snapshot.id, _date(1), 10)
    svc.add_bucket(db_session, snapshot.id, _date(2), 20)
    svc.add_bucket(db_session, snapshot.id, _date(3), 5)
    db_session.commit()
    assert svc.total_forecasted(db_session, snapshot.id) == 35


def test_total_forecasted_empty_snapshot(db_session):
    snapshot = _make_snapshot(db_session)
    assert svc.total_forecasted(db_session, snapshot.id) == 0


def test_buckets_by_date(db_session):
    snapshot = _make_snapshot(db_session)
    d1 = _date(1)
    d2 = _date(2)
    svc.add_bucket(db_session, snapshot.id, d1, 10)
    svc.add_bucket(db_session, snapshot.id, d2, 20)
    db_session.commit()
    mapping = svc.buckets_by_date(db_session, snapshot.id)
    assert len(mapping) == 2
    assert mapping[d1.date().isoformat()] == 10
    assert mapping[d2.date().isoformat()] == 20
