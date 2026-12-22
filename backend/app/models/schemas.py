"""Shared Pydantic contracts for all TravelMate AI modules."""

from __future__ import annotations

from datetime import datetime
from enum import Enum
from typing import Any, Dict, List, Literal, Optional
from pydantic import BaseModel, Field


DataLabel = Literal["Live", "Estimated", "Demo"]


class TravelPreference(str, Enum):
    CULTURE = "culture"
    FOOD = "food"
    NATURE = "nature"
    ADVENTURE = "adventure"
    SHOPPING = "shopping"
    RELAXATION = "relaxation"
    FAMILY = "family"
    BUDGET = "budget"


class TripPlanRequest(BaseModel):
    origin: str = Field(..., min_length=1, examples=["Chennai"])
    destination: str = Field(..., min_length=1, examples=["Singapore"])
    departure_date: str = Field(..., examples=["2026-12-26"])
    return_date: str = Field(..., examples=["2026-12-28"])
    total_budget_inr: float = Field(..., gt=0, examples=[30000])
    travellers: int = Field(default=1, ge=1, le=20)
    preferences: List[str] = Field(default_factory=lambda: ["culture", "food", "sightseeing"])
    preferred_transport: str = Field(default="flight", examples=["flight", "train", "bus", "car"])
    accommodation_preference: str = Field(default="budget hotel", examples=["hostel", "budget hotel", "mid-range", "resort"])


class ActivitySlot(BaseModel):
    id: str
    title: str
    period: Literal["morning", "afternoon", "evening"]
    start_time: str
    end_time: str
    opening_hours: str = "09:00 - 20:00"
    category: str
    is_outdoor: bool = True
    description: str
    location_name: str
    lat: float
    lng: float
    estimated_cost_inr: float = 0.0
    travel_time_from_prev_min: int = 0
    distance_from_prev_km: float = 0.0
    weather_flagged: bool = False
    indoor_alternative: Optional[str] = None
    data_label: DataLabel = "Estimated"


class ItineraryDay(BaseModel):
    day_number: int
    date: str
    theme: str
    weather_summary: Optional[str] = None
    rain_probability: Optional[int] = None
    activities: List[ActivitySlot] = Field(default_factory=list)
    total_estimated_inr: float = 0.0


class BudgetBreakdown(BaseModel):
    transport_inr: float
    accommodation_inr: float
    food_inr: float
    sightseeing_inr: float
    local_transit_inr: float
    buffer_inr: float
    total_estimated_inr: float
    within_budget: bool
    data_label: DataLabel = "Estimated"


class TransportOption(BaseModel):
    mode: str
    provider_example: str
    estimated_cost_inr: float
    duration_text: str
    booking_url: str
    data_label: DataLabel = "Demo"


class AccommodationOption(BaseModel):
    name: str
    tier: str
    nightly_inr: float
    total_inr: float
    area: str
    booking_url: str
    data_label: DataLabel = "Demo"


class TripPlan(BaseModel):
    id: str
    created_at: str
    request: TripPlanRequest
    summary: str
    currency_code: str = "SGD"
    exchange_rate_to_inr: float = 62.5
    exchange_rate_label: DataLabel = "Demo"
    budget_breakdown: BudgetBreakdown
    transport_options: List[TransportOption] = Field(default_factory=list)
    accommodation_options: List[AccommodationOption] = Field(default_factory=list)
    itinerary: List[ItineraryDay] = Field(default_factory=list)
    tips: List[str] = Field(default_factory=list)
    data_label: DataLabel = "Estimated"


class ItineraryReorderRequest(BaseModel):
    day_number: int
    activity_ids: List[str]


class WeatherItem(BaseModel):
    datetime_str: str
    temp_c: float
    feels_like_c: float
    humidity: int
    rain_probability: int
    condition: str
    description: str
    icon: str = "01d"
    is_rainy: bool = False


class WeatherResponse(BaseModel):
    destination: str
    current: WeatherItem
    hourly: List[WeatherItem] = Field(default_factory=list)
    daily: List[WeatherItem] = Field(default_factory=list)
    warnings: List[str] = Field(default_factory=list)
    indoor_suggestions: List[str] = Field(default_factory=list)
    data_label: DataLabel = "Demo"


