"""Pydantic schemas for Transport, Hotels, Attractions, and Itinerary."""

from typing import List, Optional
from pydantic import BaseModel


class TransportOptionOut(BaseModel):
    id: str
    mode: str
    provider: str
    route_label: str
    departure_time: str
    arrival_time: str
    duration_hours: float
    price_per_person_inr: float
    total_roundtrip_inr: float
    comfort_score: float
    available: bool
    data_source: str


class HotelOptionOut(BaseModel):
    id: str
    name: str
    tier: str
    price_per_night_inr: float
    total_stay_inr: float
    rating: float
    location: str
    distance_to_center_km: float
    amenities: List[str]
    image_url: str
    available: bool
    data_source: str


class AttractionOut(BaseModel):
    id: str
    name: str
    category: str
    description: str
    duration_hours: float
    estimated_cost_inr: float
    lat: float
    lng: float
    is_outdoor: bool
    priority_score: float
    food_nearby: str
    available: bool = True
    data_source: str = "DEMO DATA"


class ItineraryItemOut(BaseModel):
    id: str
    day_number: int
    slot_order: int
    time_range: str
    attraction_name: str
    category: str
    description: str
    duration_hours: float
    transport_mode: str
    distance_from_prev_km: float
    travel_time_min: int
    estimated_cost_inr: float
    food_recommendation: str
    lat: float
    lng: float
    is_outdoor: bool
    data_source: str

