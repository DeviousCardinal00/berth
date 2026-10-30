"""Driver service: business logic for drivers, assignments, and HOS logs."""

from __future__ import annotations

from datetime import timedelta

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from berth.errors import ConflictError, NotFoundError
from berth.models import Driver, DriverAssignment, DriverEndorsement, HosLog
from berth.schemas.driver import (
    DriverAssignmentCreate,
    DriverCreate,
    DriverEndorsementCreate,
    DriverUpdate,
    HosLogCreate,
)
from berth.timeutil import ensure_aware, utcnow


def list_drivers(
    db: Session, *, status: str | None = None, carrier_id: int | None = None
) -> list[Driver]:
    stmt = select(Driver).order_by(Driver.last_name, Driver.first_name)
    if status:
        stmt = stmt.where(Driver.status == status)
    if carrier_id is not None:
        stmt = stmt.where(Driver.carrier_id == carrier_id)
    return list(db.scalars(stmt))


def get_driver(db: Session, driver_id: int) -> Driver:
    driver = db.get(Driver, driver_id)
    if driver is None:
        raise NotFoundError(f"Driver {driver_id} not found")
    return driver


def get_driver_by_cdl(db: Session, cdl_number: str) -> Driver | None:
    return db.scalar(select(Driver).where(Driver.cdl_number == cdl_number.upper()))


def create_driver(db: Session, data: DriverCreate) -> Driver:
    if get_driver_by_cdl(db, data.cdl_number) is not None:
        raise ConflictError(f"CDL {data.cdl_number} already registered")
    driver = Driver(
        first_name=data.first_name,
        last_name=data.last_name,
        cdl_number=data.cdl_number.upper(),
        phone=data.phone,
        email=data.email,
        home_terminal=data.home_terminal,
        carrier_id=data.carrier_id,
        status=data.status,
        license_expiry=data.license_expiry,
        medical_card_expiry=data.medical_card_expiry,
    )
    db.add(driver)
    db.flush()
    return driver


def update_driver(db: Session, driver_id: int, data: DriverUpdate) -> Driver:
    driver = get_driver(db, driver_id)
    for field in (
        "first_name",
        "last_name",
        "phone",
        "email",
        "home_terminal",
        "carrier_id",
        "status",
        "license_expiry",
        "medical_card_expiry",
    ):
        value = getattr(data, field)
        if value is not None:
            setattr(driver, field, value)
    return driver


def set_driver_status(db: Session, driver_id: int, status: str) -> Driver:
    driver = get_driver(db, driver_id)
    driver.status = status
    return driver


def create_assignment(db: Session, data: DriverAssignmentCreate) -> DriverAssignment:
    get_driver(db, data.driver_id)
    assignment = DriverAssignment(
        driver_id=data.driver_id,
        equipment_id=data.equipment_id,
        appointment_id=data.appointment_id,
        trip_origin=data.trip_origin,
        trip_destination=data.trip_destination,
        planned_departure=data.planned_departure,
        planned_arrival=data.planned_arrival,
        notes=data.notes,
    )
    db.add(assignment)
    db.flush()
    return assignment


def list_assignments(db: Session, driver_id: int) -> list[DriverAssignment]:
    get_driver(db, driver_id)
    return list(
        db.scalars(
            select(DriverAssignment)
            .where(DriverAssignment.driver_id == driver_id)
            .order_by(DriverAssignment.created_at.desc())
        )
    )


def update_assignment_status(
    db: Session, assignment_id: int, status: str
) -> DriverAssignment:
    assignment = db.get(DriverAssignment, assignment_id)
    if assignment is None:
        raise NotFoundError(f"Assignment {assignment_id} not found")
    assignment.status = status
    return assignment


def start_hos_log(db: Session, data: HosLogCreate) -> HosLog:
    get_driver(db, data.driver_id)
    _close_open_logs(db, data.driver_id)
    log = HosLog(
        driver_id=data.driver_id,
        status=data.status,
        start_at=data.start_at,
        end_at=data.end_at,
        location=data.location,
        notes=data.notes,
    )
    db.add(log)
    db.flush()
    return log


def end_hos_log(db: Session, log_id: int, *, end_at=None) -> HosLog:
    log = db.get(HosLog, log_id)
    if log is None:
        raise NotFoundError(f"HOS log {log_id} not found")
    log.end_at = end_at if end_at is not None else utcnow()
    return log


def list_hos_logs(db: Session, driver_id: int) -> list[HosLog]:
    get_driver(db, driver_id)
    return list(
        db.scalars(
            select(HosLog)
            .where(HosLog.driver_id == driver_id)
            .order_by(HosLog.start_at.desc())
        )
    )


def hos_available_minutes(db: Session, driver_id: int, *, window_hours: int = 14) -> int:
    """Estimate remaining on-duty minutes within a rolling window.

    Simplified FMCSA model: on-duty/driving is limited to a rolling 14-hour
    window; sleeper/off-duty time is subtracted.
    """
    get_driver(db, driver_id)
    now = utcnow()
    since = now - timedelta(hours=window_hours)
    logs = db.scalars(
        select(HosLog).where(
            HosLog.driver_id == driver_id,
            HosLog.start_at >= since,
        )
    ).all()
    working_minutes = 0
    for log in logs:
        end = log.end_at or now
        start = ensure_aware(log.start_at)
        if log.status in ("driving", "on_duty"):
            working_minutes += int((end - start).total_seconds() // 60)
    return max(0, window_hours * 60 - working_minutes)


def add_endorsement(db: Session, data: DriverEndorsementCreate) -> DriverEndorsement:
    get_driver(db, data.driver_id)
    endorsement = DriverEndorsement(
        driver_id=data.driver_id,
        code=data.code,
        description=data.description,
        issued_at=data.issued_at,
        expires_at=data.expires_at,
    )
    db.add(endorsement)
    db.flush()
    return endorsement


def driver_counts_by_status(db: Session) -> dict[str, int]:
    rows = db.execute(
        select(Driver.status, func.count()).group_by(Driver.status)
    ).all()
    return {status: count for status, count in rows}


def _close_open_logs(db: Session, driver_id: int) -> None:
    now = utcnow()
    open_logs = db.scalars(
        select(HosLog).where(HosLog.driver_id == driver_id, HosLog.end_at.is_(None))
    ).all()
    for log in open_logs:
        log.end_at = now
