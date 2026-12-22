"""User-scoped Trips & Itinerary REST routes."""

from __future__ import annotations

from datetime import datetime, timedelta
import json
import uuid
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from ..auth.service import get_current_user
from ..database import ItineraryActivityDB, NotificationDB, TripDB, UserDB, get_db
from ..models.schemas import TripPlanRequest
from ..services import currency_service, guide_service, navigation_service, weather_service

router = APIRouter(prefix="/api", tags=["Trips & Itinerary"])


class TripCreateIn(BaseModel):
    origin: str = Field(..., min_length=1)
    destination: str = Field(..., min_length=1)
    start_date: str
    end_date: str
    budget: float = Field(..., gt=0)
    travellers: int = Field(default=1, ge=1, le=20)
    preferences: List[str] = Field(default_factory=lambda: ["culture", "food"])
    preferred_transport: str = "flight"
    accommodation_preference: str = "budget hotel"
    special_requirements: str = ""
    title: Optional[str] = None


class TripUpdateIn(BaseModel):
    title: Optional[str] = None
    status: Optional[str] = None
    budget: Optional[float] = None
    travellers: Optional[int] = None


class ActivityIn(BaseModel):
    day: int = Field(default=1, ge=1, le=15)
    period: str = "morning"
    activity: str = Field(..., min_length=1)
    category: str = "sightseeing"
    description: str = ""
    location: str = ""
    lat: float = 1.2897
    lng: float = 103.8501
    start_time: str = "09:00"
    end_time: str = "11:30"
    duration_hours: float = 2.5
    opening_hours: str = "09:00 - 20:00"
    estimated_cost: float = 0.0
    is_outdoor: bool = True
    indoor_alternative: str = "Local Museum / Indoor Market"
    image_url: str = ""


class OptimizeItineraryIn(BaseModel):
    trip_id: str
    day: Optional[int] = None
    activity_ids: Optional[List[str]] = None
    adapt_rain: bool = False


def pick_location_image(activity_name: str, destination: str, category: str) -> str:
    text = f"{activity_name} {destination}".lower()
    mapping = [
        ("merlion", "https://images.unsplash.com/photo-1525625293386-3f8f99389edd?auto=format&fit=crop&w=800&q=80"),
        ("marina bay", "https://images.unsplash.com/photo-1525625293386-3f8f99389edd?auto=format&fit=crop&w=800&q=80"),
        ("chinatown", "https://images.unsplash.com/photo-1565967511849-76a60a516170?auto=format&fit=crop&w=800&q=80"),
        ("gardens by the bay", "https://images.unsplash.com/photo-1508964942454-1a56651d54ac?auto=format&fit=crop&w=800&q=80"),
        ("supertree", "https://images.unsplash.com/photo-1508964942454-1a56651d54ac?auto=format&fit=crop&w=800&q=80"),
        ("little india", "https://images.unsplash.com/photo-1574227492706-f65b24c3688a?auto=format&fit=crop&w=800&q=80"),
        ("artscience", "https://images.unsplash.com/photo-1555217851-6141535bd771?auto=format&fit=crop&w=800&q=80"),
        ("sentosa", "https://images.unsplash.com/photo-1565967511849-76a60a516170?auto=format&fit=crop&w=800&q=80"),
        ("changi", "https://images.unsplash.com/photo-1583248369069-9d91f1640fe6?auto=format&fit=crop&w=800&q=80"),
        ("amber fort", "https://images.unsplash.com/photo-1599661046289-e31897846e41?auto=format&fit=crop&w=800&q=80"),
        ("hawa mahal", "https://images.unsplash.com/photo-1477587458883-47145ed94245?auto=format&fit=crop&w=800&q=80"),
        ("city palace", "https://images.unsplash.com/photo-1603262110263-fb0112e7cc33?auto=format&fit=crop&w=800&q=80"),
        ("jaipur", "https://images.unsplash.com/photo-1477587458883-47145ed94245?auto=format&fit=crop&w=800&q=80"),
        ("aguada", "https://images.unsplash.com/photo-1512343879784-a960bf40e7f2?auto=format&fit=crop&w=800&q=80"),
        ("bom jesus", "https://images.unsplash.com/photo-1587922546307-776227941871?auto=format&fit=crop&w=800&q=80"),
        ("baga", "https://images.unsplash.com/photo-1507525428034-b723cf961d3e?auto=format&fit=crop&w=800&q=80"),
        ("goa", "https://images.unsplash.com/photo-1512343879784-a960bf40e7f2?auto=format&fit=crop&w=800&q=80"),
        ("ooty", "https://images.unsplash.com/photo-1589308078059-be1415eab4c3?auto=format&fit=crop&w=800&q=80"),
    ]
    for key, url in mapping:
        if key in text:
            return url
    cat_map = {
        "museum": "https://images.unsplash.com/photo-1554907984-15263bfd63bd?auto=format&fit=crop&w=800&q=80",
        "food": "https://images.unsplash.com/photo-1504674900247-0877df9cc836?auto=format&fit=crop&w=800&q=80",
        "nature": "https://images.unsplash.com/photo-1441974231531-c6227db76b6e?auto=format&fit=crop&w=800&q=80",
        "shopping": "https://images.unsplash.com/photo-1555529669-e69e7aa0ba9a?auto=format&fit=crop&w=800&q=80",
        "culture": "https://images.unsplash.com/photo-1548013146-72479768bada?auto=format&fit=crop&w=800&q=80",
    }
    return cat_map.get(category.lower(), "https://images.unsplash.com/photo-1469854523086-cc02fe5d8800?auto=format&fit=crop&w=800&q=80")


