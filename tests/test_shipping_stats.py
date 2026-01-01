"""Tests for shipping order statistics."""

from __future__ import annotations

from berth.services import pallet as pallet_svc
from berth.services import shipping as shipping_svc


def test_shipping_order_count(db_session):
    shipping_svc.create_order(db_session)
    shipping_svc.create_order(db_session)
    db_session.commit()
    assert shipping_svc.order_count(db_session) == 2


def test_shipping_order_count_by_status(db_session):
    order = shipping_svc.create_order(db_session)
    db_session.commit()
    shipping_svc.cancel_orders(db_session, order.id)
    db_session.commit()
    assert shipping_svc.order_count(db_session, status="cancelled") == 1


def test_shipped_units_by_sku(db_session):
    sku = pallet_svc.create_sku(db_session, sku="SUNITS1")
    db_session.commit()
    order = shipping_svc.create_order(db_session)
    db_session.commit()
    line = shipping_svc.add_line(db_session, order.id, sku_id=sku.id, expected_quantity=5)
    db_session.commit()
    shipping_svc.start_picking(db_session, order.id)
    db_session.commit()
    shipping_svc.ship_line(db_session, order.id, line.id, 5)
    db_session.commit()
    assert shipping_svc.shipped_units_by_sku(db_session, order.id) == {sku.id: 5}


def test_shipping_total_expected_units(db_session):
    sku = pallet_svc.create_sku(db_session, sku="SUNITS2")
    db_session.commit()
    order = shipping_svc.create_order(db_session)
    db_session.commit()
    shipping_svc.add_line(db_session, order.id, sku_id=sku.id, expected_quantity=3)
    shipping_svc.add_line(db_session, order.id, sku_id=sku.id, expected_quantity=7)
    db_session.commit()
    assert shipping_svc.total_expected_units(db_session, order.id) == 10
