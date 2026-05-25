"""Claims service: business logic for cargo damage claims."""

from __future__ import annotations

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from berth.errors import ConflictError, NotFoundError
from berth.models import AuditLog, ClaimPhoto, DamageClaim
from berth.schemas.claim import DamageClaimCreate, DamageClaimUpdate
from berth.timeutil import utcnow


def list_claims(db: Session, status: str | None = None) -> list[DamageClaim]:
    stmt = select(DamageClaim).order_by(DamageClaim.claim_number)
    if status:
        stmt = stmt.where(DamageClaim.status == status)
    return list(db.scalars(stmt))


def get_claim(db: Session, claim_id: int) -> DamageClaim:
    claim = db.get(DamageClaim, claim_id)
    if claim is None:
        raise NotFoundError(f"Claim {claim_id} not found")
    return claim


def get_claim_by_number(db: Session, claim_number: str) -> DamageClaim | None:
    return db.scalar(
        select(DamageClaim).where(DamageClaim.claim_number == claim_number)
    )


def create_claim(
    db: Session, data: DamageClaimCreate, *, user_id: int | None = None
) -> DamageClaim:
    if get_claim_by_number(db, data.claim_number) is not None:
        raise ConflictError(f"Claim {data.claim_number} already exists")
    claim = DamageClaim(
        claim_number=data.claim_number,
        appointment_id=data.appointment_id,
        carrier_id=data.carrier_id,
        damage_type=data.damage_type,
        description=data.description,
        estimated_cost_minor=data.estimated_cost_minor,
        status=data.status,
        filed_at=utcnow(),
    )
    db.add(claim)
    db.flush()
    _audit(db, "create", "claim", claim.id, user_id, {"claim_number": claim.claim_number})
    return claim


def update_claim(
    db: Session, claim_id: int, data: DamageClaimUpdate, *, user_id: int | None = None
) -> DamageClaim:
    claim = get_claim(db, claim_id)
    changes: dict = {}
    for field in (
        "appointment_id",
        "carrier_id",
        "damage_type",
        "description",
        "estimated_cost_minor",
        "status",
    ):
        value = getattr(data, field)
        if value is not None:
            old = getattr(claim, field)
            if value != old:
                setattr(claim, field, value)
                changes[field] = {"from": old, "to": value}
    if changes:
        _audit(db, "update", "claim", claim.id, user_id, changes)
    return claim


def resolve_claim(
    db: Session, claim_id: int, resolution: str, *, user_id: int | None = None
) -> DamageClaim:
    claim = get_claim(db, claim_id)
    claim.status = "resolved"
    claim.resolution = resolution
    claim.resolved_at = utcnow()
    _audit(
        db,
        "resolve",
        "claim",
        claim.id,
        user_id,
        {"resolution": resolution, "status": "resolved"},
    )
    return claim


def add_photo(
    db: Session, claim_id: int, url: str, caption: str, *, user_id: int | None = None
) -> ClaimPhoto:
    get_claim(db, claim_id)
    photo = ClaimPhoto(claim_id=claim_id, url=url, caption=caption)
    db.add(photo)
    db.flush()
    _audit(db, "add_photo", "claim", claim_id, user_id, {"photo_id": photo.id})
    return photo


def list_photos(db: Session, claim_id: int) -> list[ClaimPhoto]:
    get_claim(db, claim_id)
    return list(
        db.scalars(
            select(ClaimPhoto)
            .where(ClaimPhoto.claim_id == claim_id)
            .order_by(ClaimPhoto.taken_at)
        )
    )


def claim_counts_by_status(db: Session) -> dict[str, int]:
    rows = db.execute(
        select(DamageClaim.status, func.count()).group_by(DamageClaim.status)
    ).all()
    return {status: count for status, count in rows}


def total_estimated_cost(db: Session) -> int:
    value = db.scalar(select(func.sum(DamageClaim.estimated_cost_minor)))
    return int(value or 0)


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
