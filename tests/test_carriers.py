"""Tests for carrier domain."""

from __future__ import annotations

from berth.models import Carrier
from berth.schemas.carrier import CarrierCreate
from berth.services import carrier as svc


def test_create_carrier(db_session):
    carrier = svc.create_carrier(
        db_session, CarrierCreate(name="Road Freight", scac="RFCC")
    )
    db_session.commit()
    assert carrier.id is not None
    assert carrier.scac == "RFCC"
    assert carrier.active is True


def test_create_carrier_normalizes_scac(db_session):
    carrier = svc.create_carrier(db_session, CarrierCreate(name="X", scac="ab12"))
    assert carrier.scac == "AB12"


def test_create_duplicate_scac_conflict(db_session):
    svc.create_carrier(db_session, CarrierCreate(name="A", scac="DUPP"))
    db_session.commit()
    import pytest

    with pytest.raises(Exception):
        svc.create_carrier(db_session, CarrierCreate(name="B", scac="dupp"))


def test_get_carrier_not_found(db_session):
    import pytest

    from berth.errors import NotFoundError

    with pytest.raises(NotFoundError):
        svc.get_carrier(db_session, 9999)


def test_get_by_scac(db_session):
    svc.create_carrier(db_session, CarrierCreate(name="A", scac="FIND"))
    db_session.commit()
    found = svc.get_carrier_by_scac(db_session, "find")
    assert found is not None
    assert found.name == "A"


def test_list_carriers_sorted(db_session):
    svc.create_carrier(db_session, CarrierCreate(name="Zed", scac="ZEDC"))
    svc.create_carrier(db_session, CarrierCreate(name="Alpha", scac="ALPC"))
    db_session.commit()
    result = svc.list_carriers(db_session)
    assert [c.name for c in result] == ["Alpha", "Zed"]


def test_list_active_only(db_session):
    a = svc.create_carrier(db_session, CarrierCreate(name="A", scac="AAAA"))
    b = svc.create_carrier(db_session, CarrierCreate(name="B", scac="BBBB"))
    db_session.commit()
    svc.set_carrier_active(db_session, b.id, False)
    db_session.commit()
    result = svc.list_carriers(db_session, active_only=True)
    assert [c.id for c in result] == [a.id]


def test_update_carrier(db_session):
    carrier = svc.create_carrier(db_session, CarrierCreate(name="Old", scac="OLDC"))
    db_session.commit()
    from berth.schemas.carrier import CarrierUpdate

    svc.update_carrier(db_session, carrier.id, CarrierUpdate(name="New Name"))
    db_session.commit()
    assert svc.get_carrier(db_session, carrier.id).name == "New Name"


def test_add_and_remove_contact(db_session):
    carrier = svc.create_carrier(db_session, CarrierCreate(name="C", scac="CTCT"))
    db_session.commit()
    contact = svc.add_contact(
        db_session, carrier.id, name="Dispatcher", email="d@c.com", phone="555", role="ops"
    )
    db_session.commit()
    carrier = svc.get_carrier(db_session, carrier.id)
    assert len(carrier.contacts) == 1
    assert carrier.contacts[0].email == "d@c.com"

    svc.remove_contact(db_session, carrier.id, contact.id)
    db_session.commit()
    from berth.models import CarrierContact

    assert db_session.query(CarrierContact).count() == 0


def test_delete_carrier(db_session):
    carrier = svc.create_carrier(db_session, CarrierCreate(name="D", scac="DELC"))
    db_session.commit()
    svc.delete_carrier(db_session, carrier.id)
    db_session.commit()
    assert db_session.get(Carrier, carrier.id) is None


def test_audit_log_written_on_create(db_session):
    from berth.models import AuditLog

    svc.create_carrier(db_session, CarrierCreate(name="Aud", scac="AUDC"))
    db_session.commit()
    logs = db_session.query(AuditLog).all()
    assert len(logs) == 1
    assert logs[0].action == "create"
    assert logs[0].entity_type == "carriers"
