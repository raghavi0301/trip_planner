"""Trip Planner & Smart Itinerary optimization service."""

from __future__ import annotations

from datetime import datetime, timedelta
from typing import Dict, List, Optional
import uuid
from urllib.parse import quote_plus

from ..models.schemas import (
    AccommodationOption,
    ActivitySlot,
    BudgetBreakdown,
    ItineraryDay,
    PlaceItem,
    TransportOption,
    TripPlan,
    TripPlanRequest,
)
from .currency_service import convert_currency, infer_currency_for_destination
from .guide_service import DESTINATION_KB, get_travel_guide
from .navigation_service import haversine_km
from .storage import get_storage
from .weather_service import get_weather_forecast


def _parse_dates(dep: str, ret: str) -> List[str]:
    try:
        d1 = datetime.strptime(dep, "%Y-%m-%d")
        d2 = datetime.strptime(ret, "%Y-%m-%d")
        days = max(1, min(10, (d2 - d1).days + 1))
        return [(d1 + timedelta(days=i)).strftime("%Y-%m-%d") for i in range(days)]
    except Exception:
        today = datetime.now()
        return [(today + timedelta(days=i)).strftime("%Y-%m-%d") for i in range(3)]


def _nearest_neighbor_order(places: List[PlaceItem]) -> List[PlaceItem]:
    """Order attractions geographically to minimize backtracking."""
    if len(places) <= 2:
        return places
    remaining = list(places)
    ordered = [remaining.pop(0)]
    while remaining:
        last = ordered[-1]
        nearest_idx = min(
            range(len(remaining)),
            key=lambda i: haversine_km(last.lat, last.lng, remaining[i].lat, remaining[i].lng),
        )
        ordered.append(remaining.pop(nearest_idx))
    return ordered


def _slot_timings(period: str) -> tuple[str, str]:
    if period == "morning":
        return ("09:00", "12:00")
    if period == "afternoon":
        return ("13:30", "16:30")
    return ("17:30", "20:30")


def _recalculate_day_distances(activities: List[ActivitySlot]) -> List[ActivitySlot]:
    periods = ["morning", "afternoon", "evening"]
    for idx, act in enumerate(activities):
        period = periods[idx % 3]
        act.period = period  # type: ignore[assignment]
        act.start_time, act.end_time = _slot_timings(period)
        if idx == 0:
            act.distance_from_prev_km = 0.0
            act.travel_time_from_prev_min = 0
        else:
            prev = activities[idx - 1]
            dist = haversine_km(prev.lat, prev.lng, act.lat, act.lng)
            act.distance_from_prev_km = dist
            act.travel_time_from_prev_min = max(5, int(round((dist / 24.0) * 60)))
    return activities


