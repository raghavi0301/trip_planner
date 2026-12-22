"""Transportation Agent: searches & compares transport modes."""

from __future__ import annotations

import time
from typing import Any, Dict, List
from services.amadeus_service import search_transport_options


async def run_transport_agent(
    origin: str,
    destination: str,
    travellers: int,
    transport_pref: str = "any",
) -> Dict[str, Any]:
    t0 = time.perf_counter()
    options = await search_transport_options(origin, destination, travellers, transport_pref)
    cheapest = min(options, key=lambda x: x["total_roundtrip_inr"])
    fastest = min(options, key=lambda x: x["duration_hours"])
    elapsed = max(15, int((time.perf_counter() - t0) * 1000))
    return {
        "agent_name": "Transportation Agent",
        "step_order": 2,
        "status": "COMPLETED",
        "current_task": f"Searched {origin} ⇄ {destination} across bus, train, cab & flight",
        "api_calls": ["amadeus_service.search_transport_options"],
        "results_count": len(options),
        "decision_summary": (
            f"Found {len(options)} transport options. Cheapest: {cheapest['provider']} (₹{int(cheapest['total_roundtrip_inr']):,}); "
            f"Fastest: {fastest['provider']} ({fastest['duration_hours']}h)."
        ),
        "duration_ms": elapsed,
        "options": options,
    }

