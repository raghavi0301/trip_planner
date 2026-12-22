"""Comprehensive end-to-end backend tests for TravelMate AI v3."""

import uuid
from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)


def test_auth_and_protected_routes():
    # Unauthenticated request to protected route must fail
    unauth = client.get("/api/trips")
    assert unauth.status_code == 401

    # Demo user login
    login = client.post("/api/auth/login", json={"email": "demo@travelmate.ai", "password": "Demo@1234"})
    assert login.status_code == 200
    token = login.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    # Bad password must fail
    bad = client.post("/api/auth/login", json={"email": "demo@travelmate.ai", "password": "wrong"})
    assert bad.status_code == 401

    # Register new user
    email = f"test_{uuid.uuid4().hex[:6]}@example.com"
    reg = client.post(
        "/api/auth/register",
        json={
            "name": "Test User",
            "email": email,
            "phone": "+91 90000 11111",
            "password": "Password123",
            "confirm_password": "Password123",
            "accepted_terms": True,
        },
    )
    assert reg.status_code == 201
    new_token = reg.json()["access_token"]
    new_headers = {"Authorization": f"Bearer {new_token}"}

    # Profile update & theme persistence
    upd = client.put("/api/users/profile", headers=new_headers, json={"theme": "dark", "nationality": "Indian"})
    assert upd.status_code == 200
    assert upd.json()["theme"] == "dark"

    # New user should not see demo user's trips
    new_trips = client.get("/api/trips", headers=new_headers)
    assert new_trips.status_code == 200
    assert len(new_trips.json()) == 0

    # Demo user sees seeded trips
    demo_trips = client.get("/api/trips", headers=headers)
    assert demo_trips.status_code == 200
    assert len(demo_trips.json()) >= 1


def test_trips_itinerary_bookings_expenses_notifications():
    login = client.post("/api/auth/login", json={"email": "demo@travelmate.ai", "password": "Demo@1234"})
    headers = {"Authorization": f"Bearer {login.json()['access_token']}"}

    # Create trip
    tr = client.post(
        "/api/trips",
        headers=headers,
        json={
            "origin": "Chennai",
            "destination": "Jaipur",
            "start_date": "2026-12-28",
            "end_date": "2026-12-30",
            "budget": 12000,
            "travellers": 2,
            "preferences": ["historical", "food"],
        },
    )
    assert tr.status_code == 201
    trip_id = tr.json()["id"]
    assert len(tr.json()["itinerary"]) >= 3

    # Optimize & adapt rain
    opt = client.post("/api/itinerary/optimize", headers=headers, json={"trip_id": trip_id, "adapt_rain": True, "day": 2})
    assert opt.status_code == 200

    # Create manual booking (Confirmed must be blocked)
    bad_bkg = client.post(
        "/api/bookings",
        headers=headers,
        json={
            "trip_id": trip_id,
            "booking_type": "hotel",
            "provider": "Booking.com",
            "title": "Pink City Inn",
            "booking_date": "2026-12-28",
            "status": "Confirmed",
        },
    )
    assert bad_bkg.status_code == 400

    bkg = client.post(
        "/api/bookings",
        headers=headers,
        json={
            "trip_id": trip_id,
            "booking_type": "hotel",
            "provider": "Booking.com",
            "title": "Pink City Inn",
            "booking_date": "2026-12-28",
            "amount": 3600,
            "status": "Booked (manually recorded)",
        },
    )
    assert bkg.status_code == 201

    # Add expense & check summary
    exp = client.post(
        "/api/expenses",
        headers=headers,
        json={
            "trip_id": trip_id,
            "category": "food",
            "amount": 10000,
            "currency": "INR",
            "description": "Group Dinner",
            "date": "2026-12-28",
        },
    )
    assert exp.status_code == 201

    summ = client.get(f"/api/expenses/summary?trip_id={trip_id}", headers=headers)
    assert summ.status_code == 200
    assert summ.json()["alert_level"] in ("warning", "critical", "exceeded")

    # Notifications check
    ntfs = client.get("/api/notifications", headers=headers)
    assert ntf_ok(ntfs)


def ntf_ok(res):
    return res.status_code == 200 and len(res.json()) >= 1

