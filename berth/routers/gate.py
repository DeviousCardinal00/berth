"""Gate check-in/check-out API routes."""

from __future__ import annotations

from datetime import datetime

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from berth.db import get_db
from berth.schemas.appointment import AppointmentRead
from berth.services import gate as svc

router = APIRouter(prefix="/gate", tags=["gate"])


@router.post("/check-in/{appointment_id}", response_model=AppointmentRead)
def check_in(appointment_id: int, at: datetime | None = None, db: Session = Depends(get_db)):
    appt = svc.check_in(db, appointment_id, at=at)
    db.commit()
    return appt


@router.post("/arrive-dock/{appointment_id}", response_model=AppointmentRead)
def arrive_at_dock(appointment_id: int, db: Session = Depends(get_db)):
    appt = svc.arrive_at_dock(db, appointment_id)
    db.commit()
    return appt


@router.post("/check-out/{appointment_id}", response_model=AppointmentRead)
def check_out(appointment_id: int, at: datetime | None = None, db: Session = Depends(get_db)):
    appt = svc.check_out(db, appointment_id, at=at)
    db.commit()
    return appt


@router.get("/on-site", response_model=list[AppointmentRead])
def on_site(db: Session = Depends(get_db)):
    from berth.services import appointment as appt_svc

    return appt_svc.checked_in_appointments(db)


@router.post("/check-in/{appointment_id}/verify", response_model=AppointmentRead)
def check_in_with_trailer(
    appointment_id: int,
    trailer_number: str,
    at: datetime | None = None,
    db: Session = Depends(get_db),
):
    appt = svc.check_in_with_trailer(db, appointment_id, trailer_number, at=at)
    db.commit()
    return appt
