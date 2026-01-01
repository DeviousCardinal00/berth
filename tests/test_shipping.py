"""Tests for shipping domain."""

from __future__ import annotations

import pytest

from berth.errors import BusinessRuleError, NotFoundError
from berth.services import pallet as pallet_svc
from berth.services import shipping as svc


def test_create_order(db_session):
    order = svc.create_order(db_session, bol_number="BOL1", expected_pallets=2)
    db_session.commit()
    assert order.order_number.startswith("SO-")
    assert order.bol_number == "BOL1"


def test_add_line(db_session):
    sku = pallet_svc.create_sku(db_session, sku="SHIP1")
    db_session.commit()
    order = svc.create_order(db_session)
    db_session.commit()
    line = svc.add_line(db_session, order.id, sku_id=sku.id, expected_quantity=8)
    db_session.commit()
    assert line.expected_quantity == 8


def test_add_line_unknown_sku(db_session):
    order = svc.create_order(db_session)
    db_session.commit()
    with pytest.raises(NotFoundError):
        svc.add_line(db_session, order.id, sku_id=123, expected_quantity=1)


def test_ship_flow(db_session):
    sku = pallet_svc.create_sku(db_session, sku="SHIP2")
    db_session.commit()
    order = svc.create_order(db_session, expected_pallets=1)
    db_session.commit()
    line = svc.add_line(db_session, order.id, sku_id=sku.id, expected_quantity=3)
    db_session.commit()

    svc.start_picking(db_session, order.id)
    db_session.commit()
    assert svc.get_order(db_session, order.id).status == "picking"

    svc.ship_line(db_session, order.id, line.id, 3)
    db_session.commit()

    svc.stage(db_session, order.id)
    db_session.commit()
    assert svc.get_order(db_session, order.id).status == "staged"

    svc.mark_shipped(db_session, order.id)
    db_session.commit()
    assert svc.get_order(db_session, order.id).status == "shipped"


def test_stage_requires_full_pick(db_session):
    sku = pallet_svc.create_sku(db_session, sku="SHIP3")
    db_session.commit()
    order = svc.create_order(db_session)
    db_session.commit()
    svc.add_line(db_session, order.id, sku_id=sku.id, expected_quantity=5)
    db_session.commit()
    svc.start_picking(db_session, order.id)
    db_session.commit()
    with pytest.raises(BusinessRuleError):
        svc.stage(db_session, order.id)


def test_ship_exceeds_expected(db_session):
    sku = pallet_svc.create_sku(db_session, sku="SHIP4")
    db_session.commit()
    order = svc.create_order(db_session)
    db_session.commit()
    line = svc.add_line(db_session, order.id, sku_id=sku.id, expected_quantity=2)
    db_session.commit()
    svc.start_picking(db_session, order.id)
    db_session.commit()
    with pytest.raises(BusinessRuleError):
        svc.ship_line(db_session, order.id, line.id, 5)


def test_ship_without_shipping(db_session):
    order = svc.create_order(db_session)
    db_session.commit()
    with pytest.raises(BusinessRuleError):
        svc.mark_shipped(db_session, order.id)
