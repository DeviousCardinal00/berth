"""Tests for pagination and paginated endpoints."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta

from berth.schemas.appointment import AppointmentCreate
from berth.services import appointment as appt_svc
from tests.conftest import make_carrier, make_dock


def _window(offset_hours):
    start = datetime(2026, 3, 2, 8, 0, tzinfo=UTC) + timedelta(hours=offset_hours)
    return start, start + timedelta(hours=1)


def test_list_paginated(db_session):
    dock = make_dock(db_session)
    carrier = make_carrier(db_session, scac="PAGN")
    for i in range(5):
        start, end = _window(i)
        appt_svc.create_appointment(
            db_session,
            AppointmentCreate(
                carrier_id=carrier.id, dock_id=dock.id, scheduled_start=start, scheduled_end=end
            ),
        )
    db_session.commit()
    items, total = appt_svc.list_paginated(db_session, page=1, per_page=2)
    assert total == 5
    assert len(items) == 2


def test_list_paginated_page2(db_session):
    dock = make_dock(db_session)
    carrier = make_carrier(db_session, scac="PGN2")
    for i in range(3):
        start, end = _window(i)
        appt_svc.create_appointment(
            db_session,
            AppointmentCreate(
                carrier_id=carrier.id, dock_id=dock.id, scheduled_start=start, scheduled_end=end
            ),
        )
    db_session.commit()
    items, total = appt_svc.list_paginated(db_session, page=2, per_page=2)
    assert total == 3
    assert len(items) == 1


def test_pagination_http(client):
    carrier = client.post("/carriers", json={"name": "P", "scac": "PAGR"}).json()
    dock = client.post("/docks", json={"code": "PG"}).json()
    for i in range(4):
        start, end = _window(i)
        client.post(
            "/appointments",
            json={
                "carrier_id": carrier["id"],
                "dock_id": dock["id"],
                "scheduled_start": start.isoformat(),
                "scheduled_end": end.isoformat(),
            },
        )
    resp = client.get("/appointments/page", params={"page": 1, "per_page": 2}).json()
    assert resp["meta"]["total"] == 4
    assert len(resp["items"]) == 2
