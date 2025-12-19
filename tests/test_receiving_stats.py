"""Tests for receiving order statistics."""

from __future__ import annotations

from berth.services import pallet as pallet_svc
from berth.services import receiving as receiving_svc


def test_order_count(db_session):
    receiving_svc.create_order(db_session)
    receiving_svc.create_order(db_session)
    db_session.commit()
    assert receiving_svc.order_count(db_session) == 2


def test_order_count_by_status(db_session):
    order = receiving_svc.create_order(db_session)
    db_session.commit()
    receiving_svc.cancel_order(db_session, order.id)
    db_session.commit()
    assert receiving_svc.order_count(db_session, status="cancelled") == 1
    assert receiving_svc.order_count(db_session, status="draft") == 0


def test_received_units_by_sku(db_session):
    sku = pallet_svc.create_sku(db_session, sku="UNITS1")
    db_session.commit()
    order = receiving_svc.create_order(db_session)
    db_session.commit()
    line = receiving_svc.add_line(db_session, order.id, sku_id=sku.id, expected_quantity=10)
    db_session.commit()
    receiving_svc.start_transit(db_session, order.id)
    receiving_svc.mark_at_dock(db_session, order.id)
    db_session.commit()
    receiving_svc.receive_line(db_session, order.id, line.id, 7)
    db_session.commit()
    assert receiving_svc.received_units_by_sku(db_session, order.id) == {sku.id: 7}


def test_total_expected_units(db_session):
    sku = pallet_svc.create_sku(db_session, sku="UNITS2")
    db_session.commit()
    order = receiving_svc.create_order(db_session)
    db_session.commit()
    receiving_svc.add_line(db_session, order.id, sku_id=sku.id, expected_quantity=4)
    receiving_svc.add_line(db_session, order.id, sku_id=sku.id, expected_quantity=6)
    db_session.commit()
    assert receiving_svc.total_expected_units(db_session, order.id) == 10
