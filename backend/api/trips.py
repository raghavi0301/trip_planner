"""Trips, optimization, replanning, and analytics API routes."""

import json
from typing import Any, Dict, List
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from agents.master_agent import execute_dynamic_replan, execute_master_trip_plan
from database.database import get_db
from database.models import AgentLog, Booking, HotelOption, ItineraryItem, TransportationOption, Trip
from optimizer.budget_optimizer import optimize_trip_ortools
from schemas.trip import OptimizeRequest, ReplanRequest, TripPlanInput

router = APIRouter(prefix="/api", tags=["Trips & Analytics"])


def serialize_trip(trip: Trip, db: Session) -> Dict[str, Any]:
    transports = db.query(TransportationOption).filter(TransportationOption.trip_id == trip.id).all()
    hotels = db.query(HotelOption).filter(HotelOption.trip_id == trip.id).all()
    itinerary = (
        db.query(ItineraryItem)
        .filter(ItineraryItem.trip_id == trip.id)
        .order_by(ItineraryItem.day_number, ItineraryItem.slot_order)
        .all()
    )
    logs = (
        db.query(AgentLog)
        .filter(AgentLog.trip_id == trip.id)
        .order_by(AgentLog.step_order)
        .all()
    )

    return {
        "id": trip.id,
        "origin": trip.origin,
        "destination": trip.destination,
        "departure_date": trip.departure_date,
        "return_date": trip.return_date,
        "duration_days": trip.duration_days,
        "travellers": trip.travellers,
        "total_budget_inr": trip.total_budget_inr,
        "strategy": trip.strategy,
        "preferences": json.loads(trip.preferences_json or "[]"),
        "accommodation_pref": trip.accommodation_pref,
        "transport_pref": trip.transport_pref,
        "food_pref": trip.food_pref,
        "must_visit": json.loads(trip.must_visit_json or "[]"),
        "selected_transport_id": trip.selected_transport_id,
        "selected_hotel_id": trip.selected_hotel_id,
        "estimated_total_inr": trip.estimated_total_inr,
        "breakdown": json.loads(trip.breakdown_json or "{}"),
        "optimization_summary": trip.optimization_summary,
        "status": trip.status,
        "created_at": trip.created_at.isoformat() if trip.created_at else "",
        "transport_options": [
            {
                "id": t.id,
                "mode": t.mode,
                "provider": t.provider,
                "route_label": t.route_label,
                "departure_time": t.departure_time,
                "arrival_time": t.arrival_time,
                "duration_hours": t.duration_hours,
                "price_per_person_inr": t.price_per_person_inr,
                "total_roundtrip_inr": t.total_roundtrip_inr,
                "comfort_score": t.comfort_score,
                "available": t.available,
                "data_source": t.data_source,
            }
            for t in transports
        ],
        "hotel_options": [
            {
                "id": h.id,
                "name": h.name,
                "tier": h.tier,
                "price_per_night_inr": h.price_per_night_inr,
                "total_stay_inr": h.total_stay_inr,
                "rating": h.rating,
                "location": h.location,
                "distance_to_center_km": h.distance_to_center_km,
                "amenities": json.loads(h.amenities_json or "[]"),
                "image_url": h.image_url,
                "available": h.available,
                "data_source": h.data_source,
            }
            for h in hotels
        ],
        "itinerary": [
            {
                "id": i.id,
                "day_number": i.day_number,
                "slot_order": i.slot_order,
                "time_range": i.time_range,
                "attraction_name": i.attraction_name,
                "category": i.category,
                "description": i.description,
                "duration_hours": i.duration_hours,
                "transport_mode": i.transport_mode,
                "distance_from_prev_km": i.distance_from_prev_km,
                "travel_time_min": i.travel_time_min,
                "estimated_cost_inr": i.estimated_cost_inr,
                "food_recommendation": i.food_recommendation,
                "lat": i.lat,
                "lng": i.lng,
                "is_outdoor": i.is_outdoor,
                "data_source": i.data_source,
            }
            for i in itinerary
        ],
        "agent_logs": [
            {
                "id": l.id,
                "agent_name": l.agent_name,
                "step_order": l.step_order,
                "status": l.status,
                "current_task": l.current_task,
                "api_calls": json.loads(l.api_calls_json or "[]"),
                "results_count": l.results_count,
                "decision_summary": l.decision_summary,
                "duration_ms": l.duration_ms,
            }
            for l in logs
        ],
    }


