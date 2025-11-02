"""Tests for yard domain."""

from __future__ import annotations

import pytest

from berth.errors import ConflictError, NotFoundError
from berth.models import Yard
from berth.schemas.yard import YardCreate
from berth.services import yard as svc


def test_create_yard(db_session):
    yard = svc.create_yard(db_session, YardCreate(code="Y1", name="Main Yard"))
    db_session.commit()
    assert yard.code == "Y1"
    assert yard.capacity_bays == 0


def test_create_duplicate_yard(db_session):
    svc.create_yard(db_session, YardCreate(code="Y2"))
    db_session.commit()
    with pytest.raises(ConflictError):
        svc.create_yard(db_session, YardCreate(code="y2"))


def test_get_yard_not_found(db_session):
    with pytest.raises(NotFoundError):
        svc.get_yard(db_session, 99)


def test_add_bay(db_session):
    yard = svc.create_yard(db_session, YardCreate(code="Y3"))
    db_session.commit()
    bay = svc.add_bay(db_session, yard.id, "A1")
    db_session.commit()
    assert bay.bay_number == "A1"
    assert bay.occupied is False


def test_add_duplicate_bay(db_session):
    yard = svc.create_yard(db_session, YardCreate(code="Y4"))
    db_session.commit()
    svc.add_bay(db_session, yard.id, "A2")
    db_session.commit()
    with pytest.raises(ConflictError):
        svc.add_bay(db_session, yard.id, "A2")


def test_assign_and_release_bay(db_session):
    yard = svc.create_yard(db_session, YardCreate(code="Y5"))
    db_session.commit()
    bay = svc.add_bay(db_session, yard.id, "B1")
    db_session.commit()

    svc.assign_trailer_to_bay(db_session, bay.id, "TR-123")
    db_session.commit()
    assert svc.available_bays(db_session, yard.id) == 0

    with pytest.raises(ConflictError):
        svc.assign_trailer_to_bay(db_session, bay.id, "TR-999")

    svc.release_bay(db_session, bay.id)
    db_session.commit()
    assert svc.available_bays(db_session, yard.id) == 1


def test_space_available(db_session):
    yard = svc.create_yard(db_session, YardCreate(code="Y6"))
    db_session.commit()
    assert svc.space_available(db_session, yard.id) is False
    svc.add_bay(db_session, yard.id, "C1")
    db_session.commit()
    assert svc.space_available(db_session, yard.id) is True


def test_delete_yard(db_session):
    yard = svc.create_yard(db_session, YardCreate(code="Y7"))
    db_session.commit()
    svc.delete_yard(db_session, yard.id)
    db_session.commit()
    assert db_session.get(Yard, yard.id) is None
