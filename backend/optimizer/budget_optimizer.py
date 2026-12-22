"""Mathematical Budget Optimization Engine powered by Google OR-Tools."""

from __future__ import annotations

from typing import Any, Dict, List, Optional
from ortools.sat.python import cp_model


def compute_fixed_trip_costs(
    duration_days: int,
    travellers: int,
    attractions_cost_per_person: float,
) -> Dict[str, float]:
    """Compute realistic food, local transport, attractions & emergency reserve in INR."""
    food_inr = round(450.0 * travellers * duration_days, 0)
    local_transport_inr = round(350.0 * duration_days, 0)
    attractions_inr = round(min(1800.0, max(500.0, attractions_cost_per_person * travellers)), 0)
    emergency_reserve_inr = round(400.0 * travellers, 0)
    return {
        "food_inr": food_inr,
        "local_transport_inr": local_transport_inr,
        "attractions_inr": attractions_inr,
        "emergency_reserve_inr": emergency_reserve_inr,
    }


def optimize_trip_ortools(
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
    """Solve transport + hotel selection within max_budget_inr using OR-Tools CP-SAT."""
    avail_t = [t for t in transports if t.get("available", True)]
    avail_h = [h for h in hotels if h.get("available", True)]

    if forced_transport_id:
        avail_t = [t for t in avail_t if t["id"] == forced_transport_id] or avail_t
    if forced_hotel_id:
        avail_h = [h for h in avail_h if h["id"] == forced_hotel_id] or avail_h

    if not avail_t or not avail_h:
        return {
            "feasible": False,
            "reason": "No available transport or hotel options found.",
            "recommended_budget_inr": max_budget_inr,
            "combinations": [],
        }

    top_attr_cost = sum(a.get("estimated_cost_inr", 100.0) for a in attractions[: min(6, len(attractions))])
    fixed = compute_fixed_trip_costs(duration_days, travellers, top_attr_cost)
    fixed_total = sum(fixed.values())

    # Build CP-SAT model
    model = cp_model.CpModel()
    x = [model.NewBoolVar(f"t_{i}") for i in range(len(avail_t))]
    y = [model.NewBoolVar(f"h_{j}") for j in range(len(avail_h))]

    # Exactly one transport and one hotel
    model.Add(sum(x) == 1)
    model.Add(sum(y) == 1)

    t_costs = [int(round(t["total_roundtrip_inr"])) for t in avail_t]
    h_costs = [int(round(h["total_stay_inr"])) for h in avail_h]
    total_cost_expr = sum(x[i] * t_costs[i] for i in range(len(avail_t))) + sum(y[j] * h_costs[j] for j in range(len(avail_h))) + int(round(fixed_total))

    # Hard budget constraint
    model.Add(total_cost_expr <= int(round(max_budget_inr)))

    # Objective based on strategy (scaled to integer)
    if strategy == "cheapest":
        model.Minimize(total_cost_expr)
    elif strategy == "comfortable":
        comfort_score = (
            sum(x[i] * int(round(avail_t[i].get("comfort_score", 7.0) * 100)) for i in range(len(avail_t)))
            + sum(y[j] * int(round(avail_h[j].get("rating", 4.0) * 200)) for j in range(len(avail_h)))
        )
        model.Maximize(comfort_score)
    else:  # balanced
        # Maximize comfort + rating - scaled cost
        balanced_obj = (
            sum(x[i] * (int(round(avail_t[i].get("comfort_score", 7.0) * 250)) - t_costs[i] // 10) for i in range(len(avail_t)))
            + sum(y[j] * (int(round(avail_h[j].get("rating", 4.0) * 450)) - h_costs[j] // 10) for j in range(len(avail_h)))
        )
        model.Maximize(balanced_obj)

    solver = cp_model.CpSolver()
    status = solver.Solve(model)

    # Enumerate all combinations for ranking & comparison
    combos: List[Dict[str, Any]] = []
    for t in avail_t:
        for h in avail_h:
            tot = t["total_roundtrip_inr"] + h["total_stay_inr"] + fixed_total
            within = tot <= max_budget_inr
            if strategy == "cheapest":
                score = round(100000.0 / max(1.0, tot), 2)
            elif strategy == "comfortable":
                score = round(t.get("comfort_score", 7.0) * 5.0 + h.get("rating", 4.0) * 10.0, 2)
            else:
                cost_efficiency = max(0.0, (max_budget_inr - tot) / max(1.0, max_budget_inr)) * 40.0
                score = round(cost_efficiency + t.get("comfort_score", 7.0) * 3.0 + h.get("rating", 4.0) * 6.0, 2)
            combos.append({
                "transport": t,
                "hotel": h,
                "total_cost_inr": round(tot, 0),
                "score": score,
                "within_budget": within,
            })

    feasible_combos = sorted([c for c in combos if c["within_budget"]], key=lambda c: c["score"], reverse=True)
    all_sorted = sorted(combos, key=lambda c: c["total_cost_inr"])

    if status not in (cp_model.OPTIMAL, cp_model.FEASIBLE) or not feasible_combos:
        cheapest = all_sorted[0]
        min_cost = cheapest["total_cost_inr"]
        return {
            "feasible": False,
            "reason": (
                f"No feasible combination fits within ₹{int(max_budget_inr):,}. "
                f"Minimum possible trip cost (including food, local transit & reserve) is ₹{int(min_cost):,} "
                f"with {cheapest['transport']['provider']} and {cheapest['hotel']['name']}."
            ),
            "recommended_budget_inr": float(min_cost),
            "selected_transport": cheapest["transport"],
            "selected_hotel": cheapest["hotel"],
            "breakdown": _build_breakdown(cheapest["transport"]["total_roundtrip_inr"], cheapest["hotel"]["total_stay_inr"], fixed, max_budget_inr, all_sorted[-1]["total_cost_inr"]),
            "combinations": _format_combos(all_sorted[:5], strategy),
        }

    # Extract OR-Tools chosen indices
    chosen_t_idx = next(i for i in range(len(avail_t)) if solver.Value(x[i]) == 1)
    chosen_h_idx = next(j for j in range(len(avail_h)) if solver.Value(y[j]) == 1)
    best_t = avail_t[chosen_t_idx]
    best_h = avail_h[chosen_h_idx]
    max_cost_ref = all_sorted[-1]["total_cost_inr"]
    breakdown = _build_breakdown(best_t["total_roundtrip_inr"], best_h["total_stay_inr"], fixed, max_budget_inr, max_cost_ref)

    return {
        "feasible": True,
        "strategy": strategy,
        "selected_transport": best_t,
        "selected_hotel": best_h,
        "breakdown": breakdown,
        "combinations": _format_combos(feasible_combos[:5], strategy),
        "reason": f"OR-Tools CP-SAT found optimal '{strategy}' plan within ₹{int(max_budget_inr):,}.",
    }


def _build_breakdown(
    transport_inr: float,
    hotel_inr: float,
    fixed: Dict[str, float],
    max_budget_inr: float,
    max_combo_cost: float,
) -> Dict[str, Any]:
    total = transport_inr + hotel_inr + sum(fixed.values())
    remaining = round(max_budget_inr - total, 0)
    util = round((total / max_budget_inr) * 100.0, 1) if max_budget_inr > 0 else 100.0
    savings = max(0.0, round(max_combo_cost - total, 0))
    return {
        "transportation_inr": round(transport_inr, 0),
        "accommodation_inr": round(hotel_inr, 0),
        "food_inr": fixed["food_inr"],
        "attractions_inr": fixed["attractions_inr"],
        "local_transport_inr": fixed["local_transport_inr"],
        "emergency_reserve_inr": fixed["emergency_reserve_inr"],
        "total_estimated_inr": round(total, 0),
        "remaining_balance_inr": remaining,
        "utilization_percent": util,
        "within_budget": total <= max_budget_inr,
        "estimated_savings_inr": savings,
    }


def _format_combos(combos: List[Dict[str, Any]], strategy: str) -> List[Dict[str, Any]]:
    out = []
    for idx, c in enumerate(combos, start=1):
        out.append({
            "rank": idx,
            "strategy": strategy,
            "transport_id": c["transport"]["id"],
            "transport_label": f"{c['transport']['mode'].title()} · {c['transport']['provider']}",
            "hotel_id": c["hotel"]["id"],
            "hotel_name": c["hotel"]["name"],
            "total_cost_inr": c["total_cost_inr"],
            "score": c["score"],
            "within_budget": c["within_budget"],
        })
    return out
