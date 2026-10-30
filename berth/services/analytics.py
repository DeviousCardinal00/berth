"""Cross-domain analytics and operational metrics.

Pure read-side aggregation helpers that join data across appointments,
invoices, detention, equipment, carriers, and drivers to answer dashboards and
KPI questions. These functions never mutate state and are safe to call at any
point in the request lifecycle.
"""

from __future__ import annotations

from collections import Counter
from datetime import timedelta

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from berth.models import (
    Appointment,
    AppointmentStatus,
    Carrier,
    DetentionRecord,
    Driver,
    Equipment,
    Invoice,
    InvoiceStatus,
    ReceivingOrder,
    ShippingOrder,
)
from berth.timeutil import ensure_aware, utcnow


def appointments_in_last_days(db: Session, days: int) -> int:
    since = utcnow() - timedelta(days=days)
    return db.execute(
        select(func.count()).where(Appointment.created_at >= since)
    ).scalar_one()


def cancellation_rate(db: Session, *, days: int = 30) -> float:
    since = utcnow() - timedelta(days=days)
    total = db.execute(
        select(func.count()).where(Appointment.created_at >= since)
    ).scalar_one()
    if total == 0:
        return 0.0
    cancelled = db.execute(
        select(func.count()).where(
            Appointment.created_at >= since,
            Appointment.status == AppointmentStatus.CANCELLED.value,
        )
    ).scalar_one()
    return round(cancelled / total, 4)


def on_time_percentage(db: Session, *, days: int = 30) -> float:
    since = utcnow() - timedelta(days=days)
    rows = db.execute(
        select(Appointment.status).where(Appointment.created_at >= since)
    ).scalars().all()
    completed = sum(1 for s in rows if s == AppointmentStatus.COMPLETED.value)
    total = len(rows)
    if total == 0:
        return 0.0
    return round(completed / total, 4)


def avg_detention_minutes(db: Session, *, days: int = 30) -> float:
    since = utcnow() - timedelta(days=days)
    total = db.execute(
        select(func.coalesce(func.sum(DetentionRecord.billable_minutes), 0)).where(
            DetentionRecord.created_at >= since
        )
    ).scalar_one()
    count = db.execute(
        select(func.count()).where(DetentionRecord.created_at >= since)
    ).scalar_one()
    if count == 0:
        return 0.0
    return round(total / count, 2)


def revenue_last_days(db: Session, days: int) -> int:
    since = utcnow() - timedelta(days=days)
    return db.execute(
        select(func.coalesce(func.sum(Invoice.total_minor), 0)).where(
            Invoice.issued_at >= since,
            Invoice.status != InvoiceStatus.VOID.value,
        )
    ).scalar_one()


def outstanding_receivables(db: Session) -> int:
    return db.execute(
        select(func.coalesce(func.sum(Invoice.total_minor), 0)).where(
            Invoice.status.in_([InvoiceStatus.ISSUED.value, InvoiceStatus.OVERDUE.value])
        )
    ).scalar_one()


def equipment_utilization(db: Session) -> dict[str, float]:
    """Fraction of equipment currently in_use vs total active equipment."""
    total = db.execute(select(func.count()).select_from(Equipment)).scalar_one()
    if total == 0:
        return {"in_use": 0.0, "available": 0.0}
    in_use = db.execute(
        select(func.count()).where(Equipment.status == "in_use")
    ).scalar_one()
    available = db.execute(
        select(func.count()).where(Equipment.status == "available")
    ).scalar_one()
    return {"in_use": round(in_use / total, 4), "available": round(available / total, 4)}


def active_driver_count(db: Session) -> int:
    return db.execute(
        select(func.count()).where(Driver.status == "active")
    ).scalar_one()


def volume_by_weekday(db: Session, *, days: int = 90) -> dict[str, int]:
    since = utcnow() - timedelta(days=days)
    appointments = db.scalars(
        select(Appointment).where(Appointment.created_at >= since)
    ).all()
    names = [
        "Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"
    ]
    counter: Counter = Counter()
    for a in appointments:
        weekday = ensure_aware(a.created_at).weekday()
        counter[names[weekday]] += 1
    return {day: counter[day] for day in names}


