"""Billing API routes."""

from __future__ import annotations

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from berth.db import get_db
from berth.schemas.billing import (
    AccessorialChargeCreate,
    AccessorialChargeRead,
    BillingRuleCreate,
    BillingRuleRead,
    BillingRuleUpdate,
)
from berth.services import billing as svc

router = APIRouter(prefix="/billing", tags=["billing"])


@router.get("/rules", response_model=list[BillingRuleRead])
def list_rules(active_only: bool = False, db: Session = Depends(get_db)):
    return svc.list_rules(db, active_only=active_only)


@router.get("/rules/counts")
def rule_counts(db: Session = Depends(get_db)):
    return {"by_type": svc.rule_counts_by_type(db)}


@router.get("/charges/totals")
def charge_totals(db: Session = Depends(get_db)):
    return {"total_uninvoiced_minor": svc.total_uninvoiced_charges(db)}


@router.get("/rules/{rule_id}", response_model=BillingRuleRead)
def get_rule(rule_id: int, db: Session = Depends(get_db)):
    return svc.get_rule(db, rule_id)


@router.post("/rules", response_model=BillingRuleRead, status_code=status.HTTP_201_CREATED)
def create_rule(data: BillingRuleCreate, db: Session = Depends(get_db)):
    rule = svc.create_rule(db, data)
    db.commit()
    return rule


@router.patch("/rules/{rule_id}", response_model=BillingRuleRead)
def update_rule(rule_id: int, data: BillingRuleUpdate, db: Session = Depends(get_db)):
    rule = svc.update_rule(db, rule_id, data)
    db.commit()
    return rule


@router.post("/rules/{rule_id}/activate", response_model=BillingRuleRead)
def activate_rule(
    rule_id: int,
    active: bool = Query(True),
    db: Session = Depends(get_db),
):
    rule = svc.set_rule_active(db, rule_id, active)
    db.commit()
    return rule


@router.get("/charges", response_model=list[AccessorialChargeRead])
def list_charges(appointment_id: int | None = None, db: Session = Depends(get_db)):
    return svc.list_charges(db, appointment_id=appointment_id)


@router.get("/charges/{charge_id}", response_model=AccessorialChargeRead)
def get_charge(charge_id: int, db: Session = Depends(get_db)):
    return svc.get_charge(db, charge_id)


@router.post(
    "/charges", response_model=AccessorialChargeRead, status_code=status.HTTP_201_CREATED
)
def create_charge(data: AccessorialChargeCreate, db: Session = Depends(get_db)):
    charge = svc.create_charge(db, data)
    db.commit()
    return charge


@router.post("/charges/{charge_id}/invoice", response_model=AccessorialChargeRead)
def mark_invoiced(charge_id: int, db: Session = Depends(get_db)):
    charge = svc.mark_invoiced(db, charge_id)
    db.commit()
    return charge