def serialize_activity(a: ItineraryActivityDB) -> dict:
    return {
        "id": a.id,
        "trip_id": a.trip_id,
        "day": a.day,
        "period": a.period,
        "activity": a.activity,
        "category": a.category,
        "description": a.description,
        "location": a.location,
        "lat": a.lat,
        "lng": a.lng,
        "start_time": a.start_time,
        "end_time": a.end_time,
        "duration_hours": a.duration_hours,
        "opening_hours": a.opening_hours,
        "estimated_cost": a.estimated_cost,
        "distance_from_prev_km": a.distance_from_prev_km,
        "travel_time_min": a.travel_time_min,
        "is_outdoor": a.is_outdoor,
        "weather_flagged": a.weather_flagged,
        "indoor_alternative": a.indoor_alternative,
        "image_url": a.image_url,
        "sequence": a.sequence,
        "data_label": a.data_label,
    }


def serialize_trip(t: TripDB, db: Session) -> dict:
    acts = (
        db.query(ItineraryActivityDB)
        .filter(ItineraryActivityDB.trip_id == t.id)
        .order_by(ItineraryActivityDB.day, ItineraryActivityDB.sequence)
        .all()
    )
    return {
        "id": t.id,
        "user_id": t.user_id,
        "title": t.title,
        "origin": t.origin,
        "destination": t.destination,
        "start_date": t.start_date,
        "end_date": t.end_date,
        "budget": t.budget,
        "travellers": t.travellers,
        "preferences": json.loads(t.preferences_json or "[]"),
        "preferred_transport": t.preferred_transport,
        "accommodation_preference": t.accommodation_preference,
        "special_requirements": t.special_requirements,
        "status": t.status,
        "currency_code": t.currency_code,
        "exchange_rate_to_inr": t.exchange_rate_to_inr,
        "exchange_rate_label": t.exchange_rate_label,
        "summary": t.summary,
        "budget_breakdown": json.loads(t.budget_breakdown_json or "{}"),
        "transport_options": json.loads(t.transport_options_json or "[]"),
        "accommodation_options": json.loads(t.accommodation_options_json or "[]"),
        "tips": json.loads(t.tips_json or "[]"),
        "data_label": t.data_label,
        "itinerary": [serialize_activity(a) for a in acts],
        "created_at": t.created_at.isoformat() if t.created_at else "",
    }