async def generate_trip_plan(req: TripPlanRequest) -> TripPlan:
    dates = _parse_dates(req.departure_date, req.return_date)
    num_days = len(dates)
    nights = max(1, num_days - 1)

    currency_code = infer_currency_for_destination(req.destination)
    fx = await convert_currency(1.0, currency_code, "INR")

    guide = await get_travel_guide(req.destination)
    weather = await get_weather_forecast(req.destination)

    # Budget allocation within user's total budget
    total = req.total_budget_inr
    is_international = currency_code != "INR"
    transport_share = 0.38 if is_international else 0.25
    accom_share = 0.28 if is_international else 0.30
    food_share = 0.16
    sightseeing_share = 0.10
    transit_share = 0.05
    buffer_share = 0.03

    transport_inr = round(total * transport_share, 0)
    accommodation_inr = round(total * accom_share, 0)
    food_inr = round(total * food_share, 0)
    sightseeing_inr = round(total * sightseeing_share, 0)
    local_transit_inr = round(total * transit_share, 0)
    buffer_inr = round(total * buffer_share, 0)
    total_est = transport_inr + accommodation_inr + food_inr + sightseeing_inr + local_transit_inr + buffer_inr

    budget_breakdown = BudgetBreakdown(
        transport_inr=transport_inr,
        accommodation_inr=accommodation_inr,
        food_inr=food_inr,
        sightseeing_inr=sightseeing_inr,
        local_transit_inr=local_transit_inr,
        buffer_inr=buffer_inr,
        total_estimated_inr=total_est,
        within_budget=total_est <= total * 1.02,
        data_label="Estimated",
    )

    # External booking links (no Amadeus)
    orig_q = quote_plus(req.origin)
    dest_q = quote_plus(req.destination)
    transport_options = [
        TransportOption(
            mode=req.preferred_transport.title(),
            provider_example=f"{req.origin} → {req.destination} Budget Carrier (Demo)",
            estimated_cost_inr=transport_inr,
            duration_text="4h 15m" if is_international else "2h 10m - 8h",
            booking_url=f"https://www.google.com/travel/flights?q=Flights+to+{dest_q}+from+{orig_q}",
            data_label="Demo",
        ),
        TransportOption(
            mode="Rail / Bus" if not is_international else "Alternate Flight",
            provider_example="Skyscanner / IRCTC / RedBus Search",
            estimated_cost_inr=round(transport_inr * 0.85, 0),
            duration_text="Flexible",
            booking_url=f"https://www.skyscanner.co.in/transport/flights/{orig_q}/{dest_q}/" if is_international else "https://www.irctc.co.in/",
            data_label="Demo",
        ),
    ]

    nightly = round(accommodation_inr / nights, 0)
    accommodation_options = [
        AccommodationOption(
            name=f"{req.destination} Central {req.accommodation_preference.title()} (Demo)",
            tier=req.accommodation_preference,
            nightly_inr=nightly,
            total_inr=accommodation_inr,
            area="City Centre / Near Transit",
            booking_url=f"https://www.booking.com/searchresults.html?ss={dest_q}",
            data_label="Demo",
        ),
        AccommodationOption(
            name=f"{req.destination} Heritage Stay / Hostel (Demo)",
            tier="budget",
            nightly_inr=round(nightly * 0.8, 0),
            total_inr=round(nightly * 0.8 * nights, 0),
            area="Cultural District",
            booking_url=f"https://www.booking.com/searchresults.html?ss={dest_q}",
            data_label="Demo",
        ),
    ]

    # Build geographically ordered activities
    ordered_places = _nearest_neighbor_order(guide.attractions)
    kb_entry = DESTINATION_KB.get(req.destination.lower(), {})
    kb_alt_map = {a["name"]: a.get("indoor_alternative") for a in kb_entry.get("attractions", [])}

    itinerary: List[ItineraryDay] = []
    place_idx = 0
    periods = ["morning", "afternoon", "evening"]
    themes = ["Arrival & Iconic Landmarks", "Culture, Heritage & Local Food", "Gardens, Museums & Markets", "Leisure & Hidden Gems"]

    for day_i, date_str in enumerate(dates):
        day_weather = weather.daily[day_i] if day_i < len(weather.daily) else weather.current
        slots: List[ActivitySlot] = []
        for slot_i in range(3):
            p = ordered_places[place_idx % len(ordered_places)]
            place_idx += 1
            period = periods[slot_i]
            st, et = _slot_timings(period)
            flagged = bool(day_weather.is_rainy and p.is_outdoor)
            alt = kb_alt_map.get(p.name) or "Local Museum / Covered Food Hall"
            slots.append(
                ActivitySlot(
                    id=f"act-{day_i+1}-{slot_i+1}-{uuid.uuid4().hex[:5]}",
                    title=p.name,
                    period=period,  # type: ignore[arg-type]
                    start_time=st,
                    end_time=et,
                    opening_hours=p.opening_hours or "09:00 - 20:00",
                    category=p.category,
                    is_outdoor=p.is_outdoor,
                    description=p.description,
                    location_name=p.name,
                    lat=p.lat,
                    lng=p.lng,
                    estimated_cost_inr=round(p.estimated_cost_inr * req.travellers, 0),
                    weather_flagged=flagged,
                    indoor_alternative=alt if p.is_outdoor else None,
                    data_label="Estimated",
                )
            )
        slots = _recalculate_day_distances(slots)
        day_total = sum(s.estimated_cost_inr for s in slots)
        itinerary.append(
            ItineraryDay(
                day_number=day_i + 1,
                date=date_str,
                theme=themes[day_i % len(themes)],
                weather_summary=f"{day_weather.condition} ({day_weather.temp_c}°C, {day_weather.rain_probability}% rain)",
                rain_probability=day_weather.rain_probability,
                activities=slots,
                total_estimated_inr=day_total,
            )
        )

    trip = TripPlan(
        id=f"trip-{uuid.uuid4().hex[:8]}",
        created_at=datetime.now().isoformat(timespec="seconds"),
        request=req,
        summary=(
            f"{num_days}-day {req.destination} plan for {req.travellers} traveller(s) from {req.origin} "
            f"within ₹{int(req.total_budget_inr):,} (Est. total ₹{int(total_est):,})."
        ),
        currency_code=currency_code,
        exchange_rate_to_inr=fx.rate,
        exchange_rate_label=fx.data_label,
        budget_breakdown=budget_breakdown,
        transport_options=transport_options,
        accommodation_options=accommodation_options,
        itinerary=itinerary,
        tips=guide.tips_and_customs,
        data_label="Estimated",
    )

    storage = get_storage()
    storage.save_trip(trip.model_dump(), set_active=True)

    # Create initial smart alerts
    storage.add_alert({
        "id": f"alert-{uuid.uuid4().hex[:6]}",
        "trip_id": trip.id,
        "category": "departure",
        "severity": "info",
        "title": f"Trip planned: {req.origin} → {req.destination}",
        "message": f"Departure on {req.departure_date}. Book transport & stays early to stay within ₹{int(req.total_budget_inr):,}.",
        "created_at": datetime.now().isoformat(timespec="seconds"),
        "read": False,
        "data_label": "Estimated",
    })
    if weather.warnings:
        storage.add_alert({
            "id": f"alert-{uuid.uuid4().hex[:6]}",
            "trip_id": trip.id,
            "category": "weather",
            "severity": "warning",
            "title": f"Weather advisory for {req.destination}",
            "message": weather.warnings[0],
            "created_at": datetime.now().isoformat(timespec="seconds"),
            "read": False,
            "data_label": weather.data_label,
        })

    return trip


