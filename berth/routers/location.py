"""Location API routes."""

from __future__ import annotations

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from berth.db import get_db
from berth.schemas.location import (
    FacilityCreate,
    FacilityRead,
    FacilityUpdate,
    StagingLocationCreate,
    StagingLocationRead,
    WarehouseZoneCreate,
    WarehouseZoneRead,
)
from berth.services import location as svc

router = APIRouter(prefix="/locations", tags=["locations"])


@router.get("/facilities", response_model=list[FacilityRead])
def list_facilities(
    active: bool | None = None, db: Session = Depends(get_db)
):
    return svc.list_facilities(db, active=active)


@router.get("/facilities/counts")
def facility_counts(db: Session = Depends(get_db)):
    return {"by_facility": svc.facility_counts(db)}


@router.get("/facilities/{facility_id}", response_model=FacilityRead)
def get_facility(facility_id: int, db: Session = Depends(get_db)):
    return svc.get_facility(db, facility_id)


@router.get("/facilities/{facility_id}/capacity")
def facility_capacity(facility_id: int, db: Session = Depends(get_db)):
    return {"available_staging_capacity": svc.available_staging_capacity(db, facility_id)}


@router.post(
    "/facilities", response_model=FacilityRead, status_code=status.HTTP_201_CREATED
)
def create_facility(data: FacilityCreate, db: Session = Depends(get_db)):
    facility = svc.create_facility(db, data)
    db.commit()
    return facility


@router.patch("/facilities/{facility_id}", response_model=FacilityRead)
def update_facility(
    facility_id: int, data: FacilityUpdate, db: Session = Depends(get_db)
):
    facility = svc.update_facility(db, facility_id, data)
    db.commit()
    return facility


@router.post("/facilities/{facility_id}/active", response_model=FacilityRead)
def set_facility_active(
    facility_id: int,
    active: bool = Query(...),
    db: Session = Depends(get_db),
):
    facility = svc.set_facility_active(db, facility_id, active)
    db.commit()
    return facility


@router.get("/zones", response_model=list[WarehouseZoneRead])
def list_zones(
    facility_id: int = Query(...), db: Session = Depends(get_db)
):
    return svc.list_zones(db, facility_id)


@router.post(
    "/zones", response_model=WarehouseZoneRead, status_code=status.HTTP_201_CREATED
)
def create_zone(data: WarehouseZoneCreate, db: Session = Depends(get_db)):
    zone = svc.create_zone(db, data)
    db.commit()
    return zone


@router.get("/zones/{zone_id}", response_model=WarehouseZoneRead)
def get_zone(zone_id: int, db: Session = Depends(get_db)):
    return svc.get_zone(db, zone_id)


@router.get("/staging", response_model=list[StagingLocationRead])
def list_staging(
    zone_id: int = Query(...), db: Session = Depends(get_db)
):
    return svc.list_staging_locations(db, zone_id)


@router.post(
    "/staging",
    response_model=StagingLocationRead,
    status_code=status.HTTP_201_CREATED,
)
def create_staging(data: StagingLocationCreate, db: Session = Depends(get_db)):
    location = svc.create_staging_location(db, data)
    db.commit()
    return location


@router.post(
    "/staging/{location_id}/occupied", response_model=StagingLocationRead
)
def set_staging_occupied(
    location_id: int,
    occupied: bool = Query(...),
    db: Session = Depends(get_db),
):
    location = svc.set_staging_occupied(db, location_id, occupied)
    db.commit()
    return location
