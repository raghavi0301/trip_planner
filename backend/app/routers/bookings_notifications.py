"""User-scoped Bookings & Smart Notifications REST routes."""

from __future__ import annotations

import uuid
from typing import Optional
from urllib.parse import quote_plus
from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from ..auth.service import get_current_user
from ..database import BookingDB, NotificationDB, UserDB, get_db

router = APIRouter(prefix="/api", tags=["Bookings & Notifications"])


class BookingIn(BaseModel):
    trip_id: Optional[str] = None
    booking_type: str = Field(..., pattern="^(flight|train|bus|hotel|other)$")
    provider: str = Field(..., min_length=1)
    title: str = Field(..., min_length=1)
    reference: str = "MANUAL-REF"
    source_location: str = ""
    destination_location: str = ""
    departure: str = ""
    arrival: str = ""
    booking_date: str
    passenger_details: str = ""
    amount: float = 0.0
    payment_status: str = "Pending"
    status: str = "Booked (manually recorded)"
    check_in_info: str = ""
    cancellation_info: str = "Check external provider cancellation rules."
    external_url: str = ""
    notes: str = ""


def serialize_booking(b: BookingDB) -> dict:
    return {
        "id": b.id,
        "user_id": b.user_id,
        "trip_id": b.trip_id,
        "booking_type": b.booking_type,
        "provider": b.provider,
        "title": b.title,
        "reference": b.reference,
        "source_location": b.source_location,
        "destination_location": b.destination_location,
        "departure": b.departure,
        "arrival": b.arrival,
        "booking_date": b.booking_date,
        "passenger_details": b.passenger_details,
        "amount": b.amount,
        "payment_status": b.payment_status,
        "status": b.status,
        "source": b.source,
        "check_in_info": b.check_in_info,
        "cancellation_info": b.cancellation_info,
        "external_url": b.external_url,
        "notes": b.notes,
        "created_at": b.created_at.isoformat() if b.created_at else "",
    }


def serialize_notification(n: NotificationDB) -> dict:
    return {
        "id": n.id,
        "user_id": n.user_id,
        "trip_id": n.trip_id,
        "booking_id": n.booking_id,
        "title": n.title,
        "message": n.message,
        "category": n.category,
        "priority": n.priority,
        "is_read": n.is_read,
        "scheduled_at": n.scheduled_at,
        "created_at": n.created_at.isoformat() if n.created_at else "",
    }


@router.get("/bookings/search-options")
async def search_booking_options(
    origin: str = Query("Chennai"),
    destination: str = Query("Singapore"),
    travellers: int = Query(1, ge=1, le=20),
    nights: int = Query(2, ge=1, le=30),
):
    """Search Demo flight, train, bus & hotel options with real external booking links."""
    orig_q = quote_plus(origin)
    dest_q = quote_plus(destination)
    is_intl = any(k in destination.lower() for k in ("singapore", "dubai", "london", "paris", "tokyo", "bangkok", "bali", "usa", "new york"))
    flight_pp = 11400 if is_intl else 4200
    hotel_pn = 4200 if is_intl else 2200

    transport = [
        {
            "id": "opt-flt-1",
            "booking_type": "flight",
            "provider": "IndiGo / Air India Express",
            "title": f"{origin} → {destination} Non-Stop / Saver",
            "source_location": origin,
            "destination_location": destination,
            "amount": float(flight_pp * travellers),
            "duration": "4h 15m" if is_intl else "2h 10m",
            "external_url": f"https://www.google.com/travel/flights?q=Flights+to+{dest_q}+from+{orig_q}",
            "data_label": "Demo",
        },
        {
            "id": "opt-flt-2",
            "booking_type": "flight",
            "provider": "Skyscanner Multi-Airline Search",
            "title": f"{origin} → {destination} Compare Fares",
            "source_location": origin,
            "destination_location": destination,
            "amount": float(round(flight_pp * 0.92) * travellers),
            "duration": "Flexible",
            "external_url": f"https://www.skyscanner.co.in/transport/flights/{orig_q}/{dest_q}/",
            "data_label": "Demo",
        },
        {
            "id": "opt-trn-1",
            "booking_type": "train" if not is_intl else "bus",
            "provider": "IRCTC / RedBus" if not is_intl else "Airport Express / Coach",
            "title": f"{origin} → {destination} Express",
            "source_location": origin,
            "destination_location": destination,
            "amount": float((1200 if not is_intl else 1800) * travellers),
            "duration": "7h 30m" if not is_intl else "1h 00m",
            "external_url": "https://www.irctc.co.in/" if not is_intl else f"https://www.booking.com/searchresults.html?ss={dest_q}",
            "data_label": "Demo",
        },
    ]

    hotels = [
        {
            "id": "opt-htl-1",
            "booking_type": "hotel",
            "provider": "Booking.com",
            "title": f"{destination} Central Budget Stay",
            "source_location": f"Central {destination}",
            "destination_location": destination,
            "amount": float(hotel_pn * nights),
            "duration": f"{nights} Night(s) · ₹{hotel_pn:,}/night",
            "external_url": f"https://www.booking.com/searchresults.html?ss={dest_q}",
            "data_label": "Demo",
        },
        {
            "id": "opt-htl-2",
            "booking_type": "hotel",
            "provider": "MakeMyTrip / Agoda",
            "title": f"{destination} Heritage Comfort Hotel",
            "source_location": f"City Centre, {destination}",
            "destination_location": destination,
            "amount": float(round(hotel_pn * 1.45) * nights),
            "duration": f"{nights} Night(s) · ₹{round(hotel_pn * 1.45):,}/night",
            "external_url": f"https://www.agoda.com/search?city={dest_q}",
            "data_label": "Demo",
        },
    ]
    return {"transport": transport, "hotels": hotels, "data_label": "Demo"}


