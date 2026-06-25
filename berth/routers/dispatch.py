"""Dispatch API routes."""

from __future__ import annotations

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from berth.db import get_db
from berth.schemas.dispatch import (
    DispatchPlanCreate,
    DispatchPlanRead,
    DispatchPlanUpdate,
    LoadStopCreate,
    LoadStopRead,
)
from berth.services import dispatch as svc

router = APIRouter(prefix="/dispatch", tags=["dispatch"])


@router.get("", response_model=list[DispatchPlanRead])
def list_plans(
    status_: str | None = Query(None, alias="status"),
    db: Session = Depends(get_db),
):
    return svc.list_plans(db, status=status_)


@router.get("/counts")
def plan_counts(db: Session = Depends(get_db)):
    return {"by_status": svc.plan_counts_by_status(db)}


@router.get("/distance")
def plan_distance(db: Session = Depends(get_db)):
    return {"total_distance_km": svc.total_planned_distance(db)}


@router.get("/{plan_id}", response_model=DispatchPlanRead)
def get_plan(plan_id: int, db: Session = Depends(get_db)):
    return svc.get_plan(db, plan_id)


@router.post("", response_model=DispatchPlanRead, status_code=status.HTTP_201_CREATED)
def create_plan(data: DispatchPlanCreate, db: Session = Depends(get_db)):
    plan = svc.create_plan(db, data)
    db.commit()
    return plan


@router.patch("/{plan_id}", response_model=DispatchPlanRead)
def update_plan(plan_id: int, data: DispatchPlanUpdate, db: Session = Depends(get_db)):
    plan = svc.update_plan(db, plan_id, data)
    db.commit()
    return plan


@router.post("/{plan_id}/status", response_model=DispatchPlanRead)
def update_plan_status(
    plan_id: int, status_: str = Query(..., alias="status"), db: Session = Depends(get_db)
):
    plan = svc.update_plan_status(db, plan_id, status_)
    db.commit()
    return plan


@router.post("/{plan_id}/stops", response_model=LoadStopRead, status_code=status.HTTP_201_CREATED)
def add_stop(plan_id: int, data: LoadStopCreate, db: Session = Depends(get_db)):
    stop = svc.add_stop(db, plan_id, data)
    db.commit()
    return stop


@router.get("/{plan_id}/stops", response_model=list[LoadStopRead])
def list_stops(plan_id: int, db: Session = Depends(get_db)):
    plan = svc.get_plan(db, plan_id)
    return plan.stops


@router.post("/stops/{stop_id}/complete", response_model=LoadStopRead)
def complete_stop(stop_id: int, db: Session = Depends(get_db)):
    stop = svc.complete_stop(db, stop_id)
    db.commit()
    return stop