@router.post("/trips/plan")
async def plan_trip(payload: TripPlanInput, db: Session = Depends(get_db)):
    res = await execute_master_trip_plan(db, payload)
    trip_data = serialize_trip(res["trip"], db)
    trip_data["combinations"] = res["combinations"]
    trip_data["weather"] = res["weather"]
    trip_data["feasible"] = res["feasible"]
    trip_data["total_duration_ms"] = res["total_duration_ms"]
    return trip_data


@router.post("/trips/optimize")
async def optimize_trip(req: OptimizeRequest, db: Session = Depends(get_db)):
    trip = db.query(Trip).filter(Trip.id == req.trip_id).first()
    if not trip:
        raise HTTPException(status_code=404, detail="Trip not found")

    transports = db.query(TransportationOption).filter(TransportationOption.trip_id == trip.id).all()
    hotels = db.query(HotelOption).filter(HotelOption.trip_id == trip.id).all()
    itinerary = db.query(ItineraryItem).filter(ItineraryItem.trip_id == trip.id).all()

    max_budget = req.max_budget_inr if req.max_budget_inr else trip.total_budget_inr
    opt = optimize_trip_ortools(
        transports=[{"id": t.id, "mode": t.mode, "provider": t.provider, "total_roundtrip_inr": t.total_roundtrip_inr, "comfort_score": t.comfort_score, "available": t.available} for t in transports],
        hotels=[{"id": h.id, "name": h.name, "total_stay_inr": h.total_stay_inr, "rating": h.rating, "available": h.available} for h in hotels],
        attractions=[{"estimated_cost_inr": i.estimated_cost_inr / max(1, trip.travellers)} for i in itinerary],
        max_budget_inr=max_budget,
        duration_days=trip.duration_days,
        travellers=trip.travellers,
        strategy=req.strategy,
        forced_transport_id=req.selected_transport_id,
        forced_hotel_id=req.selected_hotel_id,
    )

    if opt.get("selected_transport") and opt.get("selected_hotel"):
        trip.strategy = req.strategy
        trip.total_budget_inr = max_budget
        trip.selected_transport_id = opt["selected_transport"]["id"]
        trip.selected_hotel_id = opt["selected_hotel"]["id"]
        trip.estimated_total_inr = opt["breakdown"]["total_estimated_inr"]
        trip.breakdown_json = json.dumps(opt["breakdown"])
        trip.optimization_summary = opt["reason"]
        db.commit()

    data = serialize_trip(trip, db)
    data["combinations"] = opt.get("combinations", [])
    data["feasible"] = opt["feasible"]
    data["recommended_budget_inr"] = opt.get("recommended_budget_inr")
    return data


@router.post("/trips/replan")
async def replan_trip(req: ReplanRequest, db: Session = Depends(get_db)):
    trip = db.query(Trip).filter(Trip.id == req.trip_id).first()
    if not trip:
        raise HTTPException(status_code=404, detail="Trip not found")
    result = await execute_dynamic_replan(db, trip, req)
    result["updated_trip"] = serialize_trip(trip, db)
    return result


@router.get("/trips")
async def list_trips(db: Session = Depends(get_db)):
    trips = db.query(Trip).order_by(Trip.created_at.desc()).all()
    return [serialize_trip(t, db) for t in trips]


@router.get("/trips/{trip_id}")
async def get_trip(trip_id: str, db: Session = Depends(get_db)):
    trip = (
        db.query(Trip).order_by(Trip.created_at.desc()).first()
        if trip_id == "latest"
        else db.query(Trip).filter(Trip.id == trip_id).first()
    )
    if not trip:
        raise HTTPException(status_code=404, detail="Trip not found")
    return serialize_trip(trip, db)


@router.get("/analytics/summary")
async def analytics_summary(db: Session = Depends(get_db)):
    trips = db.query(Trip).all()
    bookings = db.query(Booking).order_by(Booking.created_at.desc()).all()
    total_trips = len(trips)
    total_est = sum(t.estimated_total_inr for t in trips)
    total_budget = sum(t.total_budget_inr for t in trips)
    total_savings = max(0.0, total_budget - total_est)
    return {
        "total_planned_trips": total_trips,
        "total_estimated_expenditure_inr": round(total_est, 0),
        "total_budget_savings_inr": round(total_savings, 0),
        "total_bookings": len(bookings),
        "recent_bookings": [
            {
                "id": b.id,
                "booking_reference": b.booking_reference,
                "hotel_summary": b.hotel_summary,
                "total_cost_inr": b.total_cost_inr,
                "status": b.status,
                "mode": b.mode,
                "created_at": b.created_at.isoformat() if b.created_at else "",
            }
            for b in bookings[:5]
        ],
    }

