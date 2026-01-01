"""Tests for shipping lifecycle and yard capacity features."""

from __future__ import annotations

import pytest

from berth.errors import BusinessRuleError
from berth.schemas.yard import YardCreate
from berth.services import pallet as pallet_svc
from berth.services import shipping as shipping_svc
from berth.services import yard as yard_svc


def test_shipping_full_flow_to_dock(db_session):
    sku = pallet_svc.create_sku(db_session, sku="FLD1")
    db_session.commit()
    order = shipping_svc.create_order(db_session, expected_pallets=1)
    db_session.commit()
    line = shipping_svc.add_line(db_session, order.id, sku_id=sku.id, expected_quantity=2)
    db_session.commit()
    shipping_svc.start_picking(db_session, order.id)
    db_session.commit()
    shipping_svc.ship_line(db_session, order.id, line.id, 2)
    db_session.commit()
    shipping_svc.stage(db_session, order.id)
    db_session.commit()
    shipping_svc.mark_at_dock(db_session, order.id)
    db_session.commit()
    assert shipping_svc.get_order(db_session, order.id).status == "at_dock"
    shipping_svc.mark_shipped(db_session, order.id)
    db_session.commit()
    assert shipping_svc.get_order(db_session, order.id).status == "shipped"


def test_generate_bol_number(db_session):
    order = shipping_svc.create_order(db_session)
    db_session.commit()
    assert order.bol_number == ""
    shipping_svc.generate_bol_number(db_session, order.id)
    db_session.commit()
    assert shipping_svc.get_order(db_session, order.id).bol_number.startswith("BOL-")


def test_generate_bol_idempotent(db_session):
    order = shipping_svc.create_order(db_session, bol_number="BOL-CUSTOM")
    db_session.commit()
    shipping_svc.generate_bol_number(db_session, order.id)
    db_session.commit()
    assert shipping_svc.get_order(db_session, order.id).bol_number == "BOL-CUSTOM"


def test_cancel_order(db_session):
    order = shipping_svc.create_order(db_session)
    db_session.commit()
    shipping_svc.cancel_orders(db_session, order.id)
    db_session.commit()
    assert shipping_svc.get_order(db_session, order.id).status == "cancelled"


def test_cancel_shipped_order_rejected(db_session):
    sku = pallet_svc.create_sku(db_session, sku="CANC1")
    db_session.commit()
    order = shipping_svc.create_order(db_session)
    db_session.commit()
    line = shipping_svc.add_line(db_session, order.id, sku_id=sku.id, expected_quantity=1)
    db_session.commit()
    shipping_svc.start_picking(db_session, order.id)
    shipping_svc.ship_line(db_session, order.id, line.id, 1)
    shipping_svc.stage(db_session, order.id)
    shipping_svc.mark_shipped(db_session, order.id)
    db_session.commit()
    with pytest.raises(BusinessRuleError):
        shipping_svc.cancel_orders(db_session, order.id)


def test_open_orders_excludes_shipped(db_session):
    o1 = shipping_svc.create_order(db_session)
    o2 = shipping_svc.create_order(db_session)
    db_session.commit()
    shipping_svc.cancel_orders(db_session, o2.id)
    db_session.commit()
    open_orders = shipping_svc.open_orders(db_session)
    assert [o.id for o in open_orders] == [o1.id]


def test_yard_at_capacity(db_session):
    yard = yard_svc.create_yard(db_session, YardCreate(code="CAP1"))
    db_session.commit()
    bay = yard_svc.add_bay(db_session, yard.id, "B1")
    db_session.commit()
    assert yard_svc.is_at_capacity(db_session, yard.id) is False
    yard_svc.assign_trailer_to_bay(db_session, bay.id, "T1")
    db_session.commit()
    assert yard_svc.is_at_capacity(db_session, yard.id) is True


def test_yard_bay_count(db_session):
    yard = yard_svc.create_yard(db_session, YardCreate(code="CAP2"))
    db_session.commit()
    yard_svc.add_bay(db_session, yard.id, "B1")
    yard_svc.add_bay(db_session, yard.id, "B2")
    db_session.commit()
    assert yard_svc.bay_count(db_session, yard.id) == 2


def test_yard_list_by_code(db_session):
    yard_svc.create_yard(db_session, YardCreate(code="NORTH"))
    yard_svc.create_yard(db_session, YardCreate(code="SOUTH"))
    db_session.commit()
    result = yard_svc.list_by_code(db_session, "north")
    assert [y.code for y in result] == ["NORTH"]
