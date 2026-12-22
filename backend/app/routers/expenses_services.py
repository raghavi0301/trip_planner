"""User-scoped Expenses + Weather, Currency, Places, Maps, Guide & AI Agent routes."""

from __future__ import annotations

import json
import uuid
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from ..agent.orchestrator import handle_agent_chat
from ..auth.service import get_current_user
from ..database import ExpenseDB, NotificationDB, TripDB, UserDB, get_db
from ..models.schemas import AgentChatRequest, CurrencyConvertRequest, RouteRequest
from ..services import currency_service, guide_service, navigation_service, weather_service

router = APIRouter(prefix="/api", tags=["Expenses & Travel Services"])


class ExpenseIn(BaseModel):
    trip_id: Optional[str] = None
    category: str = Field(..., pattern="^(food|transport|accommodation|shopping|entertainment|other)$")
    amount: float = Field(..., gt=0)
    currency: str = Field(default="INR", min_length=3, max_length=3)
    description: str = Field(..., min_length=1)
    date: str


def serialize_expense(e: ExpenseDB) -> dict:
    return {
        "id": e.id,
        "user_id": e.user_id,
        "trip_id": e.trip_id,
        "category": e.category,
        "amount": e.amount,
        "currency": e.currency,
        "inr_amount": e.inr_amount,
        "exchange_rate": e.exchange_rate,
        "rate_label": e.rate_label,
        "description": e.description,
        "date": e.date,
        "created_at": e.created_at.isoformat() if e.created_at else "",
    }


@router.get("/expenses")
async def list_expenses(trip_id: Optional[str] = None, current_user: UserDB = Depends(get_current_user), db: Session = Depends(get_db)):
    q = db.query(ExpenseDB).filter(ExpenseDB.user_id == current_user.id)
    if trip_id:
        q = q.filter(ExpenseDB.trip_id == trip_id)
    return [serialize_expense(e) for e in q.order_by(ExpenseDB.date.desc()).all()]


@router.post("/expenses", status_code=status.HTTP_201_CREATED)
async def create_expense(req: ExpenseIn, current_user: UserDB = Depends(get_current_user), db: Session = Depends(get_db)):
    fx = await currency_service.convert_currency(req.amount, req.currency, "INR")
    exp = ExpenseDB(
        id=f"exp-{uuid.uuid4().hex[:8]}",
        user_id=current_user.id,
        trip_id=req.trip_id,
        category=req.category,
        amount=round(req.amount, 2),
        currency=req.currency.upper(),
        inr_amount=round(fx.inr_equivalent, 2),
        exchange_rate=fx.rate,
        rate_label=fx.data_label,
        description=req.description,
        date=req.date,
    )
    db.add(exp)
    db.commit()
    db.refresh(exp)

    # Check 80%, 90%, 100% budget thresholds
    if req.trip_id:
        trip = db.query(TripDB).filter(TripDB.id == req.trip_id, TripDB.user_id == current_user.id).first()
        if trip and trip.budget > 0:
            total_spent = sum(x.inr_amount for x in db.query(ExpenseDB).filter(ExpenseDB.trip_id == trip.id, ExpenseDB.user_id == current_user.id).all())
            pct = (total_spent / trip.budget) * 100.0
            if pct >= 100:
                db.add(NotificationDB(id=f"ntf-{uuid.uuid4().hex[:8]}", user_id=current_user.id, trip_id=trip.id, title="Budget Limit Exceeded (100%+)", message=f"Spent ₹{int(total_spent):,} vs budget ₹{int(trip.budget):,}.", category="budget", priority="important"))
            elif pct >= 90:
                db.add(NotificationDB(id=f"ntf-{uuid.uuid4().hex[:8]}", user_id=current_user.id, trip_id=trip.id, title="Budget Critical (90%+ used)", message=f"You have used {round(pct, 1)}% of your ₹{int(trip.budget):,} budget.", category="budget", priority="important"))
            elif pct >= 80:
                db.add(NotificationDB(id=f"ntf-{uuid.uuid4().hex[:8]}", user_id=current_user.id, trip_id=trip.id, title="Budget Warning (80%+ used)", message=f"You have used {round(pct, 1)}% of your ₹{int(trip.budget):,} budget.", category="budget", priority="warning"))
            db.commit()

    return serialize_expense(exp)


