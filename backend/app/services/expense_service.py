"""Expense Tracker service with multi-currency INR conversion and budget alerts."""

from __future__ import annotations

from datetime import datetime
from typing import Dict, List
import uuid

from ..models.schemas import ExpenseCreate, ExpenseRecord, ExpenseSummary
from .currency_service import convert_currency
from .storage import get_storage


async def add_expense(req: ExpenseCreate) -> ExpenseRecord:
    storage = get_storage()
    trip = storage.get_trip(req.trip_id)
    resolved_trip_id = trip["id"] if trip else req.trip_id

    fx = await convert_currency(req.amount, req.currency, "INR")
    record = ExpenseRecord(
        id=f"exp-{uuid.uuid4().hex[:8]}",
        trip_id=resolved_trip_id,
        title=req.title,
        category=req.category,
        amount=round(req.amount, 2),
        currency=req.currency.upper(),
        date=req.date,
        notes=req.notes,
        amount_inr=round(fx.inr_equivalent, 2),
        exchange_rate=fx.rate,
        rate_label=fx.data_label,
        created_at=datetime.now().isoformat(timespec="seconds"),
    )
    storage.add_expense(record.model_dump())

    # Check budget thresholds and raise smart alert if needed
    summary = get_expense_summary(resolved_trip_id)
    if summary.alert_level == "exceeded":
        storage.add_alert({
            "id": f"alert-{uuid.uuid4().hex[:6]}",
            "trip_id": resolved_trip_id,
            "category": "budget",
            "severity": "critical",
            "title": "Budget exceeded!",
            "message": f"Spent ₹{int(summary.total_spent_inr):,} vs budget ₹{int(summary.total_budget_inr):,}.",
            "created_at": datetime.now().isoformat(timespec="seconds"),
            "read": False,
            "data_label": "Estimated",
        })
    elif summary.alert_level == "warning":
        storage.add_alert({
            "id": f"alert-{uuid.uuid4().hex[:6]}",
            "trip_id": resolved_trip_id,
            "category": "budget",
            "severity": "warning",
            "title": "Nearing trip budget (80%+ used)",
            "message": f"Spent ₹{int(summary.total_spent_inr):,} ({summary.percent_used}% of ₹{int(summary.total_budget_inr):,}).",
            "created_at": datetime.now().isoformat(timespec="seconds"),
            "read": False,
            "data_label": "Estimated",
        })

    return record


def get_expense_summary(trip_id: str = "active") -> ExpenseSummary:
    storage = get_storage()
    trip = storage.get_trip(trip_id)
    resolved_id = trip["id"] if trip else trip_id

    raw_expenses = storage.list_expenses(resolved_id)
    if trip_id == "active" and trip:
        raw_expenses = raw_expenses + [e for e in storage.list_expenses("active") if e["id"] not in {x["id"] for x in raw_expenses}]

    expenses = [ExpenseRecord(**e) for e in raw_expenses]
    total_spent = round(sum(e.amount_inr for e in expenses), 2)

    total_budget = float(trip["request"]["total_budget_inr"]) if trip else 30000.0
    planned_breakdown = trip.get("budget_breakdown", {}) if trip else {}
    planned_total = float(planned_breakdown.get("total_estimated_inr", total_budget))

    categories = ["food", "transport", "accommodation", "shopping", "entertainment"]
    by_category: Dict[str, float] = {c: 0.0 for c in categories}
    for e in expenses:
        by_category[e.category] = round(by_category.get(e.category, 0.0) + e.amount_inr, 2)

    planned_map = {
        "food": float(planned_breakdown.get("food_inr", total_budget * 0.16)),
        "transport": float(planned_breakdown.get("transport_inr", total_budget * 0.35)),
        "accommodation": float(planned_breakdown.get("accommodation_inr", total_budget * 0.30)),
        "shopping": float(planned_breakdown.get("buffer_inr", total_budget * 0.05)),
        "entertainment": float(planned_breakdown.get("sightseeing_inr", total_budget * 0.14)),
    }
    planned_vs_actual = [
        {
            "category": c.title(),
            "planned_inr": round(planned_map[c], 0),
            "actual_inr": round(by_category[c], 0),
        }
        for c in categories
    ]

    remaining = round(total_budget - total_spent, 2)
    pct = round((total_spent / total_budget) * 100, 1) if total_budget > 0 else 0.0
    if pct >= 100:
        alert_level = "exceeded"
    elif pct >= 80:
        alert_level = "warning"
    else:
        alert_level = "ok"

    return ExpenseSummary(
        trip_id=resolved_id,
        total_budget_inr=total_budget,
        planned_inr=planned_total,
        total_spent_inr=total_spent,
        remaining_inr=remaining,
        percent_used=pct,
        alert_level=alert_level,  # type: ignore[arg-type]
        by_category=by_category,
        planned_vs_actual=planned_vs_actual,
        expenses=expenses,
    )

