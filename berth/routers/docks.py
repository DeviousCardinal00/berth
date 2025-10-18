"""Dock API routes."""

from __future__ import annotations

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from berth.db import get_db
from berth.schemas.dock import (
    DockAssignmentRuleCreate,
    DockAssignmentRuleRead,
    DockCreate,
    DockRead,
    DockUpdate,
)
from berth.services import dock as svc

router = APIRouter(prefix="/docks", tags=["docks"])


@router.get("", response_model=list[DockRead])
def list_docks(active_only: bool = Query(False), db: Session = Depends(get_db)):
    return svc.list_docks(db, active_only=active_only)


@router.get("/{dock_id}", response_model=DockRead)
def get_dock(dock_id: int, db: Session = Depends(get_db)):
    return svc.get_dock(db, dock_id)


@router.post("", response_model=DockRead, status_code=status.HTTP_201_CREATED)
def create_dock(data: DockCreate, db: Session = Depends(get_db)):
    dock = svc.create_dock(db, data)
    db.commit()
    return dock


@router.patch("/{dock_id}", response_model=DockRead)
def update_dock(dock_id: int, data: DockUpdate, db: Session = Depends(get_db)):
    dock = svc.update_dock(db, dock_id, data)
    db.commit()
    return dock


@router.delete("/{dock_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_dock(dock_id: int, db: Session = Depends(get_db)):
    svc.delete_dock(db, dock_id)
    db.commit()
    return None


@router.post("/rules", response_model=DockAssignmentRuleRead, status_code=status.HTTP_201_CREATED)
def add_rule(data: DockAssignmentRuleCreate, db: Session = Depends(get_db)):
    rule = svc.add_assignment_rule(db, data)
    db.commit()
    return rule


@router.get("/rules", response_model=list[DockAssignmentRuleRead])
def list_rules(dock_id: int | None = None, db: Session = Depends(get_db)):
    return svc.list_assignment_rules(db, dock_id=dock_id)


@router.delete("/rules/{rule_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_rule(rule_id: int, db: Session = Depends(get_db)):
    svc.delete_assignment_rule(db, rule_id)
    db.commit()
    return None