@router.put("/expenses/{expense_id}")
async def update_expense(expense_id: str, req: ExpenseIn, current_user: UserDB = Depends(get_current_user), db: Session = Depends(get_db)):
    exp = db.query(ExpenseDB).filter(ExpenseDB.id == expense_id, ExpenseDB.user_id == current_user.id).first()
    if not exp:
        raise HTTPException(status_code=404, detail="Expense not found")
    fx = await currency_service.convert_currency(req.amount, req.currency, "INR")
    exp.category = req.category
    exp.amount = round(req.amount, 2)
    exp.currency = req.currency.upper()
    exp.inr_amount = round(fx.inr_equivalent, 2)
    exp.exchange_rate = fx.rate
    exp.rate_label = fx.data_label
    exp.description = req.description
    exp.date = req.date
    db.commit()
    db.refresh(exp)
    return serialize_expense(exp)


@router.delete("/expenses/{expense_id}")
async def delete_expense(expense_id: str, current_user: UserDB = Depends(get_current_user), db: Session = Depends(get_db)):
    exp = db.query(ExpenseDB).filter(ExpenseDB.id == expense_id, ExpenseDB.user_id == current_user.id).first()
    if not exp:
        raise HTTPException(status_code=404, detail="Expense not found")
    db.delete(exp)
    db.commit()
    return {"deleted": True}


@router.get("/expenses/summary")
async def expenses_summary(trip_id: Optional[str] = None, current_user: UserDB = Depends(get_current_user), db: Session = Depends(get_db)):
    trip = (
        db.query(TripDB).filter(TripDB.id == trip_id, TripDB.user_id == current_user.id).first()
        if trip_id
        else db.query(TripDB).filter(TripDB.user_id == current_user.id).order_by(TripDB.created_at.desc()).first()
    )
    q = db.query(ExpenseDB).filter(ExpenseDB.user_id == current_user.id)
    if trip:
        q = q.filter(ExpenseDB.trip_id == trip.id)
    items = q.order_by(ExpenseDB.date.asc()).all()

    total_spent = round(sum(e.inr_amount for e in items), 2)
    budget = trip.budget if trip else 30000.0
    bb = json.loads(trip.budget_breakdown_json or "{}") if trip else {}

    cats = ["food", "transport", "accommodation", "shopping", "entertainment", "other"]
    by_cat = {c: 0.0 for c in cats}
    daily_map: dict[str, float] = {}
    for e in items:
        by_cat[e.category] = round(by_cat.get(e.category, 0.0) + e.inr_amount, 2)
        daily_map[e.date] = round(daily_map.get(e.date, 0.0) + e.inr_amount, 2)

    planned_map = {
        "food": float(bb.get("food_inr", budget * 0.16)),
        "transport": float(bb.get("transport_inr", budget * 0.35)),
        "accommodation": float(bb.get("accommodation_inr", budget * 0.30)),
        "shopping": float(bb.get("buffer_inr", budget * 0.05)),
        "entertainment": float(bb.get("sightseeing_inr", budget * 0.10)),
        "other": float(bb.get("local_transport_inr", budget * 0.04)),
    }
    pct = round((total_spent / budget) * 100, 1) if budget > 0 else 0.0
    return {
        "trip_id": trip.id if trip else None,
        "total_budget_inr": budget,
        "total_spent_inr": total_spent,
        "remaining_inr": round(budget - total_spent, 2),
        "percent_used": pct,
        "alert_level": "exceeded" if pct >= 100 else "critical" if pct >= 90 else "warning" if pct >= 80 else "ok",
        "by_category": by_cat,
        "planned_vs_actual": [{"category": c.title(), "planned": round(planned_map[c], 0), "actual": round(by_cat[c], 0)} for c in cats],
        "daily_spending": [{"date": d, "amount": amt} for d, amt in daily_map.items()],
        "expenses": [serialize_expense(e) for e in items],
    }


@router.get("/weather")
async def get_weather(destination: str = Query("Singapore"), simulate_rain: bool = False):
    return await weather_service.get_weather_forecast(destination, force_rain_demo=simulate_rain)


@router.get("/currency")
async def get_currency(amount: float = 1.0, from_currency: str = "SGD", to_currency: str = "INR"):
    return await currency_service.convert_currency(amount, from_currency, to_currency)


@router.post("/currency/convert")
async def post_currency(req: CurrencyConvertRequest):
    return await currency_service.convert_currency(req.amount, req.from_currency, req.to_currency)


@router.get("/places")
async def get_places(destination: str = Query("Singapore"), interest: Optional[str] = None):
    return await guide_service.get_travel_guide(destination, interest)


@router.post("/maps/route")
async def post_route(req: RouteRequest):
    return await navigation_service.compute_route(req)


@router.post("/agent/chat")
async def post_agent_chat(req: AgentChatRequest, current_user: UserDB = Depends(get_current_user)):
    return await handle_agent_chat(req)

