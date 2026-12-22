"""Itinerary retrieval endpoint."""

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from database.database import get_db
from database.models import ItineraryItem, Trip

router = APIRouter(prefix="/api/itinerary", tags=["Itinerary"])


@router.get("/{trip_id}")
async def get_itinerary(trip_id: str, db: Session = Depends(get_db)):
    trip = db.query(Trip).filter(Trip.id == trip_id).first()
    if not trip:
        raise HTTPException(status_code=404, detail="Trip not found")
    items = (
        db.query(ItineraryItem)
        .filter(ItineraryItem.trip_id == trip.id)
        .order_by(ItineraryItem.day_number, ItineraryItem.slot_order)
        .all()
    )
    return items

