"""Tests for receiving domain."""

from __future__ import annotations

import pytest

from berth.errors import BusinessRuleError, NotFoundError, ValidationError
from berth.services import pallet as pallet_svc
from berth.services import receiving as svc


def test_create_order(db_session):
    order = svc.create_order(db_session, expected_pallets=4)
    db_session.commit()
    assert order.order_number.startswith("RO-")
    assert order.status == "draft"


def test_add_line(db_session):
    sku = pallet_svc.create_sku(db_session, sku="SKU1")
    db_session.commit()
    order = svc.create_order(db_session)
    db_session.commit()
    line = svc.add_line(db_session, order.id, sku_id=sku.id, expected_quantity=10)
    db_session.commit()
    assert line.expected_quantity == 10


def test_add_line_unknown_sku(db_session):
    order = svc.create_order(db_session)
    db_session.commit()
    with pytest.raises(NotFoundError):
        svc.add_line(db_session, order.id, sku_id=999, expected_quantity=1)


def test_add_line_negative_quantity(db_session):
    sku = pallet_svc.create_sku(db_session, sku="SKU2")
    db_session.commit()
    order = svc.create_order(db_session)
    db_session.commit()
    with pytest.raises(ValidationError):
        svc.add_line(db_session, order.id, sku_id=sku.id, expected_quantity=-1)


def test_receive_flow(db_session):
    sku = pallet_svc.create_sku(db_session, sku="SKU3")
    db_session.commit()
    order = svc.create_order(db_session, expected_pallets=1)
    db_session.commit()
    line = svc.add_line(db_session, order.id, sku_id=sku.id, expected_quantity=5)
    db_session.commit()

    svc.start_transit(db_session, order.id)
    db_session.commit()
    assert svc.get_order(db_session, order.id).status == "in_transit"

    svc.mark_at_dock(db_session, order.id)
    db_session.commit()
    assert svc.get_order(db_session, order.id).status == "at_dock"

    svc.receive_line(db_session, order.id, line.id, 5)
    db_session.commit()
    order2 = svc.finalize_receiving(db_session, order.id)
    db_session.commit()
    assert order2.status == "received"


def test_receive_exceeds_expected(db_session):
    sku = pallet_svc.create_sku(db_session, sku="SKU4")
    db_session.commit()
    order = svc.create_order(db_session)
    db_session.commit()
    line = svc.add_line(db_session, order.id, sku_id=sku.id, expected_quantity=2)
    db_session.commit()
    svc.start_transit(db_session, order.id)
    svc.mark_at_dock(db_session, order.id)
    db_session.commit()
    with pytest.raises(BusinessRuleError):
        svc.receive_line(db_session, order.id, line.id, 3)


def test_finalize_short_rejected(db_session):
    sku = pallet_svc.create_sku(db_session, sku="SKU5")
    db_session.commit()
    order = svc.create_order(db_session)
    db_session.commit()
    svc.add_line(db_session, order.id, sku_id=sku.id, expected_quantity=5)
    db_session.commit()
    svc.start_transit(db_session, order.id)
    svc.mark_at_dock(db_session, order.id)
    db_session.commit()
    with pytest.raises(BusinessRuleError):
        svc.finalize_receiving(db_session, order.id)


def test_list_filter_by_carrier(db_session):
    o1 = svc.create_order(db_session, carrier_id=10)
    svc.create_order(db_session, carrier_id=20)
    db_session.commit()
    result = svc.list_orders(db_session, carrier_id=10)
    assert [o.id for o in result] == [o1.id]
