"""Billing service: business logic for billing rules and accessorial charges."""

from __future__ import annotations

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from berth.errors import ConflictError, NotFoundError
from berth.models.audit import AuditLog
from berth.models.billing import AccessorialCharge, BillingRule
from berth.schemas.billing import (
    AccessorialChargeCreate,
    BillingRuleCreate,
    BillingRuleUpdate,
)


def list_rules(db: Session, *, active_only: bool = False) -> list[BillingRule]:
    stmt = select(BillingRule).order_by(BillingRule.name)
    if active_only:
        stmt = stmt.where(BillingRule.active.is_(True))
    return list(db.scalars(stmt))


def get_rule(db: Session, rule_id: int) -> BillingRule:
    rule = db.get(BillingRule, rule_id)
    if rule is None:
        raise NotFoundError(f"Billing rule {rule_id} not found")
    return rule


def create_rule(
    db: Session, data: BillingRuleCreate, *, user_id: int | None = None
) -> BillingRule:
    rule = BillingRule(
        name=data.name,
        rule_type=data.rule_type,
        carrier_id=data.carrier_id,
        sku_id=data.sku_id,
        dock_id=data.dock_id,
        applies_to=data.applies_to,
        unit=data.unit,
        rate_minor=data.rate_minor,
        minimum_charge_minor=data.minimum_charge_minor,
        effective_from=data.effective_from,
        effective_to=data.effective_to,
        active=data.active,
    )
    db.add(rule)
    db.flush()
    _audit(db, "create", "billing_rule", rule.id, user_id, {"name": rule.name})
    return rule


def update_rule(
    db: Session, rule_id: int, data: BillingRuleUpdate, *, user_id: int | None = None
) -> BillingRule:
    rule = get_rule(db, rule_id)
    changes: dict = {}
    for field in (
        "name",
        "rule_type",
        "carrier_id",
        "sku_id",
        "dock_id",
        "applies_to",
        "unit",
        "rate_minor",
        "minimum_charge_minor",
        "effective_from",
        "effective_to",
    ):
        value = getattr(data, field)
        if value is not None:
            old = getattr(rule, field)
            if value != old:
                setattr(rule, field, value)
                changes[field] = {"from": old, "to": value}
    if changes:
        _audit(db, "update", "billing_rule", rule.id, user_id, changes)
    return rule


def set_rule_active(
    db: Session, rule_id: int, active: bool, *, user_id: int | None = None
) -> BillingRule:
    rule = get_rule(db, rule_id)
    if rule.active != active:
        rule.active = active
        _audit(db, "set_active", "billing_rule", rule.id, user_id, {"active": active})
    return rule


def list_charges(
    db: Session, appointment_id: int | None = None
) -> list[AccessorialCharge]:
    stmt = select(AccessorialCharge).order_by(AccessorialCharge.created_at.desc())
    if appointment_id is not None:
        stmt = stmt.where(AccessorialCharge.appointment_id == appointment_id)
    return list(db.scalars(stmt))


def get_charge(db: Session, charge_id: int) -> AccessorialCharge:
    charge = db.get(AccessorialCharge, charge_id)
    if charge is None:
        raise NotFoundError(f"Accessorial charge {charge_id} not found")
    return charge


def create_charge(
    db: Session, data: AccessorialChargeCreate, *, user_id: int | None = None
) -> AccessorialCharge:
    amount = data.quantity * data.unit_price_minor
    charge = AccessorialCharge(
        appointment_id=data.appointment_id,
        carrier_id=data.carrier_id,
        code=data.code,
        description=data.description,
        quantity=data.quantity,
        unit_price_minor=data.unit_price_minor,
        amount_minor=amount,
    )
    db.add(charge)
    db.flush()
    _audit(
        db,
        "create",
        "accessorial_charge",
        charge.id,
        user_id,
        {"code": charge.code, "amount_minor": amount},
    )
    return charge


def mark_invoiced(
    db: Session, charge_id: int, *, user_id: int | None = None
) -> AccessorialCharge:
    charge = get_charge(db, charge_id)
    if charge.invoiced:
        raise ConflictError(f"Accessorial charge {charge_id} already invoiced")
    charge.invoiced = True
    _audit(db, "mark_invoiced", "accessorial_charge", charge.id, user_id, {})
    return charge


def rule_counts_by_type(db: Session) -> dict[str, int]:
    rows = db.execute(
        select(BillingRule.rule_type, func.count()).group_by(BillingRule.rule_type)
    ).all()
    return {kind: count for kind, count in rows}


def total_uninvoiced_charges(db: Session) -> int:
    total = db.scalar(
        select(func.coalesce(func.sum(AccessorialCharge.amount_minor), 0)).where(
            AccessorialCharge.invoiced.is_(False)
        )
    )
    return int(total or 0)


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