class CurrencyConvertRequest(BaseModel):
    amount: float = Field(..., gt=0)
    from_currency: str = Field(..., min_length=3, max_length=3)
    to_currency: str = Field(default="INR", min_length=3, max_length=3)


class CurrencyConvertResponse(BaseModel):
    amount: float
    from_currency: str
    to_currency: str
    converted_amount: float
    rate: float
    inr_equivalent: float
    last_updated: str
    data_label: DataLabel = "Live"


class ExpenseCreate(BaseModel):
    trip_id: str = "active"
    title: str = Field(..., min_length=1)
    category: Literal["food", "transport", "accommodation", "shopping", "entertainment"]
    amount: float = Field(..., gt=0)
    currency: str = Field(default="INR", min_length=3, max_length=3)
    date: str
    notes: Optional[str] = None


class ExpenseRecord(ExpenseCreate):
    id: str
    amount_inr: float
    exchange_rate: float
    rate_label: DataLabel = "Live"
    created_at: str


class ExpenseSummary(BaseModel):
    trip_id: str
    total_budget_inr: float
    planned_inr: float
    total_spent_inr: float
    remaining_inr: float
    percent_used: float
    alert_level: Literal["ok", "warning", "exceeded"]
    by_category: Dict[str, float]
    planned_vs_actual: List[Dict[str, Any]]
    expenses: List[ExpenseRecord]


class BookingCreate(BaseModel):
    trip_id: str = "active"
    booking_type: Literal["flight", "train", "bus", "hotel"]
    title: str
    provider: str
    reference_code: str = "DEMO-REF"
    status: Literal["planned", "pending_external", "demo_reserved", "cancelled"] = "planned"
    start_datetime: str
    end_datetime: Optional[str] = None
    location: str
    cost_inr: float = 0.0
    cancellation_policy: str = "Check external provider policy before booking."
    external_url: Optional[str] = None
    notes: Optional[str] = None


class BookingRecord(BookingCreate):
    id: str
    created_at: str
    data_label: DataLabel = "Demo"


class AlertItem(BaseModel):
    id: str
    trip_id: str = "active"
    category: Literal["weather", "budget", "departure", "hotel", "itinerary", "transport"]
    severity: Literal["info", "warning", "critical"]
    title: str
    message: str
    created_at: str
    read: bool = False
    data_label: DataLabel = "Estimated"


class PlaceItem(BaseModel):
    id: str
    name: str
    category: str
    description: str
    lat: float
    lng: float
    rating: Optional[float] = None
    opening_hours: Optional[str] = None
    is_outdoor: bool = True
    estimated_cost_inr: float = 0.0
    address: Optional[str] = None
    data_label: DataLabel = "Demo"


class TravelGuideResponse(BaseModel):
    destination: str
    overview: str
    history_and_culture: str
    best_time_to_visit: str
    local_food: List[str]
    tips_and_customs: List[str]
    attractions: List[PlaceItem]
    nearby_facilities: List[PlaceItem] = Field(default_factory=list)
    data_label: DataLabel = "Demo"


class RouteRequest(BaseModel):
    origin_lat: float
    origin_lng: float
    dest_lat: float
    dest_lng: float
    mode: Literal["DRIVE", "WALK"] = "DRIVE"


class RouteResponse(BaseModel):
    distance_km: float
    duration_minutes: int
    mode: str
    polyline: List[List[float]]
    steps: List[str]
    data_label: DataLabel = "Estimated"


class AgentChatRequest(BaseModel):
    message: str = Field(..., min_length=1)
    trip_id: Optional[str] = "active"
    language: Literal["en", "ta", "hi"] = "en"
    history: List[Dict[str, str]] = Field(default_factory=list)


class AgentChatResponse(BaseModel):
    reply: str
    language: str
    tools_used: List[str] = Field(default_factory=list)
    updated_trip: Optional[TripPlan] = None
    weather: Optional[WeatherResponse] = None
    currency: Optional[CurrencyConvertResponse] = None
    places: Optional[List[PlaceItem]] = None
    expense_added: Optional[ExpenseRecord] = None
    alerts: List[AlertItem] = Field(default_factory=list)
    data_label: DataLabel = "Demo"

