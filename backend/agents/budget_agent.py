"""Budget Optimization Agent: runs Google OR-Tools CP-SAT optimization."""

from __future__ import annotations

import time
from typing import Any, Dict, List, Optional
from optimizer.budget_optimizer import optimize_trip_ortools


async def run_budget_agent(
    transports: List[Dict],
    hotels: List[Dict],
    attractions: List[Dict],
    max_budget_inr: float,
    duration_days: int,
    travellers: int,
    strategy: str = "balanced",
    forced_transport_id: Optional[str] = None,
    forced_hotel_id: Optional[str] = None,
) -> Dict[str, Any]:
    t0 = time.perf_counter()
    result = optimize_trip_ortools(
        transports=transports,
        hotels=hotels,
        attractions=attractions,
        max_budget_inr=max_budget_inr,
        duration_days=duration_days,
        travellers=travellers,
        strategy=strategy,
        forced_transport_id=forced_transport_id,
        forced_hotel_id=forced_hotel_id,
    )
    elapsed = max(12, int((time.perf_counter() - t0) * 1000))
    return {
        "agent_name": "Budget Optimization Agent",
        "step_order": 5,
        "status": "COMPLETED" if result["feasible"] else "FAILED",
        "current_task": f"Running Google OR-Tools CP-SAT ({strategy} strategy, cap ₹{int(max_budget_inr):,})",
        "api_calls": ["ortools.cp_model.CpSolver"],
        "results_count": len(result.get("combinations", [])),
        "decision_summary": result["reason"],
        "duration_ms": elapsed,
        "optimization": result,
    }

