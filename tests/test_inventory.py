"""Tests for inventory domain."""

from __future__ import annotations

import pytest

from berth.errors import ConflictError, NotFoundError, ValidationError
from berth.services import inventory as svc
from berth.services import pallet as pallet_svc


def test_create_location(db_session):
    loc = svc.create_location(db_session, code="R1", name="Rack 1")
    db_session.commit()
    assert loc.code == "R1"
    assert loc.location_type == "rack"


def test_duplicate_location(db_session):
    svc.create_location(db_session, code="R2")
    db_session.commit()
    with pytest.raises(ConflictError):
        svc.create_location(db_session, code="R2")


def test_record_receipt_move(db_session):
    sku = pallet_svc.create_sku(db_session, sku="INV1")
    db_session.commit()
    loc = svc.create_location(db_session, code="R3")
    db_session.commit()
    move = svc.record_move(
        db_session, sku_id=sku.id, from_location_id=None, to_location_id=loc.id, quantity=20
    )
    db_session.commit()
    assert move.quantity == 20
    assert svc.on_hand(db_session, sku.id, loc.id) == 20


def test_record_move_quantity_must_be_positive(db_session):
    sku = pallet_svc.create_sku(db_session, sku="INV2")
    db_session.commit()
    with pytest.raises(ValidationError):
        svc.record_move(
            db_session, sku_id=sku.id, from_location_id=None, to_location_id=None, quantity=0
        )


def test_record_move_requires_location(db_session):
    sku = pallet_svc.create_sku(db_session, sku="INV3")
    db_session.commit()
    with pytest.raises(ValidationError):
        svc.record_move(
            db_session, sku_id=sku.id, from_location_id=None, to_location_id=None, quantity=5
        )


def test_record_move_unknown_sku(db_session):
    with pytest.raises(NotFoundError):
        svc.record_move(db_session, sku_id=999, from_location_id=None, to_location_id=1, quantity=5)


def test_on_hand_net(db_session):
    sku = pallet_svc.create_sku(db_session, sku="INV4")
    db_session.commit()
    loc = svc.create_location(db_session, code="R4")
    db_session.commit()
    svc.record_move(
        db_session, sku_id=sku.id, to_location_id=loc.id, quantity=100, from_location_id=None
    )
    svc.record_move(
        db_session, sku_id=sku.id, from_location_id=loc.id, quantity=30, to_location_id=None
    )
    db_session.commit()
    assert svc.on_hand(db_session, sku.id, loc.id) == 70


def test_list_moves_by_sku(db_session):
    sku = pallet_svc.create_sku(db_session, sku="INV5")
    db_session.commit()
    loc = svc.create_location(db_session, code="R5")
    db_session.commit()
    svc.record_move(
        db_session, sku_id=sku.id, to_location_id=loc.id, quantity=5, from_location_id=None
    )
    db_session.commit()
    assert len(svc.list_moves(db_session, sku_id=sku.id)) == 1
