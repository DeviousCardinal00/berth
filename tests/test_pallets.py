"""Tests for pallet and SKU domain."""

from __future__ import annotations

import pytest

from berth.errors import ConflictError, NotFoundError, ValidationError
from berth.services import pallet as svc


def test_create_sku(db_session):
    sku = svc.create_sku(db_session, sku="SKU100", description="Widget")
    db_session.commit()
    assert sku.sku == "SKU100"
    assert sku.description == "Widget"


def test_duplicate_sku_conflict(db_session):
    svc.create_sku(db_session, sku="SKU101")
    db_session.commit()
    with pytest.raises(ConflictError):
        svc.create_sku(db_session, sku="SKU101")


def test_get_sku_not_found(db_session):
    with pytest.raises(NotFoundError):
        svc.get_sku(db_session, 8888)


def test_get_sku_by_code(db_session):
    svc.create_sku(db_session, sku="SKU102")
    db_session.commit()
    assert svc.get_sku_by_code(db_session, "SKU102") is not None
    assert svc.get_sku_by_code(db_session, "NOPE") is None


def test_create_pallet(db_session):
    pallet = svc.create_pallet(db_session, quantity=12)
    db_session.commit()
    assert pallet.pallet_number.startswith("PLT-")
    assert pallet.quantity == 12
    assert pallet.status == "created"


def test_create_pallet_unknown_sku(db_session):
    with pytest.raises(NotFoundError):
        svc.create_pallet(db_session, sku_id=777, quantity=1)


def test_create_pallet_negative_quantity(db_session):
    with pytest.raises(ValidationError):
        svc.create_pallet(db_session, quantity=-3)


def test_pallet_numbers_unique(db_session):
    p1 = svc.create_pallet(db_session)
    p2 = svc.create_pallet(db_session)
    db_session.commit()
    assert p1.pallet_number != p2.pallet_number


def test_set_pallet_status(db_session):
    pallet = svc.create_pallet(db_session)
    db_session.commit()
    svc.set_pallet_status(db_session, pallet.id, "staged")
    db_session.commit()
    assert svc.get_pallet(db_session, pallet.id).status == "staged"


def test_set_invalid_status(db_session):
    pallet = svc.create_pallet(db_session)
    db_session.commit()
    with pytest.raises(ValidationError):
        svc.set_pallet_status(db_session, pallet.id, "flying")
