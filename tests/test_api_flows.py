"""HTTP tests for shipping lifecycle, gate verification, and partial payments."""

from __future__ import annotations


def test_shipping_flow_http(client):
    sku = client.post("/pallets/skus", json={"sku": "SKU-FLOW"}).json()
    order = client.post("/shipping", json={"expected_pallets": 1}).json()
    client.post(
        f"/shipping/{order['id']}/lines",
        json={"sku_id": sku["id"], "expected_quantity": 3},
    )
    client.post(f"/shipping/{order['id']}/start")
    line = client.get(f"/shipping/{order['id']}").json()["lines"][0]
    client.post(
        f"/shipping/{order['id']}/lines/{line['id']}/ship", json={"quantity": 3}
    )
    client.post(f"/shipping/{order['id']}/stage")
    client.post(f"/shipping/{order['id']}/at-dock")
    bol = client.post(f"/shipping/{order['id']}/bol").json()
    assert bol["bol_number"].startswith("BOL-")
    shipped = client.post(f"/shipping/{order['id']}/ship").json()
    assert shipped["status"] == "shipped"


def test_shipping_cancel_http(client):
    order = client.post("/shipping", json={}).json()
    cancelled = client.post(f"/shipping/{order['id']}/cancel").json()
    assert cancelled["status"] == "cancelled"


def test_gate_verify_trailer_http(client):
    carrier = client.post("/carriers", json={"name": "V", "scac": "VERC"}).json()
    dock = client.post("/docks", json={"code": "VER"}).json()
    import datetime as _dt

    start = _dt.datetime(2026, 3, 2, 8, 0, tzinfo=_dt.UTC)
    appt = client.post(
        "/appointments",
        json={
            "carrier_id": carrier["id"],
            "dock_id": dock["id"],
            "trailer_number": "TR-99",
            "scheduled_start": start.isoformat(),
            "scheduled_end": (_dt.datetime(2026, 3, 2, 9, 0, tzinfo=_dt.UTC)).isoformat(),
        },
    ).json()
    client.post(f"/appointments/{appt['id']}/assign")
    checked = client.post(
        f"/gate/check-in/{appt['id']}/verify", params={"trailer_number": "TR-99"}
    ).json()
    assert checked["status"] == "checked_in"


def test_partial_payment_http(client):
    carrier = client.post("/carriers", json={"name": "P", "scac": "PAYC"}).json()
    invoice = client.post("/invoices", json={"carrier_id": carrier["id"]}).json()
    client.post(
        f"/invoices/{invoice['id']}/lines",
        json={"description": "x", "quantity": 1, "unit_price_minor": 1000},
    )
    client.post(f"/invoices/{invoice['id']}/issue")
    updated = client.post(
        f"/invoices/{invoice['id']}/pay-partial", params={"amount_minor": 300}
    ).json()
    assert updated["status"] == "issued"


def test_receiving_cancel_http(client):
    order = client.post("/receiving", json={"expected_pallets": 1}).json()
    cancelled = client.post(f"/receiving/{order['id']}/cancel").json()
    assert cancelled["status"] == "cancelled"
