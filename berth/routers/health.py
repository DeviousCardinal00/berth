"""Health and system status routes."""

from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from berth.db import get_db
from berth.services import health as health_svc

router = APIRouter(tags=["health"])


@router.get("/health")
def health(db: Session = Depends(get_db)):
    return health_svc.system_status(db)


@router.get("/health/counts")
def counts(db: Session = Depends(get_db)):
    return health_svc.record_counts(db)
