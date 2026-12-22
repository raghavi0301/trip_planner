"""Pydantic schemas for Trips, Optimization, and Replanning."""

from typing import Any, Dict, List, Literal, Optional
from pydantic import BaseModel, Field

DataSourceLabel = Literal["LIVE DATA", "CACHED DATA", "DEMO DATA"]
StrategyType = Literal["cheapest", "comfortable", "balanced"]


class TripPlanInput(BaseModel):
    origin: str = Field(..., min_length=1, examples=["Chennai"])
    destination: str = Field(..., min_length=1, examples=["Ooty"])
    departure_date: str = Field(..., examples=["2026-12-26"])
    return_date: str = Field(..., examples=["2026-12-28"])
    travellers: int = Field(default=2, ge=1, le=20)
    total_budget_inr: float = Field(..., gt=0, examples=[15000])
    preferences: List[str] = Field(default_factory=lambda: ["nature", "relaxation", "food"])
    accommodation_preference: str = Field(default="budget", examples=["budget", "mid-range", "resort"])
    transport_preference: str = Field(default="any", examples=["any", "bus", "train", "flight", "car"])
    food_preference: str = Field(default="local", examples=["local", "veg", "non-veg", "cafe"])
    must_visit: List[str] = Field(default_factory=list)
    strategy: StrategyType = Field(default="balanced")


class OptimizeRequest(BaseModel):
    trip_id: str
    strategy: StrategyType = "balanced"
    max_budget_inr: Optional[float] = None
    selected_transport_id: Optional[str] = None
    selected_hotel_id: Optional[str] = None


class ReplanRequest(BaseModel):
    trip_id: str
    disruption_type: Literal["hotel_price_increase", "hotel_unavailable", "transport_price_increase", "weather_rain", "attraction_unavailable"]
    new_price_inr: Optional[float] = None
    affected_id: Optional[str] = None
    notes: Optional[str] = None


class BudgetBreakdownSchema(BaseModel):
    transportation_inr: float
    accommodation_inr: float
    food_inr: float
    attractions_inr: float
    local_transport_inr: float
    emergency_reserve_inr: float
    total_estimated_inr: float
    remaining_balance_inr: float
    utilization_percent: float
    within_budget: bool
    estimated_savings_inr: float = 0.0


class AgentLogOut(BaseModel):
    id: str
    agent_name: str
    step_order: int
    status: str
    current_task: str
    api_calls: List[str]
    results_count: int
    decision_summary: str
    duration_ms: int


class TripCombinationOut(BaseModel):
    rank: int
    strategy: str
    transport_id: str
    transport_label: str
    hotel_id: str
    hotel_name: str
    total_cost_inr: float
    score: float
    within_budget: bool


class ReplanResultOut(BaseModel):
    trip_id: str
    disruption_type: str
    disruption_detected: str
    original_total_inr: float
    revised_total_inr: float
    financial_impact_inr: float
    within_budget: bool
    replaced_component: str
    replacement_selected: str
    explanation: str
    alternatives_considered: List[Dict[str, Any]]

