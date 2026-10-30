"""Damage claim API routes."""

from __future__ import annotations

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from berth.db import get_db
from berth.schemas.claim import (
    ClaimPhotoCreate,
    ClaimPhotoRead,
    DamageClaimCreate,
    DamageClaimRead,
    DamageClaimUpdate,
)
from berth.services import claim as svc

router = APIRouter(prefix="/claims", tags=["claims"])


@router.get("", response_model=list[DamageClaimRead])
def list_claims(
    status_: str | None = Query(None, alias="status"),
    db: Session = Depends(get_db),
):
    return svc.list_claims(db, status=status_)


@router.get("/counts")
def claim_counts(db: Session = Depends(get_db)):
    return svc.claim_counts_by_status(db)


@router.get("/total")
def claim_total(db: Session = Depends(get_db)):
    return {"total_estimated_cost": svc.total_estimated_cost(db)}


@router.get("/{claim_id}", response_model=DamageClaimRead)
def get_claim(claim_id: int, db: Session = Depends(get_db)):
    return svc.get_claim(db, claim_id)


@router.post("", response_model=DamageClaimRead, status_code=status.HTTP_201_CREATED)
def create_claim(data: DamageClaimCreate, db: Session = Depends(get_db)):
    claim = svc.create_claim(db, data)
    db.commit()
    return claim


@router.patch("/{claim_id}", response_model=DamageClaimRead)
def update_claim(claim_id: int, data: DamageClaimUpdate, db: Session = Depends(get_db)):
    claim = svc.update_claim(db, claim_id, data)
    db.commit()
    return claim


@router.post("/{claim_id}/resolve", response_model=DamageClaimRead)
def resolve_claim(
    claim_id: int,
    resolution: str = Query(..., min_length=1),
    db: Session = Depends(get_db),
):
    claim = svc.resolve_claim(db, claim_id, resolution)
    db.commit()
    return claim


@router.post(
    "/{claim_id}/photos", response_model=ClaimPhotoRead, status_code=status.HTTP_201_CREATED
)
def add_photo(claim_id: int, data: ClaimPhotoCreate, db: Session = Depends(get_db)):
    photo = svc.add_photo(db, claim_id, data.url, data.caption)
    db.commit()
    return photo


@router.get("/{claim_id}/photos", response_model=list[ClaimPhotoRead])
def list_photos(claim_id: int, db: Session = Depends(get_db)):
    return svc.list_photos(db, claim_id)
