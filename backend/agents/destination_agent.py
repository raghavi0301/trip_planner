"""Destination Agent: discovers attractions, food & weather context."""

from __future__ import annotations

import time
from typing import Any, Dict, List
from services.tourism_service import search_attractions
from services.weather_service import get_destination_weather


async def run_destination_agent(
    destination: str,
    preferences: List[str],
) -> Dict[str, Any]:
    t0 = time.perf_counter()
    attractions = await search_attractions(destination, preferences)
    weather = await get_destination_weather(destination)
    elapsed = max(15, int((time.perf_counter() - t0) * 1000))
    return {
        "agent_name": "Destination Agent",
        "step_order": 4,
        "status": "COMPLETED",
        "current_task": f"Discovered attractions & checked weather for {destination}",
        "api_calls": ["tourism_service.search_attractions", "weather_service.get_destination_weather"],
        "results_count": len(attractions),
        "decision_summary": (
            f"Ranked {len(attractions)} attractions matching {preferences}. "
            f"Weather: {weather['condition']} ({weather['temp_c']}°C, {weather['data_source']})."
        ),
        "duration_ms": elapsed,
        "attractions": attractions,
        "weather": weather,
    }

