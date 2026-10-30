"""Tests for carrier summary, inventory reversal, and receiving discrepancy."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta

from berth.schemas.appointment import AppointmentCreate
from berth.schemas.carrier import CarrierCreate
from berth.services import appointment as appt_svc
from berth.services import carrier as carrier_svc
from berth.services import inventory as inventory_svc
from berth.services import pallet as pallet_svc
from berth.services import receiving as receiving_svc
from tests.conftest import make_carrier, make_dock


def test_search_carriers_by_name(db_session):
    carrier_svc.create_carrier(db_session, CarrierCreate(name="Road Freight", scac="RFCC"))
    carrier_svc.create_carrier(db_session, CarrierCreate(name="Ocean Line", scac="OCLN"))
    db_session.commit()
    results = carrier_svc.search_carriers(db_session, "ocean")
    assert [c.name for c in results] == ["Ocean Line"]


def test_search_carriers_by_scac(db_session):
    carrier_svc.create_carrier(db_session, CarrierCreate(name="A", scac="RFCC"))
    db_session.commit()
    results = carrier_svc.search_carriers(db_session, "rf")
    assert len(results) == 1


def test_carrier_summary(db_session):
    carrier = make_carrier(db_session, scac="SUMC")
    dock = make_dock(db_session)
    start = datetime(2026, 3, 2, 8, 0, tzinfo=UTC)
    appt_svc.create_appointment(
        db_session,
        AppointmentCreate(
            carrier_id=carrier.id,
            dock_id=dock.id,
            scheduled_start=start,
            scheduled_end=start + timedelta(hours=1),
        ),
    )
    db_session.commit()
    summary = carrier_svc.carrier_summary(db_session, carrier.id)
    assert summary["appointment_count"] == 1
    assert summary["invoice_total_minor"] == 0


def test_count_active_carriers(db_session):
    make_carrier(db_session, scac="ACT1")
    make_carrier(db_session, scac="ACT2")
    db_session.commit()
    assert carrier_svc.count_active_carriers(db_session) == 2


def test_inventory_reverse_move(db_session):
    sku = pallet_svc.create_sku(db_session, sku="REV1")
    db_session.commit()
    loc_a = inventory_svc.create_location(db_session, code="A")
    loc_b = inventory_svc.create_location(db_session, code="B")
    db_session.commit()
    move = inventory_svc.record_move(
        db_session, sku_id=sku.id, to_location_id=loc_b.id, from_location_id=loc_a.id, quantity=10
    )
    db_session.commit()
    inventory_svc.reverse_move(db_session, move.id)
    db_session.commit()
    assert inventory_svc.on_hand(db_session, sku.id, loc_b.id) == 0
    assert inventory_svc.on_hand(db_session, sku.id, loc_a.id) == 0


def test_inventory_reverse_unknown(db_session):
    import pytest

    from berth.errors import NotFoundError

    with pytest.raises(NotFoundError):
        inventory_svc.reverse_move(db_session, 99999)


def test_location_summary(db_session):
    sku = pallet_svc.create_sku(db_session, sku="LOCSM")
    db_session.commit()
    loc = inventory_svc.create_location(db_session, code="C")
    db_session.commit()
    inventory_svc.record_move(
        db_session, sku_id=sku.id, to_location_id=loc.id, from_location_id=None, quantity=25
    )
    db_session.commit()
    summary = inventory_svc.location_summary(db_session, loc.id)
    assert str(sku.id) in summary
    assert summary[str(sku.id)] == 25


def test_move_count(db_session):
    sku = pallet_svc.create_sku(db_session, sku="CNT1")
    db_session.commit()
    loc = inventory_svc.create_location(db_session, code="D")
    db_session.commit()
    inventory_svc.record_move(
        db_session, sku_id=sku.id, to_location_id=loc.id, from_location_id=None, quantity=1
    )
    db_session.commit()
    assert inventory_svc.move_count(db_session, sku_id=sku.id) == 1


def test_receiving_discrepancy_report(db_session):
    sku = pallet_svc.create_sku(db_session, sku="DISC1")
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
    report = receiving_svc.discrepancy_report(db_session, order.id)
    assert report[0]["difference"] == -3
    assert receiving_svc.is_fully_received(db_session, order.id) is False
