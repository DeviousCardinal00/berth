"""Location service: business logic for facilities, zones, and staging locations."""

from __future__ import annotations

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from berth.errors import ConflictError, NotFoundError
from berth.models import AuditLog, Facility, StagingLocation, WarehouseZone
from berth.schemas.location import (
    FacilityCreate,
    FacilityUpdate,
    StagingLocationCreate,
    StagingLocationUpdate,
    WarehouseZoneCreate,
    WarehouseZoneUpdate,
)


def list_facilities(db: Session, *, active: bool | None = None) -> list[Facility]:
    stmt = select(Facility).order_by(Facility.code)
    if active is not None:
        stmt = stmt.where(Facility.active == active)
    return list(db.scalars(stmt))


def get_facility(db: Session, facility_id: int) -> Facility:
    facility = db.get(Facility, facility_id)
    if facility is None:
        raise NotFoundError(f"Facility {facility_id} not found")
    return facility


def get_facility_by_code(db: Session, code: str) -> Facility | None:
    return db.scalar(select(Facility).where(Facility.code == code.upper()))


def create_facility(db: Session, data: FacilityCreate, *, user_id: int | None = None) -> Facility:
    if get_facility_by_code(db, data.code) is not None:
        raise ConflictError(f"Facility code {data.code} already exists")
    facility = Facility(
        code=data.code.upper(),
        name=data.name,
        address_line1=data.address_line1,
        city=data.city,
        state=data.state,
        postal=data.postal,
        active=data.active,
    )
    db.add(facility)
    db.flush()
    _audit(db, "create", "facility", facility.id, user_id, {"code": facility.code})
    return facility


def update_facility(
    db: Session, facility_id: int, data: FacilityUpdate, *, user_id: int | None = None
) -> Facility:
    facility = get_facility(db, facility_id)
    changes: dict = {}
    for field in (
        "name",
        "address_line1",
        "city",
        "state",
        "postal",
        "active",
    ):
        value = getattr(data, field)
        if value is not None:
            old = getattr(facility, field)
            if value != old:
                setattr(facility, field, value)
                changes[field] = {"from": old, "to": value}
    if changes:
        _audit(db, "update", "facility", facility.id, user_id, changes)
    return facility


def set_facility_active(
    db: Session, facility_id: int, active: bool, *, user_id: int | None = None
) -> Facility:
    facility = get_facility(db, facility_id)
    facility.active = active
    _audit(db, "set_active", "facility", facility.id, user_id, {"active": active})
    return facility


def list_zones(db: Session, facility_id: int) -> list[WarehouseZone]:
    get_facility(db, facility_id)
    return list(
        db.scalars(
            select(WarehouseZone)
            .where(WarehouseZone.facility_id == facility_id)
            .order_by(WarehouseZone.name)
        )
    )


def get_zone(db: Session, zone_id: int) -> WarehouseZone:
    zone = db.get(WarehouseZone, zone_id)
    if zone is None:
        raise NotFoundError(f"Warehouse zone {zone_id} not found")
    return zone


def create_zone(
    db: Session, data: WarehouseZoneCreate, *, user_id: int | None = None
) -> WarehouseZone:
    get_facility(db, data.facility_id)
    zone = WarehouseZone(
        facility_id=data.facility_id,
        name=data.name,
        zone_type=data.zone_type,
        capacity_bays=data.capacity_bays,
        active=data.active,
    )
    db.add(zone)
    db.flush()
    _audit(db, "create", "warehouse_zone", zone.id, user_id, {"name": zone.name})
    return zone


def update_zone(
    db: Session, zone_id: int, data: WarehouseZoneUpdate, *, user_id: int | None = None
) -> WarehouseZone:
    zone = get_zone(db, zone_id)
    changes: dict = {}
    for field in ("name", "zone_type", "capacity_bays", "active"):
        value = getattr(data, field)
        if value is not None:
            old = getattr(zone, field)
            if value != old:
                setattr(zone, field, value)
                changes[field] = {"from": old, "to": value}
    if changes:
        _audit(db, "update", "warehouse_zone", zone.id, user_id, changes)
    return zone


def list_staging_locations(db: Session, zone_id: int) -> list[StagingLocation]:
    get_zone(db, zone_id)
    return list(
        db.scalars(
            select(StagingLocation)
            .where(StagingLocation.zone_id == zone_id)
            .order_by(StagingLocation.location_code)
        )
    )


def get_staging_location(db: Session, location_id: int) -> StagingLocation:
    location = db.get(StagingLocation, location_id)
    if location is None:
        raise NotFoundError(f"Staging location {location_id} not found")
    return location


def get_staging_location_by_code(db: Session, location_code: str) -> StagingLocation | None:
    return db.scalar(
        select(StagingLocation).where(StagingLocation.location_code == location_code.upper())
    )


def create_staging_location(
    db: Session, data: StagingLocationCreate, *, user_id: int | None = None
) -> StagingLocation:
    get_zone(db, data.zone_id)
    if get_staging_location_by_code(db, data.location_code) is not None:
        raise ConflictError(f"Staging location {data.location_code} already exists")
    location = StagingLocation(
        zone_id=data.zone_id,
        location_code=data.location_code.upper(),
        aisle=data.aisle,
        rack=data.rack,
        level=data.level,
        occupied=data.occupied,
        notes=data.notes,
    )
    db.add(location)
    db.flush()
    _audit(
        db,
        "create",
        "staging_location",
        location.id,
        user_id,
        {"location_code": location.location_code},
    )
    return location


def update_staging_location(
    db: Session,
    location_id: int,
    data: StagingLocationUpdate,
    *,
    user_id: int | None = None,
) -> StagingLocation:
    location = get_staging_location(db, location_id)
    changes: dict = {}
    for field in ("aisle", "rack", "level", "occupied", "notes"):
        value = getattr(data, field)
        if value is not None:
            old = getattr(location, field)
            if value != old:
                setattr(location, field, value)
                changes[field] = {"from": old, "to": value}
    if changes:
        _audit(db, "update", "staging_location", location.id, user_id, changes)
    return location


def set_staging_occupied(
    db: Session, location_id: int, occupied: bool, *, user_id: int | None = None
) -> StagingLocation:
    location = get_staging_location(db, location_id)
    location.occupied = occupied
    _audit(
        db,
        "set_occupied",
        "staging_location",
        location.id,
        user_id,
        {"occupied": occupied},
    )
    return location


def facility_counts(db: Session) -> dict[str, int]:
    rows = db.execute(
        select(Facility.code, func.count(WarehouseZone.id))
        .join(WarehouseZone, WarehouseZone.facility_id == Facility.id, isouter=True)
        .group_by(Facility.code)
    ).all()
    return {code: count for code, count in rows}


def available_staging_capacity(db: Session, facility_id: int) -> int:
    """Return the number of free (unoccupied) staging locations in a facility."""
    get_facility(db, facility_id)
    return (
        db.scalar(
            select(func.count(StagingLocation.id))
            .join(WarehouseZone, StagingLocation.zone_id == WarehouseZone.id)
            .where(
                WarehouseZone.facility_id == facility_id,
                StagingLocation.occupied.is_(False),
            )
        )
        or 0
    )


def _audit(
    db: Session,
    action: str,
    entity_type: str,
    entity_id: int,
    user_id: int | None,
    changes: dict,
) -> None:
    log = AuditLog(entity_type=entity_type, entity_id=entity_id, action=action, user_id=user_id)
    log.set_changes(changes)
    db.add(log)
