"""End-to-end API tests for TravelMate AI backend."""

from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)


def test_health():
    r = client.get("/api/health")
    assert r.status_code == 200
    data = r.json()
    assert data["status"] == "ok"
    assert data["storage_mode"] in ("local_json", "firestore")


def test_plan_and_itinerary_flow():
    payload = {
        "origin": "Chennai",
        "destination": "Singapore",
        "departure_date": "2026-12-26",
        "return_date": "2026-12-28",
        "total_budget_inr": 30000,
        "travellers": 1,
        "preferences": ["culture", "food"],
        "preferred_transport": "flight",
        "accommodation_preference": "budget hotel",
    }
    r = client.post("/api/trips/plan", json=payload)
    assert r.status_code == 200
    trip = r.json()
    assert trip["request"]["destination"] == "Singapore"
    assert len(trip["itinerary"]) == 3
    assert trip["budget_breakdown"]["within_budget"] is True

    # Optimize itinerary
    opt = client.post("/api/itinerary/optimize")
    assert opt.status_code == 200
    assert len(opt.json()["itinerary"]) == 3

    # Adapt for rain
    rain = client.post("/api/itinerary/adapt-weather?day_number=2")
    assert rain.status_code == 200
    day2 = rain.json()["itinerary"][1]
    assert "Rainy" in day2["weather_summary"]
    assert all(not a["is_outdoor"] for a in day2["activities"])


def test_currency_and_expenses():
    fx = client.post("/api/currency/convert", json={"amount": 100, "from_currency": "SGD", "to_currency": "INR"})
    assert fx.status_code == 200
    assert fx.json()["inr_equivalent"] > 0

    exp = client.post(
        "/api/expenses",
        json={
            "trip_id": "active",
            "title": "Hawker Lunch",
            "category": "food",
            "amount": 12,
            "currency": "SGD",
            "date": "2026-12-26",
        },
    )
    assert exp.status_code == 200
    assert exp.json()["amount_inr"] > 0

    summary = client.get("/api/expenses/summary")
    assert summary.status_code == 200
    assert summary.json()["total_spent_inr"] > 0


def test_weather_guide_navigation_bookings_alerts():
    w = client.get("/api/weather?destination=Singapore")
    assert w.status_code == 200
    assert len(w.json()["daily"]) >= 3

    g = client.get("/api/guide?destination=Singapore")
    assert g.status_code == 200
    assert len(g.json()["attractions"]) >= 4

    nav = client.post(
        "/api/navigation/route",
        json={"origin_lat": 1.2868, "origin_lng": 103.8545, "dest_lat": 1.2816, "dest_lng": 103.8636, "mode": "WALK"},
    )
    assert nav.status_code == 200
    assert nav.json()["distance_km"] > 0

    bkg = client.post(
        "/api/bookings",
        json={
            "trip_id": "active",
            "booking_type": "hotel",
            "title": "Budget Inn Chinatown",
            "provider": "Booking.com",
            "reference_code": "DEMO-123",
            "status": "planned",
            "start_datetime": "2026-12-26 14:00",
            "location": "Singapore",
            "cost_inr": 8400,
        },
    )
    assert bkg.status_code == 200
    assert bkg.json()["data_label"] == "Demo"

    # Confirmed status must be rejected without live provider
    bad = client.patch(f"/api/bookings/{bkg.json()['id']}/status?status=confirmed")
    assert bad.status_code == 400

    alerts = client.get("/api/alerts")
    assert alerts.status_code == 200
    assert len(alerts.json()) >= 1


def test_central_agent_examples():
    ex1 = client.post(
        "/api/agent/chat",
        json={"message": "Plan a three-day trip to Singapore within ₹30,000", "language": "en"},
    )
    assert ex1.status_code == 200
    assert ex1.json()["updated_trip"] is not None
    assert "plan_trip" in ex1.json()["tools_used"]

    ex2 = client.post(
        "/api/agent/chat",
        json={"message": "It is raining tomorrow. Change my itinerary", "language": "en"},
    )
    assert ex2.status_code == 200
    assert ex2.json()["updated_trip"] is not None
    assert "adapt_itinerary_for_rain" in ex2.json()["tools_used"]

