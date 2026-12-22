"""Route Optimization Agent: orders attractions and computes segment distances."""

from __future__ import annotations

import time
from typing import Any, Dict, List
from optimizer.route_optimizer import build_daywise_itinerary


async def run_route_agent(
    attractions: List[Dict],
    duration_days: int,
    travellers: int,
    rain_risk: bool = False,
) -> Dict[str, Any]:
    t0 = time.perf_counter()
    items = await build_daywise_itinerary(attractions, duration_days, travellers, rain_risk=rain_risk)
    total_km = round(sum(i["distance_from_prev_km"] for i in items), 1)
    elapsed = max(15, int((time.perf_counter() - t0) * 1000))
    return {
        "agent_name": "Route Optimization Agent",
        "step_order": 6,
        "status": "COMPLETED",
        "current_task": f"Sequencing {len(items)} stops across {duration_days} days to minimize backtracking",
        "api_calls": ["route_optimizer.order_attractions_nearest_neighbor", "maps_service.get_segment_travel"],
        "results_count": len(items),
        "decision_summary": f"Generated {duration_days}-day route ({len(items)} stops, total intra-city travel {total_km} km).",
        "duration_ms": elapsed,
        "itinerary": items,
    }

