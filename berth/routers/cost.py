"""Cost API routes."""

from __future__ import annotations

from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from berth.db import get_db
from berth.schemas.cost import (
    CostCenterCreate,
    CostCenterRead,
    CostCenterUpdate,
    CostEntryCreate,
    CostEntryRead,
)
from berth.services import cost as svc

router = APIRouter(prefix="/cost", tags=["cost"])


@router.get("/centers", response_model=list[CostCenterRead])
def list_centers(
    active_only: bool = False,
    db: Session = Depends(get_db),
):
    return svc.list_centers(db, active_only=active_only)


@router.get("/centers/{center_id}", response_model=CostCenterRead)
def get_center(center_id: int, db: Session = Depends(get_db)):
    return svc.get_center(db, center_id)


@router.post("/centers", response_model=CostCenterRead, status_code=status.HTTP_201_CREATED)
def create_center(data: CostCenterCreate, db: Session = Depends(get_db)):
    center = svc.create_center(db, data)
    db.commit()
    return center


@router.patch("/centers/{center_id}", response_model=CostCenterRead)
def update_center(center_id: int, data: CostCenterUpdate, db: Session = Depends(get_db)):
    center = svc.update_center(db, center_id, data)
    db.commit()
    return center


@router.post("/centers/{center_id}/activate", response_model=CostCenterRead)
def activate_center(center_id: int, db: Session = Depends(get_db)):
    center = svc.set_center_active(db, center_id, True)
    db.commit()
    return center


@router.post("/centers/{center_id}/deactivate", response_model=CostCenterRead)
def deactivate_center(center_id: int, db: Session = Depends(get_db)):
    center = svc.set_center_active(db, center_id, False)
    db.commit()
    return center


@router.get("/centers/{center_id}/entries", response_model=list[CostEntryRead])
def list_entries(center_id: int, db: Session = Depends(get_db)):
    return svc.list_entries(db, center_id)


@router.post("/entries", response_model=CostEntryRead, status_code=status.HTTP_201_CREATED)
def add_entry(data: CostEntryCreate, db: Session = Depends(get_db)):
    entry = svc.add_entry(db, data)
    db.commit()
    return entry


@router.post("/entries/{entry_id}/post", response_model=CostEntryRead)
def post_entry(entry_id: int, db: Session = Depends(get_db)):
    entry = svc.post_entry(db, entry_id)
    db.commit()
    return entry


@router.post("/centers/{center_id}/post-all")
def post_all(center_id: int, db: Session = Depends(get_db)):
    count = svc.post_all(db, center_id)
    db.commit()
    return {"posted": count}


@router.get("/totals")
def center_totals(db: Session = Depends(get_db)):
    return svc.center_totals(db)


@router.get("/unposted-count")
def unposted_count(db: Session = Depends(get_db)):
    return {"unposted": svc.unposted_entries(db)}
