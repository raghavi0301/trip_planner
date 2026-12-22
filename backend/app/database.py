"""SQLAlchemy SQLite database & ORM models for TravelMate AI."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
import json
import uuid
import bcrypt
from sqlalchemy import Boolean, Column, DateTime, Float, ForeignKey, Integer, String, Text, create_engine
from sqlalchemy.orm import declarative_base, sessionmaker

from .config import get_settings

settings = get_settings()
connect_args = {"check_same_thread": False} if settings.database_url.startswith("sqlite") else {}
engine = create_engine(settings.database_url, connect_args=connect_args)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()


def utcnow():
    return datetime.now(timezone.utc)


class UserDB(Base):
    __tablename__ = "users"
    id = Column(String, primary_key=True, index=True)
    name = Column(String, nullable=False)
    email = Column(String, unique=True, index=True, nullable=False)
    phone = Column(String, default="")
    password_hash = Column(String, nullable=False)
    dob = Column(String, default="")
    gender = Column(String, default="")
    nationality = Column(String, default="Indian")
    profile_image = Column(String, default="")
    preferred_language = Column(String, default="en")
    membership_status = Column(String, default="Explorer Plus")
    preferences_json = Column(Text, default="{}")
    notification_prefs_json = Column(Text, default="{}")
    privacy_prefs_json = Column(Text, default="{}")
    theme = Column(String, default="light")
    created_at = Column(DateTime, default=utcnow)


class TripDB(Base):
    __tablename__ = "trips"
    id = Column(String, primary_key=True, index=True)
    user_id = Column(String, ForeignKey("users.id"), index=True, nullable=False)
    title = Column(String, nullable=False)
    origin = Column(String, nullable=False)
    destination = Column(String, nullable=False)
    start_date = Column(String, nullable=False)
    end_date = Column(String, nullable=False)
    budget = Column(Float, nullable=False)
    travellers = Column(Integer, default=1)
    preferences_json = Column(Text, default="[]")
    preferred_transport = Column(String, default="flight")
    accommodation_preference = Column(String, default="budget hotel")
    special_requirements = Column(Text, default="")
    status = Column(String, default="upcoming")  # upcoming | ongoing | completed | cancelled
    currency_code = Column(String, default="SGD")
    exchange_rate_to_inr = Column(Float, default=62.8)
    exchange_rate_label = Column(String, default="Demo")
    summary = Column(Text, default="")
    budget_breakdown_json = Column(Text, default="{}")
    transport_options_json = Column(Text, default="[]")
    accommodation_options_json = Column(Text, default="[]")
    tips_json = Column(Text, default="[]")
    data_label = Column(String, default="Estimated")
    created_at = Column(DateTime, default=utcnow)


class ItineraryActivityDB(Base):
    __tablename__ = "itineraries"
    id = Column(String, primary_key=True, index=True)
    trip_id = Column(String, ForeignKey("trips.id", ondelete="CASCADE"), index=True, nullable=False)
    day = Column(Integer, nullable=False)
    period = Column(String, default="morning")  # morning | afternoon | evening
    activity = Column(String, nullable=False)
    category = Column(String, default="sightseeing")
    description = Column(Text, default="")
    location = Column(String, default="")
    lat = Column(Float, default=1.2897)
    lng = Column(Float, default=103.8501)
    start_time = Column(String, default="09:00")
    end_time = Column(String, default="12:00")
    duration_hours = Column(Float, default=2.5)
    opening_hours = Column(String, default="09:00 - 20:00")
    estimated_cost = Column(Float, default=0.0)
    distance_from_prev_km = Column(Float, default=0.0)
    travel_time_min = Column(Integer, default=0)
    is_outdoor = Column(Boolean, default=True)
    weather_flagged = Column(Boolean, default=False)
    indoor_alternative = Column(String, default="")
    image_url = Column(String, default="")
    sequence = Column(Integer, default=1)
    data_label = Column(String, default="Estimated")


class BookingDB(Base):
    __tablename__ = "bookings"
    id = Column(String, primary_key=True, index=True)
    user_id = Column(String, ForeignKey("users.id"), index=True, nullable=False)
    trip_id = Column(String, ForeignKey("trips.id"), nullable=True)
    booking_type = Column(String, nullable=False)  # flight | train | bus | hotel | other
    provider = Column(String, nullable=False)
    title = Column(String, nullable=False)
    reference = Column(String, default="MANUAL-REF")
    source_location = Column(String, default="")
    destination_location = Column(String, default="")
    departure = Column(String, default="")
    arrival = Column(String, default="")
    booking_date = Column(String, nullable=False)
    passenger_details = Column(String, default="")
    amount = Column(Float, default=0.0)
    payment_status = Column(String, default="Pending")
    status = Column(String, default="Booked (manually recorded)")  # Pending | Booked (manually recorded) | Confirmed | Cancelled | Completed
    source = Column(String, default="Manually added")
    check_in_info = Column(String, default="")
    cancellation_info = Column(String, default="Check provider policy before cancelling.")
    external_url = Column(String, default="")
    notes = Column(Text, default="")
    created_at = Column(DateTime, default=utcnow)


class ExpenseDB(Base):
    __tablename__ = "expenses"
    id = Column(String, primary_key=True, index=True)
    user_id = Column(String, ForeignKey("users.id"), index=True, nullable=False)
    trip_id = Column(String, ForeignKey("trips.id"), index=True, nullable=True)
    category = Column(String, nullable=False)  # food | transport | accommodation | shopping | entertainment | other
    amount = Column(Float, nullable=False)
    currency = Column(String, default="INR")
    inr_amount = Column(Float, nullable=False)
    exchange_rate = Column(Float, default=1.0)
    rate_label = Column(String, default="Live")
    description = Column(String, nullable=False)
    date = Column(String, nullable=False)
    created_at = Column(DateTime, default=utcnow)


class NotificationDB(Base):
    __tablename__ = "notifications"
    id = Column(String, primary_key=True, index=True)
    user_id = Column(String, ForeignKey("users.id"), index=True, nullable=False)
    trip_id = Column(String, nullable=True)
    booking_id = Column(String, nullable=True)
    title = Column(String, nullable=False)
    message = Column(Text, nullable=False)
    category = Column(String, default="activity")  # weather | budget | flight | train | bus | hotel_checkin | hotel_checkout | itinerary | activity | departure | booking
    priority = Column(String, default="info")  # info | warning | important
    is_read = Column(Boolean, default=False)
    scheduled_at = Column(String, default="")
    created_at = Column(DateTime, default=utcnow)


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def init_db_and_seed() -> None:
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        demo_email = "demo@travelmate.ai"
        existing = db.query(UserDB).filter(UserDB.email == demo_email).first()
        if existing:
            return

        pw_hash = bcrypt.hashpw("Demo@1234".encode("utf-8"), bcrypt.gensalt()).decode("utf-8")
        user_id = "usr-demo-001"
        demo_user = UserDB(
            id=user_id,
            name="Aarav Sharma",
            email=demo_email,
            phone="+91 98765 43210",
            password_hash=pw_hash,
            nationality="Indian",
            preferred_language="en",
            membership_status="Explorer Plus",
            preferences_json=json.dumps({
                "preferred_destinations": ["Singapore", "Goa", "Jaipur"],
                "budget_category": "Budget-Smart",
                "preferred_transportation": "flight",
                "accommodation_preferences": "budget hotel",
                "food_preferences": "Local & Veg-friendly",
                "travel_interests": ["culture", "food", "nature"],
                "travel_companions": "Friends / Family",
                "accessibility_requirements": "None",
            }),
            notification_prefs_json=json.dumps({"weather": True, "budget": True, "bookings": True, "push_available": False}),
            privacy_prefs_json=json.dumps({"profile_visible": False, "share_analytics": True}),
            theme="light",
        )
        db.add(demo_user)

        today = datetime.now()
        dep = (today + timedelta(days=2)).strftime("%Y-%m-%d")
        ret = (today + timedelta(days=4)).strftime("%Y-%m-%d")
        trip_id = "trip-demo-sg"
        demo_trip = TripDB(
            id=trip_id,
            user_id=user_id,
            title="3-Day Singapore Budget Explorer",
            origin="Chennai",
            destination="Singapore",
            start_date=dep,
            end_date=ret,
            budget=30000.0,
            travellers=1,
            preferences_json=json.dumps(["culture", "food", "nature"]),
            preferred_transport="flight",
            accommodation_preference="budget hotel",
            status="upcoming",
            currency_code="SGD",
            exchange_rate_to_inr=62.8,
            exchange_rate_label="Demo",
            summary="3-day Singapore plan from Chennai within ₹30,000 (Est. ₹29,100).",
            budget_breakdown_json=json.dumps({
                "transport_inr": 11400,
                "accommodation_inr": 8400,
                "food_inr": 4800,
                "sightseeing_inr": 3000,
                "local_transit_inr": 1500,
                "buffer_inr": 900,
                "total_estimated_inr": 29100,
                "within_budget": True,
                "data_label": "Estimated",
            }),
            transport_options_json=json.dumps([
                {"mode": "Flight", "provider_example": "IndiGo / Air India Express (Demo)", "estimated_cost_inr": 11400, "duration_text": "4h 15m", "booking_url": "https://www.google.com/travel/flights?q=Chennai+to+Singapore", "data_label": "Demo"}
            ]),
            accommodation_options_json=json.dumps([
                {"name": "Chinatown Pod & Budget Stay (Demo)", "tier": "budget hotel", "nightly_inr": 4200, "total_inr": 8400, "area": "Chinatown", "booking_url": "https://www.booking.com/searchresults.html?ss=Singapore", "data_label": "Demo"}
            ]),
            tips_json=json.dumps(["Use SimplyGo / EZ-Link for MRT", "Eat at Maxwell & Tekka hawker centres"]),
            data_label="Estimated",
        )
        db.add(demo_trip)

        # Past completed trip
        db.add(TripDB(
            id="trip-demo-goa",
            user_id=user_id,
            title="Goa Weekend Escape",
            origin="Bengaluru",
            destination="Goa",
            start_date=(today - timedelta(days=35)).strftime("%Y-%m-%d"),
            end_date=(today - timedelta(days=32)).strftime("%Y-%m-%d"),
            budget=15000.0,
            travellers=2,
            status="completed",
            currency_code="INR",
            exchange_rate_to_inr=1.0,
            summary="Completed 3-day Goa coastal heritage trip.",
            budget_breakdown_json=json.dumps({"total_estimated_inr": 13800, "within_budget": True}),
            data_label="Estimated",
        ))

        activities = [
            ("act-1", 1, "morning", "Merlion Park & Marina Bay", "sightseeing", "Iconic waterfront walk.", "Marina Bay", 1.2868, 103.8545, "09:00", "11:30", 2.5, "Open 24h", 0, 0.0, 0, True, "ArtScience Museum", "https://images.unsplash.com/photo-1525625293386-3f8f99389edd?auto=format&fit=crop&w=800&q=80", 1),
            ("act-2", 1, "afternoon", "Chinatown & Maxwell Food Centre", "food", "Heritage shophouses and hawker lunch.", "Chinatown", 1.2815, 103.8443, "13:00", "15:30", 2.5, "08:00 - 21:00", 500, 1.4, 8, False, "Chinatown Heritage Centre", "https://images.unsplash.com/photo-1565967511849-76a60a516170?auto=format&fit=crop&w=800&q=80", 2),
            ("act-3", 1, "evening", "Gardens by the Bay Supertrees", "nature", "Evening light show at Supertree Grove.", "Marina South", 1.2816, 103.8636, "17:30", "20:00", 2.5, "05:00 - 02:00", 1200, 2.1, 10, True, "Cloud Forest Conservatory", "https://images.unsplash.com/photo-1508964942454-1a56651d54ac?auto=format&fit=crop&w=800&q=80", 3),
            ("act-4", 2, "morning", "Little India & Tekka Market", "culture", "Vibrant temples and South Indian breakfast.", "Little India", 1.3066, 103.8518, "09:00", "11:30", 2.5, "07:00 - 21:00", 400, 0.0, 0, True, "Indian Heritage Centre", "https://images.unsplash.com/photo-1574227492706-f65b24c3688a?auto=format&fit=crop&w=800&q=80", 1),
            ("act-5", 2, "afternoon", "ArtScience Museum", "museum", "Interactive digital art exhibitions.", "Marina Bay Sands", 1.2863, 103.8593, "13:30", "16:30", 3.0, "10:00 - 19:00", 1600, 2.4, 12, False, "National Gallery Singapore", "https://images.unsplash.com/photo-1555217851-6141535bd771?auto=format&fit=crop&w=800&q=80", 2),
        ]
        for a in activities:
            db.add(ItineraryActivityDB(
                id=a[0], trip_id=trip_id, day=a[1], period=a[2], activity=a[3], category=a[4],
                description=a[5], location=a[6], lat=a[7], lng=a[8], start_time=a[9], end_time=a[10],
                duration_hours=a[11], opening_hours=a[12], estimated_cost=a[13], distance_from_prev_km=a[14],
                travel_time_min=a[15], is_outdoor=a[16], indoor_alternative=a[17], image_url=a[18], sequence=a[19],
            ))

        # Upcoming & Completed bookings
        db.add(BookingDB(
            id="bkg-demo-1", user_id=user_id, trip_id=trip_id, booking_type="flight",
            provider="IndiGo Airlines", title="MAA → SIN 6E-1013", reference="MAN-6E1013",
            source_location="Chennai (MAA)", destination_location="Singapore (SIN)",
            departure=f"{dep} 07:30", arrival=f"{dep} 14:15", booking_date=dep,
            passenger_details="Aarav Sharma (1 Adult)", amount=11400.0, payment_status="Recorded",
            status="Booked (manually recorded)", source="Manually added",
            check_in_info="Web check-in opens 24h before departure.", external_url="https://www.goindigo.in/",
        ))
        db.add(BookingDB(
            id="bkg-demo-2", user_id=user_id, trip_id=trip_id, booking_type="hotel",
            provider="Booking.com", title="Chinatown Heritage Pod Stay", reference="MAN-HTL88",
            source_location="Chinatown, Singapore", destination_location="Singapore",
            departure=f"{dep} 14:00", arrival=f"{ret} 11:00", booking_date=dep,
            passenger_details="1 Room · 2 Nights", amount=8400.0, payment_status="Pay at property",
            status="Pending", source="Manually added",
            check_in_info="Check-in at 2:00 PM; carry passport.", external_url="https://www.booking.com/",
        ))
        db.add(BookingDB(
            id="bkg-demo-3", user_id=user_id, trip_id="trip-demo-goa", booking_type="train",
            provider="IRCTC", title="SBC → VSG Vasco Express", reference="MAN-IRCTC42",
            source_location="Bengaluru", destination_location="Goa",
            departure="2026-11-17 19:00", arrival="2026-11-18 07:30", booking_date=(today - timedelta(days=35)).strftime("%Y-%m-%d"),
            passenger_details="Aarav Sharma", amount=1800.0, payment_status="Paid",
            status="Completed", source="Manually added",
        ))

        # Expenses
        db.add(ExpenseDB(
            id="exp-demo-1", user_id=user_id, trip_id=trip_id, category="food",
            amount=18.0, currency="SGD", inr_amount=1130.4, exchange_rate=62.8,
            rate_label="Demo", description="Maxwell Hawker Pre-booked Food Pass", date=today.strftime("%Y-%m-%d"),
        ))
        db.add(ExpenseDB(
            id="exp-demo-2", user_id=user_id, trip_id=trip_id, category="transport",
            amount=1200.0, currency="INR", inr_amount=1200.0, exchange_rate=1.0,
            rate_label="Live", description="Airport Cab Reservation", date=today.strftime("%Y-%m-%d"),
        ))

        # Notifications
        db.add(NotificationDB(
            id="ntf-demo-1", user_id=user_id, trip_id=trip_id, booking_id="bkg-demo-1",
            title="Flight departure approaching",
            message=f"Your Chennai → Singapore flight (MAN-6E1013) is scheduled for {dep} at 07:30. Review check-in details.",
            category="flight", priority="important", is_read=False, scheduled_at=dep,
        ))
        db.add(NotificationDB(
            id="ntf-demo-2", user_id=user_id, trip_id=trip_id, booking_id="bkg-demo-2",
            title="Hotel check-in reminder",
            message=f"Your Chinatown Heritage Pod Stay check-in is on {dep} at 2:00 PM.",
            category="hotel_checkin", priority="info", is_read=False, scheduled_at=dep,
        ))

        db.commit()
    finally:
        db.close()

