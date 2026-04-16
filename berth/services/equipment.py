"""Equipment service: business logic for equipment tracking and movement."""

from __future__ import annotations

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from berth.errors import ConflictError, NotFoundError, ValidationError
from berth.models import AuditLog, Equipment, EquipmentMaintenance, EquipmentMovement
from berth.schemas.equipment import (
    EquipmentCreate,
    EquipmentMaintenanceCreate,
    EquipmentMovementCreate,
    EquipmentUpdate,
)
from berth.timeutil import utcnow


def list_equipment(
    db: Session,
    *,
    equipment_type: str | None = None,
    status: str | None = None,
    carrier_id: int | None = None,
) -> list[Equipment]:
    stmt = select(Equipment).order_by(Equipment.asset_number)
    if equipment_type:
        stmt = stmt.where(Equipment.equipment_type == equipment_type)
    if status:
        stmt = stmt.where(Equipment.status == status)
    if carrier_id is not None:
        stmt = stmt.where(Equipment.carrier_id == carrier_id)
    return list(db.scalars(stmt))


def get_equipment(db: Session, equipment_id: int) -> Equipment:
    equipment = db.get(Equipment, equipment_id)
    if equipment is None:
        raise NotFoundError(f"Equipment {equipment_id} not found")
    return equipment


def get_equipment_by_asset(db: Session, asset_number: str) -> Equipment | None:
    return db.scalar(
        select(Equipment).where(Equipment.asset_number == asset_number.upper())
    )


def create_equipment(
    db: Session, data: EquipmentCreate, *, user_id: int | None = None
) -> Equipment:
    if get_equipment_by_asset(db, data.asset_number) is not None:
        raise ConflictError(f"Asset {data.asset_number} already registered")
    equipment = Equipment(
        asset_number=data.asset_number.upper(),
        equipment_type=data.equipment_type,
        license_plate=data.license_plate,
        vin=data.vin,
        make=data.make,
        model=data.model,
        year=data.year,
        carrier_id=data.carrier_id,
        status=data.status,
        is_temperature_controlled=data.is_temperature_controlled,
        temperature_setpoint_c=data.temperature_setpoint_c,
        max_weight_kg=data.max_weight_kg,
        current_location=data.current_location,
        notes=data.notes,
    )
    db.add(equipment)
    db.flush()
    _audit(db, "create", "equipment", equipment.id, user_id, {"asset": equipment.asset_number})
    return equipment


def update_equipment(
    db: Session, equipment_id: int, data: EquipmentUpdate, *, user_id: int | None = None
) -> Equipment:
    equipment = get_equipment(db, equipment_id)
    changes: dict = {}
    for field in (
        "equipment_type",
        "license_plate",
        "vin",
        "make",
        "model",
        "year",
        "carrier_id",
        "status",
        "is_temperature_controlled",
        "temperature_setpoint_c",
        "max_weight_kg",
        "current_location",
        "notes",
    ):
        value = getattr(data, field)
        if value is not None:
            old = getattr(equipment, field)
            if value != old:
                setattr(equipment, field, value)
                changes[field] = {"from": old, "to": value}
    if changes:
        _audit(db, "update", "equipment", equipment.id, user_id, changes)
    return equipment


def set_equipment_status(
    db: Session, equipment_id: int, status: str, *, user_id: int | None = None
) -> Equipment:
    equipment = get_equipment(db, equipment_id)
    equipment.status = status
    _audit(db, "set_status", "equipment", equipment.id, user_id, {"status": status})
    return equipment


def record_movement(
    db: Session, data: EquipmentMovementCreate, *, user_id: int | None = None
) -> EquipmentMovement:
    equipment = get_equipment(db, data.equipment_id)
    if data.from_location == data.to_location and data.to_location:
        raise ValidationError("Source and destination locations must differ")
    movement = EquipmentMovement(
        equipment_id=equipment.id,
        from_location=data.from_location,
        to_location=data.to_location,
        moved_by=data.moved_by,
        appointment_id=data.appointment_id,
        notes=data.notes,
    )
    equipment.current_location = data.to_location
    db.add(movement)
    db.flush()
    _audit(
        db,
        "move",
        "equipment",
        equipment.id,
        user_id,
        {"from": data.from_location, "to": data.to_location},
    )
    return movement


def list_movements(db: Session, equipment_id: int) -> list[EquipmentMovement]:
    get_equipment(db, equipment_id)
    return list(
        db.scalars(
            select(EquipmentMovement)
            .where(EquipmentMovement.equipment_id == equipment_id)
            .order_by(EquipmentMovement.moved_at.desc())
        )
    )


def schedule_maintenance(
    db: Session, data: EquipmentMaintenanceCreate, *, user_id: int | None = None
) -> EquipmentMaintenance:
    equipment = get_equipment(db, data.equipment_id)
    maintenance = EquipmentMaintenance(
        equipment_id=equipment.id,
        maintenance_type=data.maintenance_type,
        description=data.description,
        scheduled_at=data.scheduled_at,
        odometer_km=data.odometer_km,
        cost_minor=data.cost_minor,
        vendor=data.vendor,
    )
    db.add(maintenance)
    db.flush()
    _audit(
        db,
        "schedule_maintenance",
        "equipment",
        equipment.id,
        user_id,
        {"type": data.maintenance_type},
    )
    return maintenance


def complete_maintenance(
    db: Session, maintenance_id: int, *, user_id: int | None = None
) -> EquipmentMaintenance:
    maintenance = db.get(EquipmentMaintenance, maintenance_id)
    if maintenance is None:
        raise NotFoundError(f"Maintenance record {maintenance_id} not found")
    maintenance.status = "completed"
    maintenance.completed_at = utcnow()
    _audit(
        db,
        "complete_maintenance",
        "equipment",
        maintenance.equipment_id,
        user_id,
        {"maintenance_id": maintenance_id},
    )
    return maintenance


def list_maintenance(db: Session, equipment_id: int) -> list[EquipmentMaintenance]:
    get_equipment(db, equipment_id)
    return list(
        db.scalars(
            select(EquipmentMaintenance)
            .where(EquipmentMaintenance.equipment_id == equipment_id)
            .order_by(EquipmentMaintenance.scheduled_at.desc())
        )
    )


def equipment_counts_by_type(db: Session) -> dict[str, int]:
    rows = db.execute(
        select(Equipment.equipment_type, func.count()).group_by(Equipment.equipment_type)
    ).all()
    return {kind: count for kind, count in rows}


def equipment_counts_by_status(db: Session) -> dict[str, int]:
    rows = db.execute(
        select(Equipment.status, func.count()).group_by(Equipment.status)
    ).all()
    return {status: count for status, count in rows}


def _audit(
    db: Session,
    action: str,
    entity_type: str,
    entity_id: int,
    user_id: int | None,
    changes: dict,
) -> None:
    log = AuditLog(
        entity_type=entity_type, entity_id=entity_id, action=action, user_id=user_id
    )
    log.set_changes(changes)
    db.add(log)