@router.get("/bookings")
async def list_bookings(current_user: UserDB = Depends(get_current_user), db: Session = Depends(get_db)):
    items = (
        db.query(BookingDB)
        .filter(BookingDB.user_id == current_user.id)
        .order_by(BookingDB.booking_date.asc())
        .all()
    )
    return [serialize_booking(b) for b in items]


@router.post("/bookings", status_code=status.HTTP_201_CREATED)
async def create_booking(req: BookingIn, current_user: UserDB = Depends(get_current_user), db: Session = Depends(get_db)):
    if req.status == "Confirmed":
        raise HTTPException(status_code=400, detail="Manual bookings cannot be marked 'Confirmed' without live provider confirmation.")
    b = BookingDB(
        id=f"bkg-{uuid.uuid4().hex[:8]}",
        user_id=current_user.id,
        source="Manually added",
        **req.model_dump(),
    )
    db.add(b)

    cat = "hotel_checkin" if req.booking_type == "hotel" else req.booking_type
    db.add(NotificationDB(
        id=f"ntf-{uuid.uuid4().hex[:8]}",
        user_id=current_user.id,
        trip_id=req.trip_id,
        booking_id=b.id,
        title=f"Upcoming {req.booking_type}: {req.title}",
        message=f"Your {req.booking_type} with {req.provider} ({req.reference}) is scheduled for {req.booking_date}.",
        category=cat if cat in ("flight", "train", "bus", "hotel_checkin") else "booking",
        priority="info",
        scheduled_at=req.booking_date,
    ))
    db.commit()
    db.refresh(b)
    return serialize_booking(b)


@router.get("/bookings/{booking_id}")
async def get_booking(booking_id: str, current_user: UserDB = Depends(get_current_user), db: Session = Depends(get_db)):
    b = db.query(BookingDB).filter(BookingDB.id == booking_id, BookingDB.user_id == current_user.id).first()
    if not b:
        raise HTTPException(status_code=404, detail="Booking not found")
    return serialize_booking(b)


@router.put("/bookings/{booking_id}")
async def update_booking(booking_id: str, req: BookingIn, current_user: UserDB = Depends(get_current_user), db: Session = Depends(get_db)):
    b = db.query(BookingDB).filter(BookingDB.id == booking_id, BookingDB.user_id == current_user.id).first()
    if not b:
        raise HTTPException(status_code=404, detail="Booking not found")
    if req.status == "Confirmed":
        raise HTTPException(status_code=400, detail="Cannot mark manual booking as Confirmed without provider confirmation.")
    for k, v in req.model_dump().items():
        setattr(b, k, v)
    db.commit()
    db.refresh(b)
    return serialize_booking(b)


@router.delete("/bookings/{booking_id}")
async def delete_booking(booking_id: str, current_user: UserDB = Depends(get_current_user), db: Session = Depends(get_db)):
    b = db.query(BookingDB).filter(BookingDB.id == booking_id, BookingDB.user_id == current_user.id).first()
    if not b:
        raise HTTPException(status_code=404, detail="Booking not found")
    db.delete(b)
    db.commit()
    return {"deleted": True}


@router.get("/notifications")
async def list_notifications(current_user: UserDB = Depends(get_current_user), db: Session = Depends(get_db)):
    items = (
        db.query(NotificationDB)
        .filter(NotificationDB.user_id == current_user.id)
        .order_by(NotificationDB.created_at.desc())
        .all()
    )
    return [serialize_notification(n) for n in items]


@router.put("/notifications/{notification_id}/read")
async def mark_read(notification_id: str, current_user: UserDB = Depends(get_current_user), db: Session = Depends(get_db)):
    n = db.query(NotificationDB).filter(NotificationDB.id == notification_id, NotificationDB.user_id == current_user.id).first()
    if not n:
        raise HTTPException(status_code=404, detail="Notification not found")
    n.is_read = True
    db.commit()
    return serialize_notification(n)


@router.put("/notifications/read-all")
async def mark_all_read(current_user: UserDB = Depends(get_current_user), db: Session = Depends(get_db)):
    db.query(NotificationDB).filter(NotificationDB.user_id == current_user.id, NotificationDB.is_read == False).update({"is_read": True})
    db.commit()
    return {"status": "all_read"}


@router.delete("/notifications/{notification_id}")
async def delete_notification(notification_id: str, current_user: UserDB = Depends(get_current_user), db: Session = Depends(get_db)):
    n = db.query(NotificationDB).filter(NotificationDB.id == notification_id, NotificationDB.user_id == current_user.id).first()
    if not n:
        raise HTTPException(status_code=404, detail="Notification not found")
    db.delete(n)
    db.commit()
    return {"deleted": True}

