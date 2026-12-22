"""Booking creation and history endpoints with idempotency."""

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from agents.booking_agent import verify_and_create_booking
from database.database import get_db
from database.models import Booking, Trip
from schemas.booking import BookingCreateIn

router = APIRouter(prefix="/api/bookings", tags=["Bookings"])


def _serialize_booking(b: Booking):
    return {
        "id": b.id,
        "trip_id": b.trip_id,
        "idempotency_key": b.idempotency_key,
        "booking_reference": b.booking_reference,
        "transport_id": b.transport_id,
        "hotel_id": b.hotel_id,
        "transport_summary": b.transport_summary,
        "hotel_summary": b.hotel_summary,
        "travellers": b.travellers,
        "total_cost_inr": b.total_cost_inr,
        "status": b.status,
        "mode": b.mode,
        "user_approved": b.user_approved,
        "notes": b.notes,
        "created_at": b.created_at.isoformat() if b.created_at else "",
    }


@router.post("/create", status_code=201)
async def create_booking(payload: BookingCreateIn, db: Session = Depends(get_db)):
    trip = db.query(Trip).filter(Trip.id == payload.trip_id).first()
    if not trip:
        raise HTTPException(status_code=404, detail="Trip not found")

    res = verify_and_create_booking(
        db=db,
        trip=trip,
        transport_id=payload.transport_id,
        hotel_id=payload.hotel_id,
        idempotency_key=payload.idempotency_key,
        user_approved=payload.user_approved,
        notes=payload.notes or "",
    )
    if "error" in res:
        raise HTTPException(status_code=400, detail=res["error"])

    out = _serialize_booking(res["booking"])
    out["idempotent_hit"] = res["idempotent_hit"]
    return out


@router.get("")
async def list_bookings(db: Session = Depends(get_db)):
    items = db.query(Booking).order_by(Booking.created_at.desc()).all()
    return [_serialize_booking(b) for b in items]


@router.get("/{booking_id}")
async def get_booking(booking_id: str, db: Session = Depends(get_db)):
    b = db.query(Booking).filter(Booking.id == booking_id).first()
    if not b:
        raise HTTPException(status_code=404, detail="Booking not found")
    return _serialize_booking(b)