def optimize_itinerary_geography(trip_dict: Dict) -> TripPlan:
    trip = TripPlan(**trip_dict)
    for day in trip.itinerary:
        if len(day.activities) <= 1:
            continue
        remaining = list(day.activities)
        ordered = [remaining.pop(0)]
        while remaining:
            last = ordered[-1]
            idx = min(range(len(remaining)), key=lambda i: haversine_km(last.lat, last.lng, remaining[i].lat, remaining[i].lng))
            ordered.append(remaining.pop(idx))
        day.activities = _recalculate_day_distances(ordered)
    get_storage().save_trip(trip.model_dump(), set_active=True)
    return trip


def reorder_day_activities(trip_dict: Dict, day_number: int, activity_ids: List[str]) -> TripPlan:
    trip = TripPlan(**trip_dict)
    for day in trip.itinerary:
        if day.day_number == day_number:
            by_id = {a.id: a for a in day.activities}
            reordered = [by_id[aid] for aid in activity_ids if aid in by_id]
            for a in day.activities:
                if a.id not in activity_ids:
                    reordered.append(a)
            day.activities = _recalculate_day_distances(reordered)
            break
    get_storage().save_trip(trip.model_dump(), set_active=True)
    return trip


async def adapt_itinerary_for_rain(trip_dict: Dict, day_number: int = 2) -> TripPlan:
    """Swap outdoor activities on a rainy day to indoor alternatives and save."""
    trip = TripPlan(**trip_dict)
    guide = await get_travel_guide(trip.request.destination)
    indoor_pool = [p for p in guide.attractions if not p.is_outdoor]

    target_day: Optional[ItineraryDay] = None
    for d in trip.itinerary:
        if d.day_number == day_number:
            target_day = d
            break
    if target_day is None and trip.itinerary:
        target_day = trip.itinerary[min(1, len(trip.itinerary) - 1)]

    if target_day is not None:
        target_day.weather_summary = "Rainy (82% rain) - Adapted to Indoor"
        target_day.rain_probability = 82
        swapped_count = 0
        for idx, act in enumerate(target_day.activities):
            if act.is_outdoor:
                alt_name = act.indoor_alternative or (indoor_pool[idx % len(indoor_pool)].name if indoor_pool else "Local Museum & Food Hall")
                matched_indoor = next((p for p in indoor_pool if p.name.lower() in alt_name.lower()), None)
                act.title = f"{alt_name} (Indoor Backup)"
                act.is_outdoor = False
                act.weather_flagged = False
                act.category = "museum"
                act.description = f"Swapped from outdoor plan due to rain forecast. {matched_indoor.description if matched_indoor else 'Covered indoor attraction.'}"
                if matched_indoor:
                    act.lat = matched_indoor.lat
                    act.lng = matched_indoor.lng
                    act.location_name = matched_indoor.name
                swapped_count += 1
        target_day.activities = _recalculate_day_distances(target_day.activities)

        get_storage().add_alert({
            "id": f"alert-{uuid.uuid4().hex[:6]}",
            "trip_id": trip.id,
            "category": "itinerary",
            "severity": "warning",
            "title": f"Day {target_day.day_number} updated for rain",
            "message": f"Swapped {swapped_count} outdoor activity(ies) to indoor alternatives for {trip.request.destination}.",
            "created_at": datetime.now().isoformat(timespec="seconds"),
            "read": False,
            "data_label": "Estimated",
        })

    get_storage().save_trip(trip.model_dump(), set_active=True)
    return trip

