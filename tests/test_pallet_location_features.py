"""Tests for pallet location assignment and SKU deactivation."""

from __future__ import annotations

from berth.services import inventory as inventory_svc
from berth.services import pallet as pallet_svc


def test_deactivate_sku(db_session):
    sku = pallet_svc.create_sku(db_session, sku="DEAC1")
    db_session.commit()
    pallet_svc.deactivate_sku(db_session, sku.id)
    db_session.commit()
    assert pallet_svc.get_sku(db_session, sku.id).active is False
    assert pallet_svc.list_skus(db_session, active_only=True) == []


def test_assign_location(db_session):
    sku = pallet_svc.create_sku(db_session, sku="LOCP1")
    db_session.commit()
    pallet = pallet_svc.create_pallet(db_session, sku_id=sku.id, quantity=5)
    db_session.commit()
    loc = inventory_svc.create_location(db_session, code="PLOC")
    db_session.commit()
    pallet_svc.assign_location(db_session, pallet.id, loc.id)
    db_session.commit()
    assert pallet_svc.get_pallet(db_session, pallet.id).location_id == loc.id


def test_clear_location(db_session):
    sku = pallet_svc.create_sku(db_session, sku="LOCP2")
    db_session.commit()
    pallet = pallet_svc.create_pallet(db_session, sku_id=sku.id, quantity=5)
    db_session.commit()
    loc = inventory_svc.create_location(db_session, code="PLOC2")
    db_session.commit()
    pallet_svc.assign_location(db_session, pallet.id, loc.id)
    db_session.commit()
    pallet_svc.clear_location(db_session, pallet.id)
    db_session.commit()
    assert pallet_svc.get_pallet(db_session, pallet.id).location_id is None


def test_pallets_in_location(db_session):
    sku = pallet_svc.create_sku(db_session, sku="LOCP3")
    db_session.commit()
    pallet = pallet_svc.create_pallet(db_session, sku_id=sku.id, quantity=5)
    db_session.commit()
    loc = inventory_svc.create_location(db_session, code="PLOC3")
    db_session.commit()
    pallet_svc.assign_location(db_session, pallet.id, loc.id)
    db_session.commit()
    assert len(pallet_svc.pallets_in_location(db_session, loc.id)) == 1


def test_total_pallet_quantity(db_session):
    sku = pallet_svc.create_sku(db_session, sku="QTY1")
    db_session.commit()
    pallet_svc.create_pallet(db_session, sku_id=sku.id, quantity=10)
    pallet_svc.create_pallet(db_session, sku_id=sku.id, quantity=15)
    db_session.commit()
    assert pallet_svc.total_pallet_quantity(db_session, sku_id=sku.id) == 25
