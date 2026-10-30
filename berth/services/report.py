"""Reports and CSV exports."""

from __future__ import annotations

import csv
import io
from collections import Counter
from datetime import datetime, timedelta

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from berth.models import (
    Appointment,
    AppointmentStatus,
    Carrier,
    DetentionRecord,
    Invoice,
    InvoiceStatus,
    ReceivingOrder,
    ShippingOrder,
)
from berth.timeutil import ensure_aware, utcnow


def appointments_by_status(db: Session) -> dict[str, int]:
    rows = db.execute(select(Appointment.status, func.count()).group_by(Appointment.status)).all()
    return {status: count for status, count in rows}


def appointments_by_operation(db: Session) -> dict[str, int]:
    rows = db.execute(
        select(Appointment.operation, func.count()).group_by(Appointment.operation)
    ).all()
    return {op: count for op, count in rows}


def appointments_per_carrier(db: Session) -> dict[str, int]:
    rows = db.execute(
        select(Carrier.name, func.count())
        .join(Appointment, Appointment.carrier_id == Carrier.id)
        .group_by(Carrier.name)
    ).all()
    return {name: count for name, count in rows}


def invoice_totals(db: Session, *, status: str | None = None) -> int:
    stmt = select(func.coalesce(func.sum(Invoice.total_minor), 0))
    if status is not None:
        stmt = stmt.where(Invoice.status == status)
    return db.execute(stmt).scalar_one()


def detention_total_by_kind(db: Session) -> dict[str, int]:
    rows = db.execute(
        select(DetentionRecord.kind, func.sum(DetentionRecord.amount_minor)).group_by(
            DetentionRecord.kind
        )
    ).all()
    return {kind: int(total or 0) for kind, total in rows}


def on_site_count(db: Session) -> int:
    return db.execute(
        select(func.count()).where(
            Appointment.status.in_(
                [AppointmentStatus.CHECKED_IN.value, AppointmentStatus.AT_DOCK.value]
            )
        )
    ).scalar_one()


def daily_appointment_counts(db: Session, since: datetime) -> list[tuple[str, int]]:
    threshold = ensure_aware(since)
    appointments = db.scalars(
        select(Appointment).where(Appointment.scheduled_start >= threshold)
    ).all()
    counter: Counter = Counter()
    for a in appointments:
        counter[a.scheduled_start.date().isoformat()] += 1
    return sorted(counter.items())


def receiving_summary(db: Session) -> dict[str, int]:
    total = db.execute(select(func.count()).select_from(ReceivingOrder)).scalar_one()
    received = db.execute(
        select(func.count()).where(ReceivingOrder.status == "received")
    ).scalar_one()
    return {"total": total, "received": received}


def shipping_summary(db: Session) -> dict[str, int]:
    total = db.execute(select(func.count()).select_from(ShippingOrder)).scalar_one()
    shipped = db.execute(select(func.count()).where(ShippingOrder.status == "shipped")).scalar_one()
    return {"total": total, "shipped": shipped}


def export_appointments_csv(db: Session) -> str:
    """Export all appointments as CSV text."""
    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(
        [
            "id",
            "carrier_id",
            "operation",
            "dock_id",
            "status",
            "scheduled_start",
            "scheduled_end",
            "trailer_number",
        ]
    )
    appointments = db.scalars(select(Appointment).order_by(Appointment.scheduled_start)).all()
    for a in appointments:
        writer.writerow(
            [
                a.id,
                a.carrier_id,
                a.operation,
                a.dock_id,
                a.status,
                a.scheduled_start.isoformat(),
                a.scheduled_end.isoformat(),
                a.trailer_number,
            ]
        )
    return output.getvalue()


def export_invoices_csv(db: Session) -> str:
    """Export all invoices as CSV text."""
    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(
        ["invoice_number", "carrier_id", "status", "subtotal_minor", "tax_minor", "total_minor"]
    )
    invoices = db.scalars(select(Invoice).order_by(Invoice.created_at)).all()
    for inv in invoices:
        writer.writerow(
            [
                inv.invoice_number,
                inv.carrier_id,
                inv.status,
                inv.subtotal_minor,
                inv.tax_minor,
                inv.total_minor,
            ]
        )
    return output.getvalue()


def export_csv(db: Session, entity: str) -> str:
    """Dispatch CSV export by entity name."""
    exporters = {
        "appointments": export_appointments_csv,
        "invoices": export_invoices_csv,
        "carriers": export_carriers_csv,
        "detention": export_detention_csv,
        "skus": export_skus_csv,
    }
    exporter = exporters.get(entity)
    if exporter is None:
        from berth.errors import ValidationError

        raise ValidationError(f"Unknown export entity {entity}")
    return exporter(db)


