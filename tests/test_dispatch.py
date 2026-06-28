"""Tests for dispatch domain."""

from __future__ import annotations

import pytest

from berth.errors import ConflictError, NotFoundError
from berth.models.dispatch import LoadStop
from berth.schemas.dispatch import DispatchPlanCreate, DispatchPlanUpdate, LoadStopCreate
from berth.services import dispatch as svc


def _make_plan(db, number="P-100", **kw):
    plan = svc.create_plan(db, DispatchPlanCreate(plan_number=number, **kw))
    db.commit()
    return plan


def test_create_plan(db_session):
    plan = _make_plan(db_session, origin="Chicago", destination="Memphis")
    assert plan.id is not None
    assert plan.status == "draft"
    assert plan.origin == "Chicago"


def test_duplicate_plan_number_conflict(db_session):
    _make_plan(db_session, number="DUP")
    with pytest.raises(ConflictError):
        svc.create_plan(db_session, DispatchPlanCreate(plan_number="DUP"))


def test_get_plan_not_found(db_session):
    with pytest.raises(NotFoundError):
        svc.get_plan(db_session, 9999)


def test_get_plan_by_number(db_session):
    _make_plan(db_session, number="BYNUM")
    found = svc.get_plan_by_number(db_session, "BYNUM")
    assert found is not None
    assert found.plan_number == "BYNUM"
    assert svc.get_plan_by_number(db_session, "MISSING") is None


def test_update_plan(db_session):
    plan = _make_plan(db_session)
    svc.update_plan(db_session, plan.id, DispatchPlanUpdate(origin="Detroit"))
    db_session.commit()
    assert svc.get_plan(db_session, plan.id).origin == "Detroit"


def test_update_plan_status(db_session):
    plan = _make_plan(db_session)
    svc.update_plan_status(db_session, plan.id, "dispatched")
    db_session.commit()
    assert svc.get_plan(db_session, plan.id).status == "dispatched"


def test_add_stop_auto_sequences(db_session):
    plan = _make_plan(db_session)
    s1 = svc.add_stop(db_session, plan.id, LoadStopCreate(location="dock_1", action="pickup"))
    s2 = svc.add_stop(db_session, plan.id, LoadStopCreate(location="dock_2", action="delivery"))
    db_session.commit()
    assert s1.stop_sequence == 0
    assert s2.stop_sequence == 1


def test_complete_stop_sets_completed_at(db_session):
    plan = _make_plan(db_session)
    stop = svc.add_stop(db_session, plan.id, LoadStopCreate(location="dock_3"))
    db_session.commit()
    svc.complete_stop(db_session, stop.id)
    db_session.commit()
    done = db_session.get(LoadStop, stop.id)
    assert done.completed is True
    assert done.completed_at is not None


def test_complete_stop_not_found(db_session):
    with pytest.raises(NotFoundError):
        svc.complete_stop(db_session, 9999)


def test_counts_by_status(db_session):
    _make_plan(db_session, number="C1", status="draft")
    _make_plan(db_session, number="C2", status="draft")
    _make_plan(db_session, number="C3", status="dispatched")
    counts = svc.plan_counts_by_status(db_session)
    assert counts["draft"] == 2
    assert counts["dispatched"] == 1


def test_list_plans_filter_by_status(db_session):
    _make_plan(db_session, number="L1", status="draft")
    _make_plan(db_session, number="L2", status="completed")
    drafts = svc.list_plans(db_session, status="draft")
    assert [p.plan_number for p in drafts] == ["L1"]
    all_plans = svc.list_plans(db_session)
    assert len(all_plans) == 2


def test_total_planned_distance(db_session):
    _make_plan(db_session, number="D1", total_distance_km=100)
    _make_plan(db_session, number="D2", total_distance_km=250)
    assert svc.total_planned_distance(db_session) == 350
