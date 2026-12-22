"""FastAPI REST endpoints for all 10 TravelMate AI modules."""

from __future__ import annotations

from typing import List, Optional
from fastapi import APIRouter, HTTPException, Query

from ..agent.orchestrator import handle_agent_chat
from ..config import get_settings
from ..models.schemas import (
    AgentChatRequest,
    AgentChatResponse,
    AlertItem,
    BookingCreate,
    BookingRecord,
    CurrencyConvertRequest,
    CurrencyConvertResponse,
    ExpenseCreate,
    ExpenseRecord,
    ExpenseSummary,
    ItineraryReorderRequest,
    PlaceItem,
    RouteRequest,
    RouteResponse,
    TravelGuideResponse,
    TripPlan,
    TripPlanRequest,
    WeatherResponse,
)
from ..services import (
    booking_alert_service,
    currency_service,
    expense_service,
    guide_service,
    navigation_service,
    planner_service,
    weather_service,
)
from ..services.storage import get_storage

router = APIRouter(prefix="/api")


@router.get("/health")
async def health():
    settings = get_settings()
    storage = get_storage()
    return {
        "status": "ok",
        "storage_mode": storage.mode,
        "gemini_configured": bool(settings.gemini_api_key.strip()),
        "openweather_configured": bool(settings.openweather_api_key.strip()),
        "google_maps_configured": bool(settings.google_maps_api_key.strip()),
    }


# --- 1. Trip Planner & 2. Smart Itinerary ---
@router.post("/trips/plan", response_model=TripPlan)
async def plan_trip(req: TripPlanRequest):
    return await planner_service.generate_trip_plan(req)


@router.get("/trips/active", response_model=Optional[TripPlan])
async def get_active_trip():
    data = get_storage().get_trip("active")
    return TripPlan(**data) if data else None


@router.get("/trips", response_model=List[TripPlan])
async def list_trips():
    return [TripPlan(**t) for t in get_storage().list_trips()]


@router.post("/itinerary/optimize", response_model=TripPlan)
async def optimize_itinerary(trip_id: str = "active"):
    data = get_storage().get_trip(trip_id)
    if not data:
        raise HTTPException(status_code=404, detail="No active trip found")
    return planner_service.optimize_itinerary_geography(data)


@router.post("/itinerary/reorder", response_model=TripPlan)
async def reorder_itinerary(req: ItineraryReorderRequest, trip_id: str = "active"):
    data = get_storage().get_trip(trip_id)
    if not data:
        raise HTTPException(status_code=404, detail="No active trip found")
    return planner_service.reorder_day_activities(data, req.day_number, req.activity_ids)


@router.post("/itinerary/adapt-weather", response_model=TripPlan)
async def adapt_itinerary_weather(day_number: int = 2, trip_id: str = "active"):
    data = get_storage().get_trip(trip_id)
    if not data:
        raise HTTPException(status_code=404, detail="No active trip found")
    return await planner_service.adapt_itinerary_for_rain(data, day_number=day_number)


# --- 3. Currency Converter ---
@router.post("/currency/convert", response_model=CurrencyConvertResponse)
async def convert_currency_endpoint(req: CurrencyConvertRequest):
    return await currency_service.convert_currency(req.amount, req.from_currency, req.to_currency)


@router.get("/currency/rates")
async def get_rates():
    return await currency_service.get_supported_rates_to_inr()


# --- 4. Expense Tracker ---
@router.post("/expenses", response_model=ExpenseRecord)
async def create_expense(req: ExpenseCreate):
    return await expense_service.add_expense(req)


@router.get("/expenses/summary", response_model=ExpenseSummary)
async def expense_summary(trip_id: str = "active"):
    return expense_service.get_expense_summary(trip_id)


@router.delete("/expenses/{expense_id}")
async def remove_expense(expense_id: str):
    ok = get_storage().delete_expense(expense_id)
    if not ok:
        raise HTTPException(status_code=404, detail="Expense not found")
    return {"deleted": True}


# --- 6. Weather Intelligence ---
@router.get("/weather", response_model=WeatherResponse)
async def weather_forecast(destination: str = Query(..., min_length=1), simulate_rain: bool = False):
    return await weather_service.get_weather_forecast(destination, force_rain_demo=simulate_rain)


# --- 7. AI Travel Guide & Nearby Places ---
@router.get("/guide", response_model=TravelGuideResponse)
async def travel_guide(destination: str = Query(..., min_length=1), interest: Optional[str] = None):
    return await guide_service.get_travel_guide(destination, interest)


@router.get("/places/nearby", response_model=List[PlaceItem])
async def nearby_places(query: str = "restaurants", lat: Optional[float] = None, lng: Optional[float] = None):
    live = await guide_service.search_places_live(query, lat=lat, lng=lng)
    if live:
        return live
    guide = await guide_service.get_travel_guide(query)
    return guide.attractions[:5]


# --- 8. Smart Alerts ---
@router.get("/alerts", response_model=List[AlertItem])
async def get_alerts(trip_id: str = "active"):
    return booking_alert_service.list_alerts(trip_id)


@router.post("/alerts/{alert_id}/read")
async def read_alert(alert_id: str):
    return {"read": booking_alert_service.mark_alert_read(alert_id)}


# --- 9. Booking Manager ---
@router.post("/bookings", response_model=BookingRecord)
async def create_booking(req: BookingCreate):
    return booking_alert_service.add_booking(req)


@router.get("/bookings", response_model=List[BookingRecord])
async def get_bookings(trip_id: str = "active"):
    return booking_alert_service.list_bookings(trip_id)


@router.patch("/bookings/{booking_id}/status")
async def update_booking(booking_id: str, status: str):
    if status == "confirmed":
        raise HTTPException(status_code=400, detail="Cannot mark as 'confirmed' without a live booking provider.")
    updated = get_storage().update_booking_status(booking_id, status)
    if not updated:
        raise HTTPException(status_code=404, detail="Booking not found")
    return updated


@router.delete("/bookings/{booking_id}")
async def remove_booking(booking_id: str):
    ok = get_storage().delete_booking(booking_id)
    if not ok:
        raise HTTPException(status_code=404, detail="Booking not found")
    return {"deleted": True}


# --- 10. Smart Navigation ---
@router.post("/navigation/route", response_model=RouteResponse)
async def compute_navigation_route(req: RouteRequest):
    return await navigation_service.compute_route(req)


# --- Central AI Agent & Multilingual Assistant ---
@router.post("/agent/chat", response_model=AgentChatResponse)
async def agent_chat(req: AgentChatRequest):
    return await handle_agent_chat(req)

