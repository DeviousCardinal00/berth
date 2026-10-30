"""Audit log, notification, and report API routes."""

from __future__ import annotations

from datetime import datetime

from fastapi import APIRouter, Depends, Response, status
from sqlalchemy.orm import Session

from berth.db import get_db
from berth.schemas.misc import AuditLogRead, NotificationCreate, NotificationRead
from berth.services import audit as audit_svc
from berth.services import notification as notification_svc
from berth.services import report as report_svc

router = APIRouter(tags=["ops"])


@router.get("/audit", response_model=list[AuditLogRead])
def list_audit(
    entity_type: str | None = None,
    entity_id: int | None = None,
    action: str | None = None,
    user_id: int | None = None,
    since: datetime | None = None,
    db: Session = Depends(get_db),
):
    return audit_svc.list_logs(
        db,
        entity_type=entity_type,
        entity_id=entity_id,
        action=action,
        user_id=user_id,
        since=since,
    )


@router.get("/notifications", response_model=list[NotificationRead])
def list_notifications(channel: str | None = None, db: Session = Depends(get_db)):
    return notification_svc.list_pending(db, channel=channel)


@router.post("/notifications", response_model=NotificationRead, status_code=status.HTTP_201_CREATED)
def enqueue_notification(data: NotificationCreate, db: Session = Depends(get_db)):
    note = notification_svc.enqueue(
        db,
        recipient=data.recipient,
        subject=data.subject,
        body=data.body,
        channel=data.channel,
        entity_type=data.entity_type,
        entity_id=data.entity_id,
    )
    db.commit()
    return note


@router.post("/notifications/{notification_id}/sent", response_model=NotificationRead)
def mark_sent(notification_id: int, db: Session = Depends(get_db)):
    note = notification_svc.mark_sent(db, notification_id)
    db.commit()
    return note


@router.post("/notifications/{notification_id}/failed", response_model=NotificationRead)
def mark_failed(notification_id: int, db: Session = Depends(get_db)):
    note = notification_svc.mark_failed(db, notification_id)
    db.commit()
    return note


@router.post("/notifications/requeue")
def requeue(db: Session = Depends(get_db)):
    count = notification_svc.requeue_failed(db)
    db.commit()
    return {"requeued": count}


@router.get("/reports/appointments-by-status")
def appointments_by_status(db: Session = Depends(get_db)):
    return report_svc.appointments_by_status(db)


@router.get("/reports/appointments-by-operation")
def appointments_by_operation(db: Session = Depends(get_db)):
    return report_svc.appointments_by_operation(db)


@router.get("/reports/invoice-totals")
def invoice_totals(db: Session = Depends(get_db)):
    return {"total": report_svc.invoice_totals(db)}


@router.get("/reports/on-site")
def on_site(db: Session = Depends(get_db)):
    return {"on_site": report_svc.on_site_count(db)}


@router.get("/reports/summary")
def summary(db: Session = Depends(get_db)):
    return {
        "receiving": report_svc.receiving_summary(db),
        "shipping": report_svc.shipping_summary(db),
        "detention": report_svc.detention_total_by_kind(db),
    }


@router.get("/reports/invoice-aging")
def invoice_aging(db: Session = Depends(get_db)):
    return report_svc.invoice_aging(db)


@router.get("/reports/volume")
def volume(db: Session = Depends(get_db)):
    return report_svc.carrier_volume_report(db)


@router.get("/reports/timeline")
def timeline(day: datetime, db: Session = Depends(get_db)):
    return report_svc.hourly_timeline(db, day)


@router.get("/reports/export/{entity}")
def export(entity: str, db: Session = Depends(get_db)):
    csv_text = report_svc.export_csv(db, entity)
    return Response(
        content=csv_text,
        media_type="text/csv",
        headers={"Content-Disposition": f'attachment; filename="{entity}.csv"'},
    )
