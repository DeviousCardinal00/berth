"""Tests for cost domain."""

from __future__ import annotations

import pytest

from berth.errors import ConflictError, NotFoundError
from berth.schemas.cost import CostCenterCreate, CostCenterUpdate, CostEntryCreate
from berth.services import cost as svc


def _create_center(db, code="CC-100"):
    return svc.create_center(db, CostCenterCreate(code=code, name="Ops"))


def test_create_center(db_session):
    center = _create_center(db_session)
    db_session.commit()
    assert center.id is not None
    assert center.code == "CC-100"
    assert center.active is True


def test_duplicate_code_conflict(db_session):
    _create_center(db_session)
    db_session.commit()
    with pytest.raises(ConflictError):
        _create_center(db_session, code="CC-100")


def test_get_center_not_found(db_session):
    with pytest.raises(NotFoundError):
        svc.get_center(db_session, 9999)


def test_update_center(db_session):
    center = _create_center(db_session)
    db_session.commit()
    svc.update_center(db_session, center.id, CostCenterUpdate(name="Warehouse Ops"))
    db_session.commit()
    assert svc.get_center(db_session, center.id).name == "Warehouse Ops"


def test_set_inactive(db_session):
    center = _create_center(db_session)
    db_session.commit()
    svc.set_center_active(db_session, center.id, False)
    db_session.commit()
    assert svc.get_center(db_session, center.id).active is False


def test_add_entry(db_session):
    center = _create_center(db_session)
    db_session.commit()
    entry = svc.add_entry(
        db_session, CostEntryCreate(center_id=center.id, amount_minor=1500)
    )
    db_session.commit()
    assert entry.id is not None
    assert entry.posted is False
    entries = svc.list_entries(db_session, center.id)
    assert len(entries) == 1
    assert entries[0].amount_minor == 1500


def test_post_entry_sets_posted(db_session):
    center = _create_center(db_session)
    db_session.commit()
    entry = svc.add_entry(db_session, CostEntryCreate(center_id=center.id))
    db_session.commit()
    svc.post_entry(db_session, entry.id)
    db_session.commit()
    from berth.models.cost import CostEntry

    assert db_session.get(CostEntry, entry.id).posted is True


def test_post_all(db_session):
    center = _create_center(db_session)
    db_session.commit()
    svc.add_entry(db_session, CostEntryCreate(center_id=center.id))
    svc.add_entry(db_session, CostEntryCreate(center_id=center.id))
    db_session.commit()
    count = svc.post_all(db_session, center.id)
    db_session.commit()
    assert count == 2
    assert all(e.posted for e in svc.list_entries(db_session, center.id))


def test_center_totals_sum(db_session):
    c1 = svc.create_center(db_session, CostCenterCreate(code="A", name="A"))
    c2 = svc.create_center(db_session, CostCenterCreate(code="B", name="B"))
    db_session.commit()
    svc.add_entry(db_session, CostEntryCreate(center_id=c1.id, amount_minor=1000))
    svc.add_entry(db_session, CostEntryCreate(center_id=c1.id, amount_minor=2000))
    svc.add_entry(db_session, CostEntryCreate(center_id=c2.id, amount_minor=5000))
    db_session.commit()
    totals = svc.center_totals(db_session)
    assert totals["A"] == 3000
    assert totals["B"] == 5000


def test_unposted_count(db_session):
    center = _create_center(db_session)
    db_session.commit()
    svc.add_entry(db_session, CostEntryCreate(center_id=center.id))
    svc.add_entry(db_session, CostEntryCreate(center_id=center.id))
    db_session.commit()
    assert svc.unposted_entries(db_session) == 2
    entry = svc.list_entries(db_session, center.id)[0]
    svc.post_entry(db_session, entry.id)
    db_session.commit()
    assert svc.unposted_entries(db_session) == 1


def test_list_centers_active_only(db_session):
    svc.create_center(db_session, CostCenterCreate(code="A", name="A"))
    b = svc.create_center(db_session, CostCenterCreate(code="B", name="B"))
    db_session.commit()
    svc.set_center_active(db_session, b.id, False)
    db_session.commit()
    active = svc.list_centers(db_session, active_only=True)
    assert [c.code for c in active] == ["A"]
