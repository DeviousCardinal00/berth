"""API key issuance and validation."""

from __future__ import annotations

import hashlib
import secrets
from datetime import datetime

from sqlalchemy import select
from sqlalchemy.orm import Session

from berth.errors import NotFoundError
from berth.models import APIKey
from berth.timeutil import utcnow


def generate_api_key() -> tuple[str, str, str]:
    """Return (raw_key, prefix, hash). Only the hash is stored."""
    raw = f"berth_{secrets.token_urlsafe(32)}"
    prefix = raw[:12]
    digest = hashlib.sha256(raw.encode()).hexdigest()
    return raw, prefix, digest


def list_keys(db: Session, *, user_id: int | None = None) -> list[APIKey]:
    stmt = select(APIKey).order_by(APIKey.created_at)
    if user_id is not None:
        stmt = stmt.where(APIKey.user_id == user_id)
    return list(db.scalars(stmt))


def get_key(db: Session, key_id: int) -> APIKey:
    key = db.get(APIKey, key_id)
    if key is None:
        raise NotFoundError(f"API key {key_id} not found")
    return key


def create_key(
    db: Session,
    *,
    user_id: int | None = None,
    label: str = "",
    expires_at: datetime | None = None,
) -> tuple[APIKey, str]:
    raw, prefix, digest = generate_api_key()
    key = APIKey(
        user_id=user_id,
        label=label,
        key_prefix=prefix,
        key_hash=digest,
        expires_at=expires_at,
    )
    db.add(key)
    db.flush()
    return key, raw


def validate_key(db: Session, raw_key: str) -> APIKey | None:
    digest = hashlib.sha256(raw_key.encode()).hexdigest()
    key = db.scalar(select(APIKey).where(APIKey.key_hash == digest))
    if key is None or not key.active:
        return None
    if key.expires_at is not None and key.expires_at < utcnow():
        return None
    key.last_used_at = utcnow()
    return key


def revoke_key(db: Session, key_id: int) -> APIKey:
    key = get_key(db, key_id)
    key.active = False
    return key
