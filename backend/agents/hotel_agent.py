"""Hotel Agent: searches accommodation, compares cost, rating, and location."""

from __future__ import annotations

import time
from typing import Any, Dict
from services.amadeus_service import search_hotel_options


async def run_hotel_agent(
    destination: str,
    nights: int,
    accommodation_pref: str = "budget",
) -> Dict[str, Any]:
    t0 = time.perf_counter()
    hotels = await search_hotel_options(destination, nights, accommodation_pref)
    cheapest = min(hotels, key=lambda x: x["total_stay_inr"])
    top_rated = max(hotels, key=lambda x: x["rating"])
    elapsed = max(15, int((time.perf_counter() - t0) * 1000))
    return {
        "agent_name": "Hotel Agent",
        "step_order": 3,
        "status": "COMPLETED",
        "current_task": f"Compared {nights}-night stays in {destination} ({accommodation_pref})",
        "api_calls": ["amadeus_service.search_hotel_options"],
        "results_count": len(hotels),
        "decision_summary": (
            f"Evaluated {len(hotels)} properties. Best budget stay: {cheapest['name']} (₹{int(cheapest['total_stay_inr']):,}); "
            f"Highest rated: {top_rated['name']} ({top_rated['rating']}★)."
        ),
        "duration_ms": elapsed,
        "options": hotels,
    }