async def generate_and_store_trip(req: TripCreateIn, user: UserDB, db: Session) -> dict:
    try:
        d1 = datetime.strptime(req.start_date, "%Y-%m-%d")
        d2 = datetime.strptime(req.end_date, "%Y-%m-%d")
        num_days = max(1, min(10, (d2 - d1).days + 1))
    except Exception:
        num_days = 3

    nights = max(1, num_days - 1)
    curr = currency_service.infer_currency_for_destination(req.destination)
    fx = await currency_service.convert_currency(1.0, curr, "INR")
    guide = await guide_service.get_travel_guide(req.destination)
    weather = await weather_service.get_weather_forecast(req.destination)

    total = req.budget
    is_intl = curr != "INR"
    t_cost = round(total * (0.38 if is_intl else 0.25), 0)
    a_cost = round(total * (0.28 if is_intl else 0.30), 0)
    f_cost = round(total * 0.16, 0)
    s_cost = round(total * 0.10, 0)
    l_cost = round(total * 0.05, 0)
    b_cost = round(total * 0.03, 0)
    est_total = t_cost + a_cost + f_cost + s_cost + l_cost + b_cost

    breakdown = {
        "transport_inr": t_cost,
        "accommodation_inr": a_cost,
        "food_inr": f_cost,
        "sightseeing_inr": s_cost,
        "local_transit_inr": l_cost,
        "buffer_inr": b_cost,
        "total_estimated_inr": est_total,
        "within_budget": est_total <= total * 1.02,
        "data_label": "Estimated",
    }

    trip_id = f"trip-{uuid.uuid4().hex[:8]}"
    trip = TripDB(
        id=trip_id,
        user_id=user.id,
        title=req.title or f"{num_days}-Day {req.destination} Trip",
        origin=req.origin,
        destination=req.destination,
        start_date=req.start_date,
        end_date=req.end_date,
        budget=req.budget,
        travellers=req.travellers,
        preferences_json=json.dumps(req.preferences),
        preferred_transport=req.preferred_transport,
        accommodation_preference=req.accommodation_preference,
        special_requirements=req.special_requirements,
        status="upcoming",
        currency_code=curr,
        exchange_rate_to_inr=fx.rate,
        exchange_rate_label=fx.data_label,
        summary=f"{num_days}-day {req.destination} plan from {req.origin} for {req.travellers} traveller(s) within ₹{int(total):,} (Est. ₹{int(est_total):,}).",
        budget_breakdown_json=json.dumps(breakdown),
        transport_options_json=json.dumps([
            {"mode": req.preferred_transport.title(), "provider_example": f"{req.origin} → {req.destination} (Demo)", "estimated_cost_inr": t_cost, "duration_text": "4h 15m" if is_intl else "2h 30m", "booking_url": f"https://www.google.com/travel/flights?q={req.origin}+to+{req.destination}", "data_label": "Demo"}
        ]),
        accommodation_options_json=json.dumps([
            {"name": f"{req.destination} Central {req.accommodation_preference.title()} (Demo)", "tier": req.accommodation_preference, "nightly_inr": round(a_cost / nights, 0), "total_inr": a_cost, "area": "City Centre", "booking_url": f"https://www.booking.com/searchresults.html?ss={req.destination}", "data_label": "Demo"}
        ]),
        tips_json=json.dumps(guide.tips_and_customs),
        data_label="Estimated",
    )
    db.add(trip)

    periods = [("morning", "09:00", "11:30"), ("afternoon", "13:30", "16:30"), ("evening", "17:30", "20:00")]
    places = guide.attractions
    idx = 0
    for day in range(1, num_days + 1):
        day_w = weather.daily[day - 1] if day - 1 < len(weather.daily) else weather.current
        prev_lat, prev_lng = None, None
        for seq, (period, st, et) in enumerate(periods, start=1):
            p = places[idx % len(places)]
            idx += 1
            dist = 0.0 if prev_lat is None else navigation_service.haversine_km(prev_lat, prev_lng, p.lat, p.lng)
            tmin = 0 if dist == 0 else max(6, int(round((dist / 24.0) * 60)))
            prev_lat, prev_lng = p.lat, p.lng
            db.add(ItineraryActivityDB(
                id=f"act-{uuid.uuid4().hex[:8]}",
                trip_id=trip_id,
                day=day,
                period=period,
                activity=p.name,
                category=p.category,
                description=p.description,
                location=p.address or req.destination,
                lat=p.lat,
                lng=p.lng,
                start_time=st,
                end_time=et,
                duration_hours=2.5,
                opening_hours=p.opening_hours or "09:00 - 20:00",
                estimated_cost=round(p.estimated_cost_inr * req.travellers, 0),
                distance_from_prev_km=dist,
                travel_time_min=tmin,
                is_outdoor=p.is_outdoor,
                weather_flagged=bool(day_w.is_rainy and p.is_outdoor),
                indoor_alternative="Local Heritage Museum / Covered Market",
                image_url=pick_location_image(p.name, req.destination, p.category),
                sequence=seq,
                data_label="Estimated",
            ))

    db.add(NotificationDB(
        id=f"ntf-{uuid.uuid4().hex[:8]}",
        user_id=user.id,
        trip_id=trip_id,
        title=f"Trip planned: {req.origin} → {req.destination}",
        message=f"Departure on {req.start_date}. Review itinerary and book transport/stays.",
        category="departure",
        priority="info",
        scheduled_at=req.start_date,
    ))
    db.commit()
    db.refresh(trip)
    return serialize_trip(trip, db)


