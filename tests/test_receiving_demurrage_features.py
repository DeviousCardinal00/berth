"""Tests for receiving closure and daily-rounded demurrage."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta

import pytest

from berth.errors import BusinessRuleError
from berth.services import detention as detention_svc
from berth.services import pallet as pallet_svc
from berth.services import receiving as receiving_svc
from tests.conftest import make_carrier


def test_close_with_shortage_within_tolerance(db_session):
    sku = pallet_svc.create_sku(db_session, sku="TOL1")
    db_session.commit()
    order = receiving_svc.create_order(db_session)
    db_session.commit()
    line = receiving_svc.add_line(db_session, order.id, sku_id=sku.id, expected_quantity=10)
    db_session.commit()
    receiving_svc.start_transit(db_session, order.id)
    receiving_svc.mark_at_dock(db_session, order.id)
    db_session.commit()
    receiving_svc.receive_line(db_session, order.id, line.id, 8)
    db_session.commit()
    receiving_svc.close_with_shortage(db_session, order.id, tolerance=2)
    db_session.commit()
    assert receiving_svc.get_order(db_session, order.id).status == "received"


def test_close_with_shortage_exceeds_tolerance(db_session):
    sku = pallet_svc.create_sku(db_session, sku="TOL2")
    db_session.commit()
    order = receiving_svc.create_order(db_session)
    db_session.commit()
    line = receiving_svc.add_line(db_session, order.id, sku_id=sku.id, expected_quantity=10)
    db_session.commit()
    receiving_svc.start_transit(db_session, order.id)
    receiving_svc.mark_at_dock(db_session, order.id)
    db_session.commit()
    receiving_svc.receive_line(db_session, order.id, line.id, 5)
    db_session.commit()
    with pytest.raises(BusinessRuleError):
        receiving_svc.close_with_shortage(db_session, order.id, tolerance=2)


def test_total_received_units(db_session):
    sku = pallet_svc.create_sku(db_session, sku="TOT1")
    db_session.commit()
    order = receiving_svc.create_order(db_session)
    db_session.commit()
    line = receiving_svc.add_line(db_session, order.id, sku_id=sku.id, expected_quantity=10)
    db_session.commit()
    receiving_svc.start_transit(db_session, order.id)
    receiving_svc.mark_at_dock(db_session, order.id)
    db_session.commit()
    receiving_svc.receive_line(db_session, order.id, line.id, 4)
    db_session.commit()
    assert receiving_svc.total_received_units(db_session, order.id) == 4


def test_cancel_receiving_order(db_session):
    order = receiving_svc.create_order(db_session)
    db_session.commit()
    receiving_svc.cancel_order(db_session, order.id)
    db_session.commit()
    assert receiving_svc.get_order(db_session, order.id).status == "cancelled"


def test_cancel_received_order_rejected(db_session):
    sku = pallet_svc.create_sku(db_session, sku="TOT2")
    db_session.commit()
    order = receiving_svc.create_order(db_session)
    db_session.commit()
    line = receiving_svc.add_line(db_session, order.id, sku_id=sku.id, expected_quantity=1)
    db_session.commit()
    receiving_svc.start_transit(db_session, order.id)
    receiving_svc.mark_at_dock(db_session, order.id)
    receiving_svc.receive_line(db_session, order.id, line.id, 1)
    db_session.commit()
    receiving_svc.finalize_receiving(db_session, order.id)
    db_session.commit()
    with pytest.raises(BusinessRuleError):
        receiving_svc.cancel_order(db_session, order.id)


def test_days_held_rounds_up():
    start = datetime(2026, 3, 1, 12, 0, tzinfo=UTC)
    end = start + timedelta(hours=1)
    assert detention_svc.days_held(start, end) == 1


def test_days_held_partial_day_rounds_up():
    start = datetime(2026, 3, 1, tzinfo=UTC)
    end = start + timedelta(days=1, hours=1)
    assert detention_svc.days_held(start, end) == 2


def test_compute_demurrage_daily(db_session):
    carrier = make_carrier(db_session, scac="DMRR")
    start = datetime(2026, 3, 1, tzinfo=UTC)
    record = detention_svc.compute_demurrage_daily(
        db_session,
        carrier.id,
        free_days=1,
        rate_per_day_minor=5000,
        start_at=start,
        end_at=start + timedelta(days=2, hours=1),
    )
    db_session.commit()
    assert record.billable_minutes == 2
    assert record.amount_minor == 10000


def test_invoiced_amount(db_session):
    carrier = make_carrier(db_session, scac="INVD")
    start = datetime(2026, 3, 1, tzinfo=UTC)
    record = detention_svc.compute_demurrage_daily(
        db_session,
        carrier.id,
        free_days=0,
        rate_per_day_minor=1000,
        start_at=start,
        end_at=start + timedelta(days=1),
    )
    db_session.commit()
    detention_svc.mark_invoiced(db_session, record.id, 5)
    db_session.commit()
    assert detention_svc.invoiced_amount(db_session, carrier_id=carrier.id) == 1000
