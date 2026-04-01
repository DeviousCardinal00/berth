"""Audit log querying and recording."""

from __future__ import annotations

from datetime import datetime

from sqlalchemy import select
from sqlalchemy.orm import Session

from berth.models import AuditLog
from berth.timeutil import ensure_aware


def record(
    db: Session, *, action: str, entity_type: str, entity_id: int,
    user_id: int | None = None, changes: dict | None = None,
) -> AuditLog:
    log = AuditLog(
        action=action, entity_type=entity_type, entity_id=entity_id, user_id=user_id
    )
    if changes:
        log.set_changes(changes)
    db.add(log)
    db.flush()
    return log


def list_logs(
    db: Session,
    *,
    entity_type: str | None = None,
    entity_id: int | None = None,
    action: str | None = None,
    user_id: int | None = None,
    since: datetime | None = None,
) -> list[AuditLog]:
    stmt = select(AuditLog).order_by(AuditLog.created_at.desc())
    if entity_type is not None:
        stmt = stmt.where(AuditLog.entity_type == entity_type)
    if entity_id is not None:
        stmt = stmt.where(AuditLog.entity_id == entity_id)
    if action is not None:
        stmt = stmt.where(AuditLog.action == action)
    if user_id is not None:
        stmt = stmt.where(AuditLog.user_id == user_id)
    if since is not None:
        stmt = stmt.where(AuditLog.created_at >= ensure_aware(since))
    return list(db.scalars(stmt))


def entity_history(db: Session, entity_type: str, entity_id: int) -> list[AuditLog]:
    return list_logs(db, entity_type=entity_type, entity_id=entity_id)


def recent(db: Session, *, limit: int = 50) -> list[AuditLog]:
    """Most recent audit entries, newest first."""
    stmt = select(AuditLog).order_by(AuditLog.created_at.desc()).limit(limit)
    return list(db.scalars(stmt))


def actions_summary(db: Session) -> dict[str, int]:
    """Count audit entries by action type."""
    from sqlalchemy import func

    rows = db.execute(
        select(AuditLog.action, func.count()).group_by(AuditLog.action)
    ).all()
    return {action: count for action, count in rows}
