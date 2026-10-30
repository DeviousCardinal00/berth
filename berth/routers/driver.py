"""Driver API routes."""

from __future__ import annotations

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from berth.db import get_db
from berth.schemas.driver import (
    DriverAssignmentCreate,
    DriverAssignmentRead,
    DriverCreate,
    DriverEndorsementCreate,
    DriverRead,
    DriverUpdate,
    HosLogCreate,
    HosLogRead,
)
from berth.services import driver as svc

router = APIRouter(prefix="/drivers", tags=["drivers"])


@router.get("", response_model=list[DriverRead])
def list_drivers(
    status_: str | None = Query(None, alias="status"),
    carrier_id: int | None = None,
    db: Session = Depends(get_db),
):
    return svc.list_drivers(db, status=status_, carrier_id=carrier_id)


@router.get("/counts")
def driver_counts(db: Session = Depends(get_db)):
    return svc.driver_counts_by_status(db)


@router.get("/{driver_id}", response_model=DriverRead)
def get_driver(driver_id: int, db: Session = Depends(get_db)):
    return svc.get_driver(db, driver_id)


@router.post("", response_model=DriverRead, status_code=status.HTTP_201_CREATED)
def create_driver(data: DriverCreate, db: Session = Depends(get_db)):
    driver = svc.create_driver(db, data)
    db.commit()
    return driver


@router.patch("/{driver_id}", response_model=DriverRead)
def update_driver(driver_id: int, data: DriverUpdate, db: Session = Depends(get_db)):
    driver = svc.update_driver(db, driver_id, data)
    db.commit()
    return driver


@router.post("/{driver_id}/status", response_model=DriverRead)
def set_driver_status(
    driver_id: int, status_: str = Query(..., alias="status"), db: Session = Depends(get_db)
):
    driver = svc.set_driver_status(db, driver_id, status_)
    db.commit()
    return driver


@router.post(
    "/assignments", response_model=DriverAssignmentRead, status_code=status.HTTP_201_CREATED
)
def create_assignment(data: DriverAssignmentCreate, db: Session = Depends(get_db)):
    assignment = svc.create_assignment(db, data)
    db.commit()
    return assignment


@router.get("/{driver_id}/assignments", response_model=list[DriverAssignmentRead])
def list_assignments(driver_id: int, db: Session = Depends(get_db)):
    return svc.list_assignments(db, driver_id)


@router.patch("/assignments/{assignment_id}", response_model=DriverAssignmentRead)
def update_assignment_status(
    assignment_id: int, status_: str = Query(..., alias="status"), db: Session = Depends(get_db)
):
    assignment = svc.update_assignment_status(db, assignment_id, status_)
    db.commit()
    return assignment


@router.post("/hos", response_model=HosLogRead, status_code=status.HTTP_201_CREATED)
def start_hos_log(data: HosLogCreate, db: Session = Depends(get_db)):
    log = svc.start_hos_log(db, data)
    db.commit()
    return log


@router.get("/{driver_id}/hos", response_model=list[HosLogRead])
def list_hos_logs(driver_id: int, db: Session = Depends(get_db)):
    return svc.list_hos_logs(db, driver_id)


@router.get("/{driver_id}/hos/available")
def hos_available(driver_id: int, db: Session = Depends(get_db)):
    return {"available_minutes": svc.hos_available_minutes(db, driver_id)}


@router.post("/endorsements", status_code=status.HTTP_201_CREATED)
def add_endorsement(data: DriverEndorsementCreate, db: Session = Depends(get_db)):
    endorsement = svc.add_endorsement(db, data)
    db.commit()
    return {"id": endorsement.id}