def utilization_report(db: Session, since: datetime) -> dict[str, int]:
    """Count appointments in each status since a given time."""
    threshold = ensure_aware(since)
    statuses = db.execute(
        select(Appointment.status, func.count())
        .where(Appointment.created_at >= threshold)
        .group_by(Appointment.status)
    ).all()
    return {s: c for s, c in statuses}


def revenue_by_carrier(db: Session) -> dict[str, int]:
    rows = db.execute(
        select(Carrier.name, func.coalesce(func.sum(Invoice.total_minor), 0))
        .join(Invoice, Invoice.carrier_id == Carrier.id)
        .group_by(Carrier.name)
    ).all()
    return {name: int(total) for name, total in rows}


def invoice_aging(db: Session) -> dict[str, int]:
    """Bucket issued invoices by days outstanding."""
    now = utcnow()
    buckets = {"current": 0, "1_30": 0, "31_60": 0, "61_90": 0, "over_90": 0}
    invoices = db.scalars(
        select(Invoice).where(
            Invoice.status.in_([InvoiceStatus.ISSUED.value, InvoiceStatus.OVERDUE.value])
        )
    ).all()
    for inv in invoices:
        if inv.due_at is None:
            buckets["current"] += inv.total_minor
            continue
        days = (now - ensure_aware(inv.due_at)).days
        if days <= 0:
            buckets["current"] += inv.total_minor
        elif days <= 30:
            buckets["1_30"] += inv.total_minor
        elif days <= 60:
            buckets["31_60"] += inv.total_minor
        elif days <= 90:
            buckets["61_90"] += inv.total_minor
        else:
            buckets["over_90"] += inv.total_minor
    return buckets


def export_carriers_csv(db: Session) -> str:
    """Export all carriers as CSV text."""
    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(["id", "name", "scac", "active", "contact_email"])
    for c in db.scalars(select(Carrier).order_by(Carrier.name)):
        writer.writerow([c.id, c.name, c.scac, c.active, c.contact_email])
    return output.getvalue()


def export_detention_csv(db: Session) -> str:
    """Export all detention/demurrage records as CSV text."""
    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(
        [
            "id",
            "appointment_id",
            "carrier_id",
            "kind",
            "billable_minutes",
            "amount_minor",
            "invoiced",
        ]
    )
    for r in db.scalars(select(DetentionRecord).order_by(DetentionRecord.created_at)):
        writer.writerow(
            [
                r.id,
                r.appointment_id,
                r.carrier_id,
                r.kind,
                r.billable_minutes,
                r.amount_minor,
                r.invoiced,
            ]
        )
    return output.getvalue()


def export_skus_csv(db: Session) -> str:
    """Export all SKUs as CSV text."""
    from berth.models import Sku

    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(["id", "sku", "description", "unit_of_measure", "weight_kg"])
    for s in db.scalars(select(Sku).order_by(Sku.sku)):
        writer.writerow([s.id, s.sku, s.description, s.unit_of_measure, s.weight_kg])
    return output.getvalue()


def carrier_appointment_count(db: Session, carrier_id: int) -> int:
    """Total appointments for a carrier."""
    return db.execute(select(func.count()).where(Appointment.carrier_id == carrier_id)).scalar_one()


def carrier_volume_report(db: Session) -> dict[str, int]:
    """Count appointments per carrier."""
    rows = db.execute(
        select(Carrier.name, func.count())
        .join(Appointment, Appointment.carrier_id == Carrier.id)
        .group_by(Carrier.name)
    ).all()
    return {name: count for name, count in rows}


def hourly_timeline(db: Session, day: datetime) -> dict[str, int]:
    """Appointment counts per hour of the given day (in UTC)."""
    day_date = ensure_aware(day).date()
    start = ensure_aware(datetime.combine(day_date, datetime.min.time()))
    end = start + timedelta(days=1)
    appointments = db.scalars(
        select(Appointment).where(
            Appointment.scheduled_start >= start,
            Appointment.scheduled_start < end,
        )
    ).all()
    timeline: dict[str, int] = {f"{h:02d}:00": 0 for h in range(24)}
    for a in appointments:
        hour = ensure_aware(a.scheduled_start).hour
        timeline[f"{hour:02d}:00"] += 1
    return timeline


def top_carriers_by_appointments(db: Session, *, limit: int = 5) -> list[tuple[str, int]]:
    """Carriers with the most appointments, descending."""
    volume = carrier_volume_report(db)
    ranked = sorted(volume.items(), key=lambda kv: kv[1], reverse=True)
    return ranked[:limit]


def now() -> datetime:
    return utcnow()
