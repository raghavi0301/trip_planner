"""Route Optimization Engine for minimizing attraction backtracking."""

from __future__ import annotations

from typing import Dict, List
from services.maps_service import get_segment_travel, haversine_km


def order_attractions_nearest_neighbor(attractions: List[Dict]) -> List[Dict]:
    if len(attractions) <= 2:
        return list(attractions)
    remaining = list(attractions)
    ordered = [remaining.pop(0)]
    while remaining:
        last = ordered[-1]
        nearest_idx = min(
            range(len(remaining)),
            key=lambda i: haversine_km(last["lat"], last["lng"], remaining[i]["lat"], remaining[i]["lng"]),
        )
        ordered.append(remaining.pop(nearest_idx))
    return ordered


async def build_daywise_itinerary(
    attractions: List[Dict],
    duration_days: int,
    travellers: int,
    rain_risk: bool = False,
) -> List[Dict]:
    ordered = order_attractions_nearest_neighbor(attractions)
    if rain_risk:
        # Prioritize indoor attractions first if rain risk is high
        indoor = [a for a in ordered if not a.get("is_outdoor", True)]
        outdoor = [a for a in ordered if a.get("is_outdoor", True)]
        ordered = indoor + outdoor

    slots_per_day = 2 if duration_days <= 2 else 2
    if len(ordered) >= duration_days * 3:
        slots_per_day = 3

    time_slots = ["09:00 AM - 11:30 AM", "01:30 PM - 04:00 PM", "05:00 PM - 07:00 PM"]
    itinerary_items: List[Dict] = []
    idx = 0

    for day in range(1, duration_days + 1):
        prev_lat, prev_lng = None, None
        for slot in range(slots_per_day):
            place = ordered[idx % len(ordered)]
            idx += 1
            if prev_lat is None:
                dist_km, travel_min = 1.2, 8
            else:
                seg = await get_segment_travel(prev_lat, prev_lng, place["lat"], place["lng"])
                dist_km, travel_min = seg["distance_km"], seg["travel_time_min"]
            prev_lat, prev_lng = place["lat"], place["lng"]

            itinerary_items.append({
                "day_number": day,
                "slot_order": slot + 1,
                "time_range": time_slots[slot % len(time_slots)],
                "attraction_name": place["name"],
                "category": place["category"],
                "description": place["description"],
                "duration_hours": place.get("duration_hours", 2.0),
                "transport_mode": "Local Cab / Auto",
                "distance_from_prev_km": dist_km,
                "travel_time_min": travel_min,
                "estimated_cost_inr": round(place.get("estimated_cost_inr", 100.0) * travellers, 0),
                "food_recommendation": place.get("food_nearby", "Local Cafe"),
                "lat": place["lat"],
                "lng": place["lng"],
                "is_outdoor": place.get("is_outdoor", True),
                "data_source": place.get("data_source", "DEMO DATA"),
            })

    return itinerary_items

