"""Notification outbox service."""

from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.orm import Session

from berth.errors import NotFoundError
from berth.models import Notification
from berth.timeutil import utcnow


def enqueue(
    db: Session,
    *,
    recipient: str,
    subject: str,
    body: str,
    channel: str = "email",
    entity_type: str = "",
    entity_id: int = 0,
) -> Notification:
    note = Notification(
        recipient=recipient,
        subject=subject,
        body=body,
        channel=channel,
        entity_type=entity_type,
        entity_id=entity_id,
        status="pending",
    )
    db.add(note)
    db.flush()
    return note


def list_pending(db: Session, *, channel: str | None = None) -> list[Notification]:
    stmt = (
        select(Notification)
        .where(Notification.status == "pending")
        .order_by(Notification.created_at)
    )
    if channel is not None:
        stmt = stmt.where(Notification.channel == channel)
    return list(db.scalars(stmt))


def mark_sent(db: Session, notification_id: int) -> Notification:
    note = db.get(Notification, notification_id)
    if note is None:
        raise NotFoundError(f"Notification {notification_id} not found")
    note.status = "sent"
    note.sent_at = utcnow()
    return note


def mark_failed(db: Session, notification_id: int) -> Notification:
    note = db.get(Notification, notification_id)
    if note is None:
        raise NotFoundError(f"Notification {notification_id} not found")
    note.status = "failed"
    note.retry_count += 1
    return note


def requeue_failed(db: Session, *, max_retries: int = 3) -> int:
    """Requeue failed notifications under the retry limit."""
    failed = db.scalars(
        select(Notification).where(
            Notification.status == "failed",
            Notification.retry_count < max_retries,
        )
    ).all()
    for note in failed:
        note.status = "pending"
    return len(failed)


def stats(db: Session) -> dict[str, int]:
    rows = db.scalars(select(Notification)).all()
    counts: dict[str, int] = {}
    for row in rows:
        counts[row.status] = counts.get(row.status, 0) + 1
    return counts


def enqueue_webhook(
    db: Session, *, url: str, payload: str, entity_type: str = "", entity_id: int = 0
) -> Notification:
    """Enqueue a webhook notification (channel=webhook)."""
    return enqueue(
        db,
        recipient=url,
        subject="",
        body=payload,
        channel="webhook",
        entity_type=entity_type,
        entity_id=entity_id,
    )


def requeue_all_failed(db: Session) -> int:
    """Requeue all failed notifications regardless of retry count."""
    failed = db.scalars(select(Notification).where(Notification.status == "failed")).all()
    for note in failed:
        note.status = "pending"
    return len(failed)


def pending_for_entity(db: Session, entity_type: str, entity_id: int) -> list[Notification]:
    """List pending notifications referencing a specific entity."""
    return list(
        db.scalars(
            select(Notification).where(
                Notification.status == "pending",
                Notification.entity_type == entity_type,
                Notification.entity_id == entity_id,
            )
        )
    )


def list_all(db: Session, *, status: str | None = None) -> list[Notification]:
    """List notifications, optionally by status."""
    stmt = select(Notification).order_by(Notification.created_at)
    if status is not None:
        stmt = stmt.where(Notification.status == status)
    return list(db.scalars(stmt))


def deliver_all(db: Session) -> int:
    """Mark all pending notifications as sent; returns the number processed."""
    pending = list_pending(db)
    for note in pending:
        note.status = "sent"
        note.sent_at = utcnow()
    return len(pending)


def pending_count(db: Session) -> int:
    """Number of pending (unsent) notifications."""
    return len(list_pending(db))