@router.get("/trips")
async def list_trips(current_user: UserDB = Depends(get_current_user), db: Session = Depends(get_db)):
    trips = db.query(TripDB).filter(TripDB.user_id == current_user.id).order_by(TripDB.created_at.desc()).all()
    return [serialize_trip(t, db) for t in trips]


@router.post("/trips", status_code=status.HTTP_201_CREATED)
async def create_trip(req: TripCreateIn, current_user: UserDB = Depends(get_current_user), db: Session = Depends(get_db)):
    return await generate_and_store_trip(req, current_user, db)


@router.post("/agent/plan-trip", status_code=status.HTTP_201_CREATED)
async def agent_plan_trip(req: TripCreateIn, current_user: UserDB = Depends(get_current_user), db: Session = Depends(get_db)):
    return await generate_and_store_trip(req, current_user, db)


@router.get("/trips/{trip_id}")
async def get_trip(trip_id: str, current_user: UserDB = Depends(get_current_user), db: Session = Depends(get_db)):
    t = db.query(TripDB).filter(TripDB.id == trip_id, TripDB.user_id == current_user.id).first()
    if not t:
        raise HTTPException(status_code=404, detail="Trip not found")
    return serialize_trip(t, db)


@router.put("/trips/{trip_id}")
async def update_trip(trip_id: str, req: TripUpdateIn, current_user: UserDB = Depends(get_current_user), db: Session = Depends(get_db)):
    t = db.query(TripDB).filter(TripDB.id == trip_id, TripDB.user_id == current_user.id).first()
    if not t:
        raise HTTPException(status_code=404, detail="Trip not found")
    if req.title is not None:
        t.title = req.title
    if req.status in ("upcoming", "ongoing", "completed", "cancelled"):
        t.status = req.status
    if req.budget is not None:
        t.budget = req.budget
    if req.travellers is not None:
        t.travellers = req.travellers
    db.commit()
    return serialize_trip(t, db)


@router.delete("/trips/{trip_id}")
async def delete_trip(trip_id: str, current_user: UserDB = Depends(get_current_user), db: Session = Depends(get_db)):
    t = db.query(TripDB).filter(TripDB.id == trip_id, TripDB.user_id == current_user.id).first()
    if not t:
        raise HTTPException(status_code=404, detail="Trip not found")
    db.delete(t)
    db.commit()
    return {"deleted": True}


@router.get("/trips/{trip_id}/itinerary")
async def get_trip_itinerary(trip_id: str, current_user: UserDB = Depends(get_current_user), db: Session = Depends(get_db)):
    t = db.query(TripDB).filter(TripDB.id == trip_id, TripDB.user_id == current_user.id).first()
    if not t:
        raise HTTPException(status_code=404, detail="Trip not found")
    acts = db.query(ItineraryActivityDB).filter(ItineraryActivityDB.trip_id == t.id).order_by(ItineraryActivityDB.day, ItineraryActivityDB.sequence).all()
    return [serialize_activity(a) for a in acts]


@router.post("/trips/{trip_id}/itinerary", status_code=status.HTTP_201_CREATED)
async def add_activity(trip_id: str, req: ActivityIn, current_user: UserDB = Depends(get_current_user), db: Session = Depends(get_db)):
    t = db.query(TripDB).filter(TripDB.id == trip_id, TripDB.user_id == current_user.id).first()
    if not t:
        raise HTTPException(status_code=404, detail="Trip not found")
    existing = db.query(ItineraryActivityDB).filter(ItineraryActivityDB.trip_id == t.id, ItineraryActivityDB.day == req.day).all()
    act = ItineraryActivityDB(
        id=f"act-{uuid.uuid4().hex[:8]}",
        trip_id=t.id,
        sequence=len(existing) + 1,
        **req.model_dump(),
    )
    db.add(act)
    db.commit()
    db.refresh(act)
    return serialize_activity(act)


