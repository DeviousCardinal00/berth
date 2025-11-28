"""Detention and demurrage billing logic.

Detention applies when a truck holds equipment (or occupies a dock) beyond the
free time window. Demurrage applies to equipment held beyond the free days.
Both are computed as integer minor units.
"""

from __future__ import annotations

from datetime import datetime

from sqlalchemy import select
from sqlalchemy.orm import Session

from berth.errors import NotFoundError, ValidationError
from berth.models import DetentionRecord
from berth.services import appointment as appt_svc
from berth.timeutil import ensure_aware, utcnow


def compute_detention(
    db: Session,
    appointment_id: int,
    *,
    free_minutes: int,
    rate_per_minute_minor: int,
    end_at: datetime | None = None,
) -> DetentionRecord:
    appt = appt_svc.get_appointment(db, appointment_id)
    if appt.checked_in_at is None:
        raise ValidationError("Appointment has not checked in; cannot bill detention")
    if free_minutes < 0:
        raise ValidationError("free_minutes must be non-negative")
    if rate_per_minute_minor < 0:
        raise ValidationError("rate must be non-negative")
    start = ensure_aware(appt.checked_in_at)
    end = ensure_aware(end_at) if end_at is not None else utcnow()
    if end <= start:
        raise ValidationError("detention end must be after start")
    total_minutes = int((end - start).total_seconds() // 60)
    billable = max(0, total_minutes - free_minutes)
    amount = billable * rate_per_minute_minor
    record = DetentionRecord(
        appointment_id=appt.id,
        carrier_id=appt.carrier_id,
        kind="detention",
        start_at=start,
        end_at=end,
        free_minutes=free_minutes,
        billable_minutes=billable,
        rate_per_minute_minor=rate_per_minute_minor,
        amount_minor=amount,
        invoiced=False,
    )
    db.add(record)
    db.flush()
    return record


def compute_demurrage(
    db: Session,
    carrier_id: int,
    *,
    free_days: int,
    rate_per_day_minor: int,
    start_at: datetime,
    end_at: datetime | None = None,
) -> DetentionRecord:
    if free_days < 0 or rate_per_day_minor < 0:
        raise ValidationError("free_days and rate must be non-negative")
    start = ensure_aware(start_at)
    end = ensure_aware(end_at) if end_at is not None else utcnow()
    if end <= start:
        raise ValidationError("demurrage end must be after start")
    days_held = (end - start).days
    billable_days = max(0, days_held - free_days)
    amount = billable_days * rate_per_day_minor
    record = DetentionRecord(
        appointment_id=0,
        carrier_id=carrier_id,
        kind="demurrage",
        start_at=start,
        end_at=end,
        free_minutes=free_days,
        billable_minutes=billable_days,
        rate_per_minute_minor=rate_per_day_minor,
        amount_minor=amount,
        invoiced=False,
    )
    db.add(record)
    db.flush()
    return record


def list_records(
    db: Session,
    *,
    carrier_id: int | None = None,
    kind: str | None = None,
    invoiced: bool | None = None,
) -> list[DetentionRecord]:
    stmt = select(DetentionRecord).order_by(DetentionRecord.created_at)
    if carrier_id is not None:
        stmt = stmt.where(DetentionRecord.carrier_id == carrier_id)
    if kind is not None:
        stmt = stmt.where(DetentionRecord.kind == kind)
    if invoiced is not None:
        stmt = stmt.where(DetentionRecord.invoiced.is_(invoiced))
    return list(db.scalars(stmt))


def get_record(db: Session, record_id: int) -> DetentionRecord:
    record = db.get(DetentionRecord, record_id)
    if record is None:
        raise NotFoundError(f"Detention record {record_id} not found")
    return record


def mark_invoiced(db: Session, record_id: int, invoice_id: int) -> DetentionRecord:
    record = get_record(db, record_id)
    record.invoiced = True
    record.invoice_id = invoice_id
    return record


def outstanding_total_minor(db: Session, carrier_id: int | None = None) -> int:
    records = list_records(db, carrier_id=carrier_id, invoiced=False)
    return sum(r.amount_minor for r in records)


def round_to_minutes(minutes: int, increment: int = 15) -> int:
    """Round billable minutes up to the nearest increment."""
    if increment <= 0:
        raise ValidationError("increment must be positive")
    return ((minutes + increment - 1) // increment) * increment


def compute_detention_rounded(
    db: Session,
    appointment_id: int,
    *,
    free_minutes: int,
    rate_per_increment_minor: int,
    increment_minutes: int = 15,
    end_at: datetime | None = None,
) -> DetentionRecord:
    """Compute detention with billable minutes rounded up to an increment."""
    appt = appt_svc.get_appointment(db, appointment_id)
    if appt.checked_in_at is None:
        raise ValidationError("Appointment has not checked in")
    start = ensure_aware(appt.checked_in_at)
    end = ensure_aware(end_at) if end_at is not None else utcnow()
    total_minutes = int((end - start).total_seconds() // 60)
    billable = max(0, total_minutes - free_minutes)
    rounded = round_to_minutes(billable, increment_minutes)
    record = DetentionRecord(
        appointment_id=appt.id,
        carrier_id=appt.carrier_id,
        kind="detention",
        start_at=start,
        end_at=end,
        free_minutes=free_minutes,
        billable_minutes=rounded,
        rate_per_minute_minor=rate_per_increment_minor,
        amount_minor=rounded * rate_per_increment_minor,
        invoiced=False,
    )
    db.add(record)
    db.flush()
    return record


def unbilled_total_for_carrier(db: Session, carrier_id: int) -> int:
    """Total unbilled detention/demurrage amount for a carrier."""
    records = list_records(db, carrier_id=carrier_id, invoiced=False)
    return sum(r.amount_minor for r in records)


def days_held(start_at: datetime, end_at: datetime) -> int:
    """Whole days each partial day counts (ceil)."""
    start = ensure_aware(start_at)
    end = ensure_aware(end_at)
    seconds = (end - start).total_seconds()
    if seconds <= 0:
        return 0
    return int((seconds + 86399) // 86400)


def compute_demurrage_daily(
    db: Session,
    carrier_id: int,
    *,
    free_days: int,
    rate_per_day_minor: int,
    start_at: datetime,
    end_at: datetime | None = None,
) -> DetentionRecord:
    """Compute demurrage with days held rounded up to whole days."""
    start = ensure_aware(start_at)
    end = ensure_aware(end_at) if end_at is not None else utcnow()
    held = days_held(start, end)
    billable = max(0, held - free_days)
    record = DetentionRecord(
        appointment_id=0,
        carrier_id=carrier_id,
        kind="demurrage",
        start_at=start,
        end_at=end,
        free_minutes=free_days,
        billable_minutes=billable,
        rate_per_minute_minor=rate_per_day_minor,
        amount_minor=billable * rate_per_day_minor,
        invoiced=False,
    )
    db.add(record)
    db.flush()
    return record


def invoiced_amount(db: Session, *, carrier_id: int | None = None) -> int:
    """Total value of detention/demurrage already invoiced."""
    records = list_records(db, carrier_id=carrier_id, invoiced=True)
    return sum(r.amount_minor for r in records)
