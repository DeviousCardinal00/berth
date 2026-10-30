"""Equipment API routes."""

from __future__ import annotations

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from berth.db import get_db
from berth.schemas.equipment import (
    EquipmentCreate,
    EquipmentMaintenanceCreate,
    EquipmentMaintenanceRead,
    EquipmentMovementCreate,
    EquipmentMovementRead,
    EquipmentRead,
    EquipmentUpdate,
)
from berth.services import equipment as svc

router = APIRouter(prefix="/equipment", tags=["equipment"])


@router.get("", response_model=list[EquipmentRead])
def list_equipment(
    equipment_type: str | None = None,
    status_: str | None = Query(None, alias="status"),
    carrier_id: int | None = None,
    db: Session = Depends(get_db),
):
    return svc.list_equipment(
        db, equipment_type=equipment_type, status=status_, carrier_id=carrier_id
    )


@router.get("/counts")
def equipment_counts(db: Session = Depends(get_db)):
    return {
        "by_type": svc.equipment_counts_by_type(db),
        "by_status": svc.equipment_counts_by_status(db),
    }


@router.get("/{equipment_id}", response_model=EquipmentRead)
def get_equipment(equipment_id: int, db: Session = Depends(get_db)):
    return svc.get_equipment(db, equipment_id)


@router.post("", response_model=EquipmentRead, status_code=status.HTTP_201_CREATED)
def create_equipment(data: EquipmentCreate, db: Session = Depends(get_db)):
    equipment = svc.create_equipment(db, data)
    db.commit()
    return equipment


@router.patch("/{equipment_id}", response_model=EquipmentRead)
def update_equipment(equipment_id: int, data: EquipmentUpdate, db: Session = Depends(get_db)):
    equipment = svc.update_equipment(db, equipment_id, data)
    db.commit()
    return equipment


@router.post("/{equipment_id}/status", response_model=EquipmentRead)
def set_equipment_status(
    equipment_id: int, status_: str = Query(..., alias="status"), db: Session = Depends(get_db)
):
    equipment = svc.set_equipment_status(db, equipment_id, status_)
    db.commit()
    return equipment


@router.post(
    "/movements", response_model=EquipmentMovementRead, status_code=status.HTTP_201_CREATED
)
def record_movement(data: EquipmentMovementCreate, db: Session = Depends(get_db)):
    movement = svc.record_movement(db, data)
    db.commit()
    return movement


@router.get("/{equipment_id}/movements", response_model=list[EquipmentMovementRead])
def list_movements(equipment_id: int, db: Session = Depends(get_db)):
    return svc.list_movements(db, equipment_id)


@router.post(
    "/maintenance", response_model=EquipmentMaintenanceRead, status_code=status.HTTP_201_CREATED
)
def schedule_maintenance(data: EquipmentMaintenanceCreate, db: Session = Depends(get_db)):
    maintenance = svc.schedule_maintenance(db, data)
    db.commit()
    return maintenance


@router.get("/{equipment_id}/maintenance", response_model=list[EquipmentMaintenanceRead])
def list_maintenance(equipment_id: int, db: Session = Depends(get_db)):
    return svc.list_maintenance(db, equipment_id)


@router.post("/maintenance/{maintenance_id}/complete", response_model=EquipmentMaintenanceRead)
def complete_maintenance(maintenance_id: int, db: Session = Depends(get_db)):
    maintenance = svc.complete_maintenance(db, maintenance_id)
    db.commit()
    return maintenance