@router.put("/itinerary/{activity_id}")
async def update_activity(activity_id: str, req: ActivityIn, current_user: UserDB = Depends(get_current_user), db: Session = Depends(get_db)):
    act = db.query(ItineraryActivityDB).filter(ItineraryActivityDB.id == activity_id).first()
    if not act:
        raise HTTPException(status_code=404, detail="Activity not found")
    trip = db.query(TripDB).filter(TripDB.id == act.trip_id, TripDB.user_id == current_user.id).first()
    if not trip:
        raise HTTPException(status_code=403, detail="Not authorized")
    for k, v in req.model_dump().items():
        setattr(act, k, v)
    db.commit()
    db.refresh(act)
    return serialize_activity(act)


@router.delete("/itinerary/{activity_id}")
async def delete_activity(activity_id: str, current_user: UserDB = Depends(get_current_user), db: Session = Depends(get_db)):
    act = db.query(ItineraryActivityDB).filter(ItineraryActivityDB.id == activity_id).first()
    if not act:
        raise HTTPException(status_code=404, detail="Activity not found")
    trip = db.query(TripDB).filter(TripDB.id == act.trip_id, TripDB.user_id == current_user.id).first()
    if not trip:
        raise HTTPException(status_code=403, detail="Not authorized")
    db.delete(act)
    db.commit()
    return {"deleted": True}


@router.post("/itinerary/optimize")
async def optimize_itinerary(req: OptimizeItineraryIn, current_user: UserDB = Depends(get_current_user), db: Session = Depends(get_db)):
    t = db.query(TripDB).filter(TripDB.id == req.trip_id, TripDB.user_id == current_user.id).first()
    if not t:
        raise HTTPException(status_code=404, detail="Trip not found")

    acts = db.query(ItineraryActivityDB).filter(ItineraryActivityDB.trip_id == t.id).order_by(ItineraryActivityDB.day, ItineraryActivityDB.sequence).all()
    if req.adapt_rain:
        target_day = req.day or 2
        for a in acts:
            if a.day == target_day and a.is_outdoor:
                a.activity = f"{a.indoor_alternative or 'Indoor Museum'} (Rain Backup)"
                a.is_outdoor = False
                a.weather_flagged = False
        db.add(NotificationDB(
            id=f"ntf-{uuid.uuid4().hex[:8]}",
            user_id=current_user.id,
            trip_id=t.id,
            title=f"Day {target_day} itinerary adapted for rain",
            message=f"Outdoor stops on Day {target_day} were swapped to indoor alternatives.",
            category="itinerary",
            priority="warning",
        ))
    elif req.day and req.activity_ids:
        day_acts = {a.id: a for a in acts if a.day == req.day}
        for idx, aid in enumerate(req.activity_ids, start=1):
            if aid in day_acts:
                day_acts[aid].sequence = idx
    else:
        # Geographic nearest-neighbor per day
        days_set = sorted({a.day for a in acts})
        for d in days_set:
            rem = [a for a in acts if a.day == d]
            if len(rem) <= 1:
                continue
            ordered = [rem.pop(0)]
            while rem:
                last = ordered[-1]
                ni = min(range(len(rem)), key=lambda i: navigation_service.haversine_km(last.lat, last.lng, rem[i].lat, rem[i].lng))
                ordered.append(rem.pop(ni))
            for idx, a in enumerate(ordered, start=1):
                a.sequence = idx
                if idx == 1:
                    a.distance_from_prev_km = 0.0
                    a.travel_time_min = 0
                else:
                    prev = ordered[idx - 2]
                    dist = navigation_service.haversine_km(prev.lat, prev.lng, a.lat, a.lng)
                    a.distance_from_prev_km = dist
                    a.travel_time_min = max(5, int(round((dist / 24.0) * 60)))

    db.commit()
    return serialize_trip(t, db)

