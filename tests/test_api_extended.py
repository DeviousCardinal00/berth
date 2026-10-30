"""HTTP tests for search, summary, and extended endpoints."""

from __future__ import annotations


def test_carrier_search_http(client):
    client.post("/carriers", json={"name": "Zulu Freight", "scac": "ZULU"})
    client.post("/carriers", json={"name": "Alpha Freight", "scac": "ALFA"})
    results = client.get("/carriers", params={"q": "zulu"}).json()
    assert len(results) == 1
    assert results[0]["name"] == "Zulu Freight"


def test_carrier_summary_http(client):
    carrier = client.post("/carriers", json={"name": "Sum", "scac": "SUMC"}).json()
    summary = client.get(f"/carriers/summary/{carrier['id']}").json()
    assert summary["appointment_count"] == 0
    assert summary["scac"] == "SUMC"


def test_inventory_reverse_http(client):
    sku = client.post("/pallets/skus", json={"sku": "SKU-REV"}).json()
    loc_a = client.post("/inventory/locations", json={"code": "A"}).json()
    loc_b = client.post("/inventory/locations", json={"code": "B"}).json()
    move = client.post(
        "/inventory/moves",
        json={
            "sku_id": sku["id"],
            "from_location_id": loc_a["id"],
            "to_location_id": loc_b["id"],
            "quantity": 5,
        },
    ).json()
    client.post(f"/inventory/moves/{move['id']}/reverse")
    on_hand = client.get(f"/inventory/on-hand/{sku['id']}/{loc_b['id']}").json()
    assert on_hand["quantity"] == 0


def test_location_summary_http(client):
    sku = client.post("/pallets/skus", json={"sku": "SKU-LS"}).json()
    loc = client.post("/inventory/locations", json={"code": "C"}).json()
    client.post(
        "/inventory/moves",
        json={
            "sku_id": sku["id"],
            "from_location_id": None,
            "to_location_id": loc["id"],
            "quantity": 7,
        },
    )
    summary = client.get(f"/inventory/locations/{loc['id']}/summary").json()
    assert summary[str(sku["id"])] == 7


def test_audit_log_http(client):
    client.post("/carriers", json={"name": "Audited", "scac": "AUDT"})
    logs = client.get("/audit").json()
    assert len(logs) >= 1
    assert logs[0]["action"] == "create"


def test_notification_enqueue_http(client):
    note = client.post(
        "/notifications",
        json={"recipient": "ops@example.com", "subject": "Hello", "body": "World"},
    ).json()
    assert note["status"] == "pending"
    client.post(f"/notifications/{note['id']}/sent")
    pending = client.get("/notifications").json()
    assert len(pending) == 0
