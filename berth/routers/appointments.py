"""Appointment API routes."""

from __future__ import annotations

from datetime import datetime

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from berth.db import get_db
from berth.schemas.appointment import (
    AppointmentCreate,
    AppointmentRead,
    AppointmentUpdate,
)
from berth.services import appointment as svc

router = APIRouter(prefix="/appointments", tags=["appointments"])


@router.get("", response_model=list[AppointmentRead])
def list_appointments(
    carrier_id: int | None = None,
    dock_id: int | None = None,
    appointment_status: str | None = Query(None, alias="status"),
    date_from: datetime | None = None,
    date_to: datetime | None = None,
    db: Session = Depends(get_db),
):
    return svc.list_appointments(
        db,
        carrier_id=carrier_id,
        dock_id=dock_id,
        status=appointment_status,
        date_from=date_from,
        date_to=date_to,
    )


@router.get("/page")
def list_appointments_paginated(
    page: int = Query(1, ge=1),
    per_page: int = Query(50, ge=1, le=200),
    carrier_id: int | None = None,
    appointment_status: str | None = Query(None, alias="status"),
    db: Session = Depends(get_db),
):
    from berth.pagination import pagination_meta

    items, total = svc.list_paginated(
        db,
        page=page,
        per_page=per_page,
        carrier_id=carrier_id,
        status=appointment_status,
    )
    meta = pagination_meta(page, per_page, total)
    return {
        "items": [AppointmentRead.model_validate(i).model_dump() for i in items],
        "meta": meta,
    }


@router.get("/{appointment_id}", response_model=AppointmentRead)
def get_appointment(appointment_id: int, db: Session = Depends(get_db)):
    return svc.get_appointment(db, appointment_id)


@router.post("", response_model=AppointmentRead, status_code=status.HTTP_201_CREATED)
def create_appointment(data: AppointmentCreate, db: Session = Depends(get_db)):
    appt = svc.create_appointment(db, data)
    db.commit()
    return appt


@router.patch("/{appointment_id}", response_model=AppointmentRead)
def update_appointment(appointment_id: int, data: AppointmentUpdate, db: Session = Depends(get_db)):
    appt = svc.update_appointment(db, appointment_id, data)
    db.commit()
    return appt


@router.post("/{appointment_id}/schedule", response_model=AppointmentRead)
def schedule(appointment_id: int, db: Session = Depends(get_db)):
    appt = svc.schedule_appointment(db, appointment_id)
    db.commit()
    return appt


@router.post("/{appointment_id}/assign", response_model=AppointmentRead)
def assign(appointment_id: int, dock_id: int | None = None, db: Session = Depends(get_db)):
    appt = svc.assign_dock(db, appointment_id, dock_id)
    db.commit()
    return appt


@router.post("/{appointment_id}/cancel", response_model=AppointmentRead)
def cancel(appointment_id: int, db: Session = Depends(get_db)):
    appt = svc.cancel_appointment(db, appointment_id)
    db.commit()
    return appt


@router.post("/{appointment_id}/no-show", response_model=AppointmentRead)
def no_show(appointment_id: int, db: Session = Depends(get_db)):
    appt = svc.mark_no_show(db, appointment_id)
    db.commit()
    return appt


@router.post("/{appointment_id}/complete", response_model=AppointmentRead)
def complete(appointment_id: int, db: Session = Depends(get_db)):
    appt = svc.complete_appointment(db, appointment_id)
    db.commit()
    return appt
