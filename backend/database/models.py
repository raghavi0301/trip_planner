"""SQLAlchemy ORM models for TripPilot AI."""

from datetime import datetime, timezone
from sqlalchemy import Boolean, Column, DateTime, Float, ForeignKey, Integer, String, Text
from sqlalchemy.orm import relationship

from database.database import Base


def utcnow():
    return datetime.now(timezone.utc)


class User(Base):
    __tablename__ = "users"
    id = Column(String, primary_key=True, index=True)
    name = Column(String, default="Demo Traveller")
    email = Column(String, unique=True, index=True, default="demo@trippilot.ai")
    created_at = Column(DateTime, default=utcnow)


class Trip(Base):
    __tablename__ = "trips"
    id = Column(String, primary_key=True, index=True)
    user_id = Column(String, default="demo-user")
    origin = Column(String, nullable=False)
    destination = Column(String, nullable=False)
    departure_date = Column(String, nullable=False)
    return_date = Column(String, nullable=False)
    duration_days = Column(Integer, default=3)
    travellers = Column(Integer, default=2)
    total_budget_inr = Column(Float, nullable=False)
    strategy = Column(String, default="balanced")  # cheapest | comfortable | balanced
    preferences_json = Column(Text, default="[]")
    accommodation_pref = Column(String, default="budget")
    transport_pref = Column(String, default="any")
    food_pref = Column(String, default="local")
    must_visit_json = Column(Text, default="[]")
    selected_transport_id = Column(String, nullable=True)
    selected_hotel_id = Column(String, nullable=True)
    estimated_total_inr = Column(Float, default=0.0)
    breakdown_json = Column(Text, default="{}")
    optimization_summary = Column(Text, default="")
    status = Column(String, default="PLANNED")
    created_at = Column(DateTime, default=utcnow)

    transport_options = relationship("TransportationOption", back_populates="trip", cascade="all, delete-orphan")
    hotel_options = relationship("HotelOption", back_populates="trip", cascade="all, delete-orphan")
    itinerary_items = relationship("ItineraryItem", back_populates="trip", cascade="all, delete-orphan")
    bookings = relationship("Booking", back_populates="trip", cascade="all, delete-orphan")
    expenses = relationship("Expense", back_populates="trip", cascade="all, delete-orphan")
    agent_logs = relationship("AgentLog", back_populates="trip", cascade="all, delete-orphan")


class TransportationOption(Base):
    __tablename__ = "transportation_options"
    id = Column(String, primary_key=True, index=True)
    trip_id = Column(String, ForeignKey("trips.id"), index=True)
    mode = Column(String, nullable=False)  # bus | train | flight | car
    provider = Column(String, nullable=False)
    route_label = Column(String, nullable=False)
    departure_time = Column(String, nullable=False)
    arrival_time = Column(String, nullable=False)
    duration_hours = Column(Float, nullable=False)
    price_per_person_inr = Column(Float, nullable=False)
    total_roundtrip_inr = Column(Float, nullable=False)
    comfort_score = Column(Float, default=7.0)
    available = Column(Boolean, default=True)
    data_source = Column(String, default="DEMO DATA")  # LIVE DATA | CACHED DATA | DEMO DATA

    trip = relationship("Trip", back_populates="transport_options")


class HotelOption(Base):
    __tablename__ = "hotel_options"
    id = Column(String, primary_key=True, index=True)
    trip_id = Column(String, ForeignKey("trips.id"), index=True)
    name = Column(String, nullable=False)
    tier = Column(String, default="budget")
    price_per_night_inr = Column(Float, nullable=False)
    total_stay_inr = Column(Float, nullable=False)
    rating = Column(Float, default=4.2)
    location = Column(String, nullable=False)
    distance_to_center_km = Column(Float, default=1.5)
    amenities_json = Column(Text, default="[]")
    image_url = Column(String, default="")
    available = Column(Boolean, default=True)
    data_source = Column(String, default="DEMO DATA")

    trip = relationship("Trip", back_populates="hotel_options")


class ItineraryItem(Base):
    __tablename__ = "itinerary_items"
    id = Column(String, primary_key=True, index=True)
    trip_id = Column(String, ForeignKey("trips.id"), index=True)
    day_number = Column(Integer, nullable=False)
    slot_order = Column(Integer, nullable=False)
    time_range = Column(String, nullable=False)
    attraction_name = Column(String, nullable=False)
    category = Column(String, nullable=False)
    description = Column(Text, default="")
    duration_hours = Column(Float, default=2.0)
    transport_mode = Column(String, default="Local Cab / Auto")
    distance_from_prev_km = Column(Float, default=0.0)
    travel_time_min = Column(Integer, default=0)
    estimated_cost_inr = Column(Float, default=0.0)
    food_recommendation = Column(String, default="")
    lat = Column(Float, default=11.4102)
    lng = Column(Float, default=76.6950)
    is_outdoor = Column(Boolean, default=True)
    data_source = Column(String, default="DEMO DATA")

    trip = relationship("Trip", back_populates="itinerary_items")


class Booking(Base):
    __tablename__ = "bookings"
    id = Column(String, primary_key=True, index=True)
    trip_id = Column(String, ForeignKey("trips.id"), index=True)
    idempotency_key = Column(String, unique=True, index=True, nullable=False)
    booking_reference = Column(String, unique=True, index=True, nullable=False)
    transport_id = Column(String, nullable=False)
    hotel_id = Column(String, nullable=False)
    transport_summary = Column(String, nullable=False)
    hotel_summary = Column(String, nullable=False)
    travellers = Column(Integer, default=2)
    total_cost_inr = Column(Float, nullable=False)
    status = Column(String, default="PENDING_CONFIRMATION")
    mode = Column(String, default="SIMULATED")  # LIVE | SIMULATED
    user_approved = Column(Boolean, default=False)
    notes = Column(Text, default="")
    created_at = Column(DateTime, default=utcnow)

    trip = relationship("Trip", back_populates="bookings")


class Expense(Base):
    __tablename__ = "expenses"
    id = Column(String, primary_key=True, index=True)
    trip_id = Column(String, ForeignKey("trips.id"), index=True)
    category = Column(String, nullable=False)
    title = Column(String, nullable=False)
    amount_inr = Column(Float, nullable=False)
    created_at = Column(DateTime, default=utcnow)

    trip = relationship("Trip", back_populates="expenses")


class AgentLog(Base):
    __tablename__ = "agent_logs"
    id = Column(String, primary_key=True, index=True)
    trip_id = Column(String, ForeignKey("trips.id"), index=True)
    agent_name = Column(String, nullable=False)
    step_order = Column(Integer, default=1)
    status = Column(String, default="COMPLETED")  # RUNNING | COMPLETED | FAILED
    current_task = Column(String, nullable=False)
    api_calls_json = Column(Text, default="[]")
    results_count = Column(Integer, default=0)
    decision_summary = Column(Text, default="")
    duration_ms = Column(Integer, default=120)
    created_at = Column(DateTime, default=utcnow)

    trip = relationship("Trip", back_populates="agent_logs")