def throughput_per_hour(db: Session, *, days: int = 30) -> float:
    since = utcnow() - timedelta(days=days)
    completed = db.execute(
        select(func.count()).where(
            Appointment.completed_at >= since
        )
    ).scalar_one()
    hours = max(days * 24, 1)
    return round(completed / hours, 4)


def carrier_concentration(db: Session, *, limit: int = 3) -> dict[str, float]:
    """Share of total appointments attributed to top carriers."""
    total = db.execute(select(func.count()).select_from(Appointment)).scalar_one()
    if total == 0:
        return {}
    rows = db.execute(
        select(Carrier.name, func.count())
        .join(Appointment, Appointment.carrier_id == Carrier.id)
        .group_by(Carrier.name)
        .order_by(func.count().desc())
        .limit(limit)
    ).all()
    return {name: round(count / total, 4) for name, count in rows}


def inventory_turnover(db: Session, *, days: int = 90) -> dict[str, int]:
    """Count receiving vs shipping order lines as an inventory health signal."""
    since = utcnow() - timedelta(days=days)
    received = db.execute(
        select(func.count()).where(ReceivingOrder.created_at >= since)
    ).scalar_one()
    shipped = db.execute(
        select(func.count()).where(ShippingOrder.created_at >= since)
    ).scalar_one()
    return {"received_orders": received, "shipped_orders": shipped}


def kpi_summary(db: Session, *, days: int = 30) -> dict:
    """Aggregate a dashboard-ready KPI summary."""
    return {
        "appointments": appointments_in_last_days(db, days),
        "cancellation_rate": cancellation_rate(db, days=days),
        "on_time_percentage": on_time_percentage(db, days=days),
        "avg_detention_minutes": avg_detention_minutes(db, days=days),
        "revenue_minor": revenue_last_days(db, days),
        "outstanding_receivables_minor": outstanding_receivables(db),
        "active_drivers": active_driver_count(db),
        "equipment_utilization": equipment_utilization(db),
        "throughput_per_hour": throughput_per_hour(db, days=days),
    }


def daily_activity_series(db: Session, *, days: int = 14) -> list[dict]:
    """Appointments created per day for a trailing window (for sparklines)."""
    since = utcnow() - timedelta(days=days)
    appointments = db.scalars(
        select(Appointment).where(Appointment.created_at >= since)
    ).all()
    counter: Counter = Counter()
    for a in appointments:
        counter[ensure_aware(a.created_at).date().isoformat()] += 1
    today = utcnow().date()
    series = []
    for offset in range(days, -1, -1):
        day = today - timedelta(days=offset)
        key = day.isoformat()
        series.append({"date": key, "count": counter.get(key, 0)})
    return series


def monthly_revenue_series(db: Session, *, months: int = 6) -> list[dict]:
    """Issued invoice revenue bucketed by calendar month."""
    since = utcnow() - timedelta(days=months * 31)
    invoices = db.scalars(
        select(Invoice).where(
            Invoice.issued_at >= since,
            Invoice.status != InvoiceStatus.VOID.value,
        )
    ).all()
    totals: Counter = Counter()
    for inv in invoices:
        if inv.issued_at is None:
            continue
        month = ensure_aware(inv.issued_at).strftime("%Y-%m")
        totals[month] += inv.total_minor
    return [{"month": k, "revenue_minor": v} for k, v in sorted(totals.items())]


def detention_cost_by_carrier(db: Session, *, days: int = 30) -> dict[str, int]:
    since = utcnow() - timedelta(days=days)
    rows = db.execute(
        select(Carrier.name, func.coalesce(func.sum(DetentionRecord.amount_minor), 0))
        .join(DetentionRecord, DetentionRecord.carrier_id == Carrier.id)
        .where(DetentionRecord.created_at >= since)
        .group_by(Carrier.name)
        .order_by(func.sum(DetentionRecord.amount_minor).desc())
    ).all()
    return {name: int(amount) for name, amount in rows}
