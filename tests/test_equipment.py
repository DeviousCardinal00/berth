"""Tests for equipment domain."""

from __future__ import annotations

import pytest

from berth.errors import ConflictError, NotFoundError
from berth.schemas.equipment import (
    EquipmentCreate,
    EquipmentMaintenanceCreate,
    EquipmentMovementCreate,
    EquipmentUpdate,
)
from berth.services import equipment as svc


def test_create_equipment(db_session):
    eq = svc.create_equipment(db_session, EquipmentCreate(asset_number="TR-1001"))
    db_session.commit()
    assert eq.id is not None
    assert eq.asset_number == "TR-1001"
    assert eq.status == "available"


def test_asset_number_uppercased(db_session):
    eq = svc.create_equipment(db_session, EquipmentCreate(asset_number="tr-1002"))
    assert eq.asset_number == "TR-1002"


def test_duplicate_asset_number_conflict(db_session):
    svc.create_equipment(db_session, EquipmentCreate(asset_number="DUPEQ"))
    db_session.commit()
    with pytest.raises(ConflictError):
        svc.create_equipment(db_session, EquipmentCreate(asset_number="dupeq"))


def test_get_equipment_not_found(db_session):
    with pytest.raises(NotFoundError):
        svc.get_equipment(db_session, 9999)


def test_update_equipment(db_session):
    eq = svc.create_equipment(db_session, EquipmentCreate(asset_number="UPDQ"))
    db_session.commit()
    svc.update_equipment(db_session, eq.id, EquipmentUpdate(make="Freightliner"))
    db_session.commit()
    assert svc.get_equipment(db_session, eq.id).make == "Freightliner"


def test_set_status(db_session):
    eq = svc.create_equipment(db_session, EquipmentCreate(asset_number="STS"))
    db_session.commit()
    svc.set_equipment_status(db_session, eq.id, "out_of_service")
    db_session.commit()
    assert svc.get_equipment(db_session, eq.id).status == "out_of_service"


def test_record_movement_updates_location(db_session):
    eq = svc.create_equipment(db_session, EquipmentCreate(asset_number="MOVQ"))
    db_session.commit()
    svc.record_movement(
        db_session,
        EquipmentMovementCreate(
            equipment_id=eq.id, from_location="yard", to_location="dock_3", moved_by="ops"
        ),
    )
    db_session.commit()
    eq = svc.get_equipment(db_session, eq.id)
    assert eq.current_location == "dock_3"
    movements = svc.list_movements(db_session, eq.id)
    assert len(movements) == 1
    assert movements[0].to_location == "dock_3"


def test_record_movement_rejects_same_location(db_session):
    eq = svc.create_equipment(db_session, EquipmentCreate(asset_number="SAME"))
    db_session.commit()
    with pytest.raises(Exception):
        svc.record_movement(
            db_session,
            EquipmentMovementCreate(
                equipment_id=eq.id, from_location="a", to_location="a"
            ),
        )


def test_schedule_and_complete_maintenance(db_session):
    eq = svc.create_equipment(db_session, EquipmentCreate(asset_number="MAINT"))
    db_session.commit()
    m = svc.schedule_maintenance(
        db_session, EquipmentMaintenanceCreate(equipment_id=eq.id, maintenance_type="brake")
    )
    db_session.commit()
    assert m.status == "scheduled"
    svc.complete_maintenance(db_session, m.id)
    db_session.commit()
    from berth.models import EquipmentMaintenance

    done = db_session.get(EquipmentMaintenance, m.id)
    assert done.status == "completed"
    assert done.completed_at is not None


def test_counts(db_session):
    svc.create_equipment(db_session, EquipmentCreate(asset_number="C1", equipment_type="trailer"))
    svc.create_equipment(db_session, EquipmentCreate(asset_number="C2", equipment_type="chassis"))
    db_session.commit()
    by_type = svc.equipment_counts_by_type(db_session)
    assert by_type["trailer"] == 1
    assert by_type["chassis"] == 1
