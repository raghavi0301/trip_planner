"""End-to-end tests for TripPilot AI including the Ooty ₹15,000 demonstration scenario."""

from fastapi.testclient import TestClient
from main import app

client = TestClient(app)


def test_health():
    r = client.get("/api/health")
    assert r.status_code == 200
    assert r.json()["service"] == "TripPilot AI"


def test_ooty_demo_scenario():
    # 1. Plan Chennai -> Ooty, 2 travellers, 3 days, ₹15,000
    plan_res = client.post(
        "/api/trips/plan",
        json={
            "origin": "Chennai",
            "destination": "Ooty",
            "departure_date": "2026-12-26",
            "return_date": "2026-12-28",
            "travellers": 2,
            "total_budget_inr": 15000,
            "preferences": ["nature", "relaxation", "food"],
            "accommodation_preference": "budget",
            "transport_preference": "any",
            "food_preference": "local",
            "strategy": "balanced",
        },
    )
    assert plan_res.status_code == 200
    trip = plan_res.json()
    trip_id = trip["id"]
    assert trip["feasible"] is True
    assert trip["estimated_total_inr"] <= 15000
    assert len(trip["agent_logs"]) == 7
    assert len(trip["itinerary"]) >= 6

    # 2. Verify agent status endpoint
    ag = client.get(f"/api/agents/status/{trip_id}")
    assert ag.status_code == 200
    assert len(ag.json()["agents"]) == 7

    # 3. Optimize with cheapest strategy
    opt = client.post("/api/trips/optimize", json={"trip_id": trip_id, "strategy": "cheapest"})
    assert opt.status_code == 200
    assert opt.json()["feasible"] is True

    # 4. Simulate hotel price increase -> replan
    replan_price = client.post(
        "/api/trips/replan",
        json={"trip_id": trip_id, "disruption_type": "hotel_price_increase", "new_price_inr": 12000},
    )
    assert replan_price.status_code == 200
    assert replan_price.json()["within_budget"] is True

    # 5. Simulate hotel unavailability -> replan
    replan_unavail = client.post(
        "/api/trips/replan",
        json={"trip_id": trip_id, "disruption_type": "hotel_unavailable"},
    )
    assert replan_unavail.status_code == 200
    updated_trip = replan_unavail.json()["updated_trip"]

    # 6. Create idempotent simulated booking
    idem_key = f"idem-{trip_id}-1"
    bkg1 = client.post(
        "/api/bookings/create",
        json={
            "trip_id": trip_id,
            "transport_id": updated_trip["selected_transport_id"],
            "hotel_id": updated_trip["selected_hotel_id"],
            "idempotency_key": idem_key,
            "user_approved": True,
        },
    )
    assert bkg1.status_code == 201
    assert bkg1.json()["mode"] == "SIMULATED"
    assert bkg1.json()["booking_reference"].startswith("TP-")

    # Duplicate submission with same idempotency key returns same booking
    bkg2 = client.post(
        "/api/bookings/create",
        json={
            "trip_id": trip_id,
            "transport_id": updated_trip["selected_transport_id"],
            "hotel_id": updated_trip["selected_hotel_id"],
            "idempotency_key": idem_key,
            "user_approved": True,
        },
    )
    assert bkg2.status_code == 201
    assert bkg2.json()["idempotent_hit"] is True
    assert bkg2.json()["booking_reference"] == bkg1.json()["booking_reference"]

