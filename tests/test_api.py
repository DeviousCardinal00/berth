"""End-to-end HTTP tests exercising the FastAPI routers."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta


def _create_carrier(client):
    resp = client.post("/carriers", json={"name": "Road Freight", "scac": "RFCC"})
    assert resp.status_code == 201
    return resp.json()


def test_carrier_crud_http(client):
    carrier = _create_carrier(client)
    assert carrier["scac"] == "RFCC"

    got = client.get(f"/carriers/{carrier['id']}").json()
    assert got["name"] == "Road Freight"

    listed = client.get("/carriers").json()
    assert len(listed) == 1

    patched = client.patch(
        f"/carriers/{carrier['id']}", json={"name": "Road Freight Inc."}
    ).json()
    assert patched["name"] == "Road Freight Inc."

    deleted = client.delete(f"/carriers/{carrier['id']}")
    assert deleted.status_code == 204


def test_carrier_duplicate_scac_http(client):
    _create_carrier(client)
    resp = client.post("/carriers", json={"name": "Other", "scac": "rfcc"})
    assert resp.status_code == 409


def test_dock_http(client):
    resp = client.post("/docks", json={"code": "D1", "name": "Dock One"})
    assert resp.status_code == 201
    dock = resp.json()
    assert dock["code"] == "D1"

    listed = client.get("/docks").json()
    assert len(listed) == 1


def test_yard_http(client):
    resp = client.post("/yards", json={"code": "Y1", "name": "Main"})
    assert resp.status_code == 201
    yard = resp.json()
    bay = client.post(f"/yards/{yard['id']}/bays", params={"bay_number": "A1"}).json()
    assert bay["bay_number"] == "A1"

    assigned = client.post(
        f"/yards/bays/{bay['id']}/assign", params={"trailer_number": "T-1"}
    ).json()
    assert assigned["occupied"] is True


def test_appointment_full_lifecycle_http(client):
    carrier = _create_carrier(client)
    dock = client.post("/docks", json={"code": "D9"}).json()
    start = datetime(2026, 3, 2, 8, 0, tzinfo=UTC)
    appt = client.post(
        "/appointments",
        json={
            "carrier_id": carrier["id"],
            "dock_id": dock["id"],
            "scheduled_start": start.isoformat(),
            "scheduled_end": (start + timedelta(hours=1)).isoformat(),
        },
    ).json()
    assert appt["status"] == "requested"

    scheduled = client.post(f"/appointments/{appt['id']}/schedule").json()
    assert scheduled["status"] == "scheduled"

    assigned = client.post(f"/appointments/{appt['id']}/assign").json()
    assert assigned["status"] == "assigned"


def test_appointment_overlap_http(client):
    carrier = _create_carrier(client)
    dock = client.post("/docks", json={"code": "D10"}).json()
    start = datetime(2026, 3, 2, 8, 0, tzinfo=UTC)
    payload = {
        "carrier_id": carrier["id"],
        "dock_id": dock["id"],
        "scheduled_start": start.isoformat(),
        "scheduled_end": (start + timedelta(hours=2)).isoformat(),
    }
    assert client.post("/appointments", json=payload).status_code == 201
    second = client.post("/appointments", json=payload)
    assert second.status_code == 409


def test_gate_check_in_http(client):
    carrier = _create_carrier(client)
    dock = client.post("/docks", json={"code": "D11", "dock_type": "receiving"}).json()
    start = datetime(2026, 3, 2, 8, 0, tzinfo=UTC)
    appt = client.post(
        "/appointments",
        json={
            "carrier_id": carrier["id"],
            "dock_id": dock["id"],
            "operation": "receiving",
            "scheduled_start": start.isoformat(),
            "scheduled_end": (start + timedelta(hours=1)).isoformat(),
        },
    ).json()
    client.post(f"/appointments/{appt['id']}/assign")
    checked = client.post(f"/gate/check-in/{appt['id']}").json()
    assert checked["status"] == "checked_in"

    out = client.post(f"/gate/check-out/{appt['id']}").json()
    assert out["status"] == "completed"


def test_rate_and_invoice_http(client):
    rate = client.post(
        "/rates", json={"code": "DET", "rate_type": "per_minute", "amount_minor": 5}
    ).json()
    assert rate["amount_minor"] == 5

    carrier = _create_carrier(client)
    invoice = client.post("/invoices", json={"carrier_id": carrier["id"]}).json()
    assert invoice["status"] == "draft"

    line = client.post(
        f"/invoices/{invoice['id']}/lines",
        json={"description": "Detention", "quantity": 10, "unit_price_minor": 5},
    ).json()
    assert line["amount_minor"] == 50


def test_reports_http(client):
    resp = client.get("/reports/appointments-by-status")
    assert resp.status_code == 200
    assert isinstance(resp.json(), dict)


def test_not_found_http(client):
    resp = client.get("/carriers/99999")
    assert resp.status_code == 404
    body = resp.json()
    assert body["error"] == "not_found"
