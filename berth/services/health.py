"""Health and system status helpers."""

from __future__ import annotations

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from berth.models import (
    Appointment,
    Carrier,
    Dock,
    Invoice,
    Pallet,
    Sku,
    User,
    Yard,
)


def record_counts(db: Session) -> dict[str, int]:
    """Count of records per main entity type."""
    counts: dict[str, int] = {}
    for name, model in (
        ("carriers", Carrier),
        ("docks", Dock),
        ("yards", Yard),
        ("appointments", Appointment),
        ("invoices", Invoice),
        ("pallets", Pallet),
        ("skus", Sku),
        ("users", User),
    ):
        counts[name] = db.execute(select(func.count()).select_from(model)).scalar_one()
    return counts


def total_record_count(db: Session) -> int:
    """Sum of all main entity records (lightweight health metric)."""
    return sum(record_counts(db).values())


def system_status(db: Session) -> dict:
    """Return a basic system status summary for health checks."""
    return {
        "status": "ok",
        "records": record_counts(db),
    }
