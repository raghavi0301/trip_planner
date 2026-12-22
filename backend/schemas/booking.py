"""Pydantic schemas for Bookings and Expenses."""

from typing import Literal, Optional
from pydantic import BaseModel, Field

BookingState = Literal[
    "SEARCHED",
    "SELECTED",
    "PRICE_VERIFIED",
    "PENDING_CONFIRMATION",
    "CONFIRMED",
    "FAILED",
    "CANCELLED",
]


class BookingCreateIn(BaseModel):
    trip_id: str
    transport_id: str
    hotel_id: str
    idempotency_key: str = Field(..., min_length=4)
    user_approved: bool = Field(..., description="Must be True before creating booking")
    notes: Optional[str] = None


class BookingOut(BaseModel):
    id: str
    trip_id: str
    idempotency_key: str
    booking_reference: str
    transport_id: str
    hotel_id: str
    transport_summary: str
    hotel_summary: str
    travellers: int
    total_cost_inr: float
    status: str
    mode: str
    user_approved: bool
    notes: str
    created_at: str

