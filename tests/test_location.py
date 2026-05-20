"""Tests for location domain."""

from __future__ import annotations

import pytest

from berth.errors import ConflictError, NotFoundError
from berth.schemas.location import (
    FacilityCreate,
    FacilityUpdate,
    StagingLocationCreate,
    WarehouseZoneCreate,
)
from berth.services import location as svc


def test_create_facility(db_session):
    f = svc.create_facility(db_session, FacilityCreate(code="WH-1", name="Main"))
    db_session.commit()
    assert f.id is not None
    assert f.code == "WH-1"
    assert f.active is True


def test_facility_code_uppercased(db_session):
    f = svc.create_facility(db_session, FacilityCreate(code="wh-2"))
    assert f.code == "WH-2"


def test_duplicate_facility_code_conflict(db_session):
    svc.create_facility(db_session, FacilityCreate(code="DUPF"))
    db_session.commit()
    with pytest.raises(ConflictError):
        svc.create_facility(db_session, FacilityCreate(code="dupf"))


def test_get_facility_not_found(db_session):
    with pytest.raises(NotFoundError):
        svc.get_facility(db_session, 9999)


def test_update_facility(db_session):
    f = svc.create_facility(db_session, FacilityCreate(code="UPDF"))
    db_session.commit()
    svc.update_facility(db_session, f.id, FacilityUpdate(name="Updated"))
    db_session.commit()
    assert svc.get_facility(db_session, f.id).name == "Updated"


def test_set_facility_active(db_session):
    f = svc.create_facility(db_session, FacilityCreate(code="ACTF"))
    db_session.commit()
    svc.set_facility_active(db_session, f.id, False)
    db_session.commit()
    assert svc.get_facility(db_session, f.id).active is False


def test_create_zone_under_facility(db_session):
    f = svc.create_facility(db_session, FacilityCreate(code="ZNF"))
    db_session.commit()
    z = svc.create_zone(
        db_session, WarehouseZoneCreate(facility_id=f.id, name="Cold", zone_type="cold")
    )
    db_session.commit()
    assert z.id is not None
    assert z.facility_id == f.id
    zones = svc.list_zones(db_session, f.id)
    assert len(zones) == 1
    assert zones[0].name == "Cold"


def test_create_zone_not_found_facility(db_session):
    with pytest.raises(NotFoundError):
        svc.create_zone(
            db_session, WarehouseZoneCreate(facility_id=9999, name="Ghost")
        )


def test_create_staging_location_under_zone(db_session):
    f = svc.create_facility(db_session, FacilityCreate(code="STGF"))
    db_session.commit()
    z = svc.create_zone(
        db_session, WarehouseZoneCreate(facility_id=f.id, name="Dry")
    )
    db_session.commit()
    s = svc.create_staging_location(
        db_session, StagingLocationCreate(zone_id=z.id, location_code="A-01-01")
    )
    db_session.commit()
    assert s.id is not None
    assert s.zone_id == z.id
    staging = svc.list_staging_locations(db_session, z.id)
    assert len(staging) == 1
    assert staging[0].location_code == "A-01-01"


def test_staging_location_code_uppercased(db_session):
    f = svc.create_facility(db_session, FacilityCreate(code="UPC"))
    db_session.commit()
    z = svc.create_zone(db_session, WarehouseZoneCreate(facility_id=f.id, name="Z"))
    db_session.commit()
    s = svc.create_staging_location(
        db_session, StagingLocationCreate(zone_id=z.id, location_code="b-02")
    )
    assert s.location_code == "B-02"


def test_set_staging_occupied_toggles(db_session):
    f = svc.create_facility(db_session, FacilityCreate(code="OCC"))
    db_session.commit()
    z = svc.create_zone(db_session, WarehouseZoneCreate(facility_id=f.id, name="Z"))
    db_session.commit()
    s = svc.create_staging_location(
        db_session, StagingLocationCreate(zone_id=z.id, location_code="SL-1")
    )
    db_session.commit()
    assert s.occupied is False
    svc.set_staging_occupied(db_session, s.id, True)
    db_session.commit()
    assert svc.get_staging_location(db_session, s.id).occupied is True


def test_available_staging_capacity(db_session):
    f = svc.create_facility(db_session, FacilityCreate(code="CAP"))
    db_session.commit()
    z = svc.create_zone(db_session, WarehouseZoneCreate(facility_id=f.id, name="Z"))
    db_session.commit()
    svc.create_staging_location(
        db_session, StagingLocationCreate(zone_id=z.id, location_code="C-1")
    )
    s2 = svc.create_staging_location(
        db_session, StagingLocationCreate(zone_id=z.id, location_code="C-2")
    )
    db_session.commit()
    assert svc.available_staging_capacity(db_session, f.id) == 2
    svc.set_staging_occupied(db_session, s2.id, True)
    db_session.commit()
    assert svc.available_staging_capacity(db_session, f.id) == 1


def test_facility_counts(db_session):
    f1 = svc.create_facility(db_session, FacilityCreate(code="FC1"))
    f2 = svc.create_facility(db_session, FacilityCreate(code="FC2"))
    db_session.commit()
    svc.create_zone(db_session, WarehouseZoneCreate(facility_id=f1.id, name="Z1"))
    svc.create_zone(db_session, WarehouseZoneCreate(facility_id=f1.id, name="Z2"))
    svc.create_zone(db_session, WarehouseZoneCreate(facility_id=f2.id, name="Z3"))
    db_session.commit()
    counts = svc.facility_counts(db_session)
    assert counts["FC1"] == 2
    assert counts["FC2"] == 1
