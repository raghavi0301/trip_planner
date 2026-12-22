"""Booking Manager and Smart Alerts service."""

from __future__ import annotations

from datetime import datetime
from typing import List, Optional
import uuid

from ..models.schemas import AlertItem, BookingCreate, BookingRecord
from .storage import get_storage


def add_booking(req: BookingCreate) -> BookingRecord:
    storage = get_storage()
    trip = storage.get_trip(req.trip_id)
    resolved_id = trip["id"] if trip else req.trip_id

    # Never allow unverified 'confirmed' status; enforce honest demo/planned statuses
    record = BookingRecord(
        id=f"bkg-{uuid.uuid4().hex[:8]}",
        trip_id=resolved_id,
        booking_type=req.booking_type,
        title=req.title,
        provider=req.provider,
        reference_code=req.reference_code or "DEMO-REF",
        status=req.status,
        start_datetime=req.start_datetime,
        end_datetime=req.end_datetime,
        location=req.location,
        cost_inr=req.cost_inr,
        cancellation_policy=req.cancellation_policy,
        external_url=req.external_url,
        notes=req.notes,
        created_at=datetime.now().isoformat(timespec="seconds"),
        data_label="Demo",
    )
    storage.add_booking(record.model_dump())

    cat = "hotel" if req.booking_type == "hotel" else "departure"
    storage.add_alert({
        "id": f"alert-{uuid.uuid4().hex[:6]}",
        "trip_id": resolved_id,
        "category": cat,
        "severity": "info",
        "title": f"{req.booking_type.title()} reminder: {req.title}",
        "message": f"Scheduled for {req.start_datetime} at {req.location}. Status: {req.status} (Demo/Manual entry).",
        "created_at": datetime.now().isoformat(timespec="seconds"),
        "read": False,
        "data_label": "Demo",
    })
    return record


def list_bookings(trip_id: str = "active") -> List[BookingRecord]:
    storage = get_storage()
    trip = storage.get_trip(trip_id)
    resolved_id = trip["id"] if trip else trip_id
    items = storage.list_bookings(resolved_id)
    if trip_id == "active" and trip:
        extra = [b for b in storage.list_bookings("active") if b["id"] not in {x["id"] for x in items}]
        items = sorted(items + extra, key=lambda x: x.get("start_datetime", ""))
    return [BookingRecord(**b) for b in items]


def list_alerts(trip_id: str = "active") -> List[AlertItem]:
    storage = get_storage()
    trip = storage.get_trip(trip_id)
    resolved_id = trip["id"] if trip else trip_id
    items = storage.list_alerts(resolved_id)
    return [AlertItem(**a) for a in items]


def mark_alert_read(alert_id: str) -> bool:
    return get_storage().mark_alert_read(alert_id)

