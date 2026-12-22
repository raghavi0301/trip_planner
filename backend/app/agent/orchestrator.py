"""Central AI Travel Agent: Gemini tool-calling orchestrator with Demo AI fallback."""

from __future__ import annotations

from datetime import datetime, timedelta
import json
import re
from typing import Any, Dict, List, Optional

from ..config import get_settings
from ..models.schemas import (
    AgentChatRequest,
    AgentChatResponse,
    ExpenseCreate,
    TripPlanRequest,
)
from ..services import booking_alert_service, currency_service, expense_service, guide_service, planner_service, weather_service
from ..services.storage import get_storage


def _translate_greeting(text: str, lang: str) -> str:
    if lang == "ta":
        return f"வணக்கம்! (Tamil mode) {text}"
    if lang == "hi":
        return f"नमस्ते! (Hindi mode) {text}"
    return text


async def _run_gemini_agent(req: AgentChatRequest) -> Optional[AgentChatResponse]:
    settings = get_settings()
    if not settings.gemini_api_key.strip():
        return None

    try:
        from google import genai
        from google.genai import types

        client = genai.Client(api_key=settings.gemini_api_key.strip())
        storage = get_storage()
        active_trip = storage.get_trip(req.trip_id or "active")

        tools_used: List[str] = []
        side_effects: Dict[str, Any] = {}

        # Tool wrappers for Gemini function calling
        async def tool_plan_trip(
            destination: str,
            total_budget_inr: float = 30000.0,
            days: int = 3,
            origin: str = "Chennai",
            travellers: int = 1,
        ) -> str:
            tools_used.append("plan_trip")
            dep = (datetime.now() + timedelta(days=5)).strftime("%Y-%m-%d")
            ret = (datetime.now() + timedelta(days=5 + max(1, days) - 1)).strftime("%Y-%m-%d")
            plan_req = TripPlanRequest(
                origin=origin,
                destination=destination,
                departure_date=dep,
                return_date=ret,
                total_budget_inr=total_budget_inr,
                travellers=travellers,
            )
            trip = await planner_service.generate_trip_plan(plan_req)
            side_effects["updated_trip"] = trip
            return json.dumps({"summary": trip.summary, "currency": trip.currency_code, "rate_to_inr": trip.exchange_rate_to_inr})

        async def tool_get_weather(destination: str) -> str:
            tools_used.append("get_weather_forecast")
            w = await weather_service.get_weather_forecast(destination)
            side_effects["weather"] = w
            return json.dumps({
                "destination": w.destination,
                "current": w.current.model_dump(),
                "warnings": w.warnings,
                "data_label": w.data_label,
            })

        async def tool_adapt_rain(day_number: int = 2) -> str:
            tools_used.append("adapt_itinerary_for_rain")
            trip_dict = storage.get_trip(req.trip_id or "active")
            if not trip_dict:
                return json.dumps({"error": "No active trip found. Please plan a trip first."})
            updated = await planner_service.adapt_itinerary_for_rain(trip_dict, day_number=day_number)
            side_effects["updated_trip"] = updated
            return json.dumps({"status": "updated", "day": day_number, "activities": [a.title for a in updated.itinerary[min(day_number - 1, len(updated.itinerary) - 1)].activities]})

        async def tool_convert_currency(amount: float, from_currency: str, to_currency: str = "INR") -> str:
            tools_used.append("convert_currency")
            fx = await currency_service.convert_currency(amount, from_currency, to_currency)
            side_effects["currency"] = fx
            return json.dumps(fx.model_dump())

        async def tool_get_guide(destination: str, interest: str = "") -> str:
            tools_used.append("get_travel_guide")
            g = await guide_service.get_travel_guide(destination, interest or None)
            side_effects["places"] = g.attractions[:5]
            return json.dumps({"overview": g.overview, "food": g.local_food, "top_places": [p.name for p in g.attractions[:5]]})

        async def tool_add_expense(title: str, category: str, amount: float, currency: str = "INR") -> str:
            tools_used.append("add_expense")
            valid_cat = category if category in {"food", "transport", "accommodation", "shopping", "entertainment"} else "food"
            rec = await expense_service.add_expense(
                ExpenseCreate(
                    trip_id=req.trip_id or "active",
                    title=title,
                    category=valid_cat,  # type: ignore[arg-type]
                    amount=amount,
                    currency=currency,
                    date=datetime.now().strftime("%Y-%m-%d"),
                )
            )
            side_effects["expense_added"] = rec
            return json.dumps(rec.model_dump())

        lang_name = {"en": "English", "ta": "Tamil", "hi": "Hindi"}.get(req.language, "English")
        context_note = f"Active trip: {active_trip['summary']}" if active_trip else "No active trip yet."
        system_instruction = (
            f"You are SoonaPaana AI, an intelligent, budget-aware travel planning assistant. "
            f"Respond in {lang_name}. {context_note} "
            f"Use your tools to plan trips, check weather, adapt itineraries for rain, convert currency, look up guides/places, and log expenses. "
            f"Always clearly distinguish Live data vs Estimated/Demo values."
        )

        # Gemini function declarations using Python functions
        config = types.GenerateContentConfig(
            system_instruction=system_instruction,
            tools=[
                tool_plan_trip,
                tool_get_weather,
                tool_adapt_rain,
                tool_convert_currency,
                tool_get_guide,
                tool_add_expense,
            ],
            temperature=0.4,
        )

        response = await client.aio.models.generate_content(
            model=settings.gemini_model,
            contents=req.message,
            config=config,
        )
        reply_text = response.text or "I've updated your travel details using the tools."
        return AgentChatResponse(
            reply=reply_text,
            language=req.language,
            tools_used=list(dict.fromkeys(tools_used)),
            updated_trip=side_effects.get("updated_trip"),
            weather=side_effects.get("weather"),
            currency=side_effects.get("currency"),
            places=side_effects.get("places"),
            expense_added=side_effects.get("expense_added"),
            alerts=booking_alert_service.list_alerts(req.trip_id or "active")[:3],
            data_label="Live",
        )
    except Exception:
        return None


async def handle_agent_chat(req: AgentChatRequest) -> AgentChatResponse:
    # Try live Gemini tool-calling agent first
    gemini_res = await _run_gemini_agent(req)
    if gemini_res is not None:
        return gemini_res

    # Intelligent deterministic Demo AI tool-calling fallback
    msg = req.message.strip()
    lower = msg.lower()
    storage = get_storage()
    active_trip = storage.get_trip(req.trip_id or "active")
    tools_used: List[str] = []

    # 1. Rain / weather itinerary adaptation (Example 2)
    if any(w in lower for w in ["rain", "raining", "storm", "weather change", "indoor"]):
        dest = active_trip["request"]["destination"] if active_trip else "Singapore"
        tools_used.extend(["get_weather_forecast", "adapt_itinerary_for_rain"])
        weather = await weather_service.get_weather_forecast(dest, force_rain_demo=True)
        updated_trip = None
        if active_trip:
            updated_trip = await planner_service.adapt_itinerary_for_rain(active_trip, day_number=2)
            reply = (
                f"I checked the forecast for {dest} (rain likely tomorrow, {weather.daily[1].rain_probability}% probability) "
                f"and updated Day 2 of your itinerary: outdoor activities were swapped to indoor alternatives like museums and covered food halls. "
                f"Your updated itinerary is saved."
            )
        else:
            reply = (
                f"Weather check for {dest}: rain is forecast tomorrow ({weather.daily[1].rain_probability}% probability). "
                f"Create a trip plan first and I can automatically swap outdoor slots to indoor alternatives!"
            )
        return AgentChatResponse(
            reply=_translate_greeting(reply, req.language),
            language=req.language,
            tools_used=tools_used,
            updated_trip=updated_trip,
            weather=weather,
            alerts=booking_alert_service.list_alerts(req.trip_id or "active")[:3],
            data_label="Demo",
        )

    # 2. Trip planning intent (Example 1)
    if any(w in lower for w in ["plan", "trip to", "itinerary for", "visit "]):
        tools_used.extend(["plan_trip", "get_weather_forecast", "convert_currency", "get_travel_guide"])
        dest_match = re.search(r"(?:to|for|visit)\s+([a-zA-Z\s]{2,25}?)(?:\s+within|\s+under|\s+for|\s+in|$|,|\.)", lower)
        destination = dest_match.group(1).strip().title() if dest_match else "Singapore"

        budget_match = re.search(r"(?:₹|rs\.?|inr)?\s*(\d[\d,]{3,7})", lower)
        budget = float(budget_match.group(1).replace(",", "")) if budget_match else 30000.0

        days = 3
        if "two" in lower or "2-day" in lower or "2 day" in lower:
            days = 2
        elif "four" in lower or "4-day" in lower or "4 day" in lower:
            days = 4
        elif "five" in lower or "5-day" in lower or "5 day" in lower:
            days = 5

        dep = (datetime.now() + timedelta(days=5)).strftime("%Y-%m-%d")
        ret = (datetime.now() + timedelta(days=5 + days - 1)).strftime("%Y-%m-%d")
        plan_req = TripPlanRequest(
            origin="Chennai",
            destination=destination,
            departure_date=dep,
            return_date=ret,
            total_budget_inr=budget,
            travellers=1,
        )
        trip = await planner_service.generate_trip_plan(plan_req)
        weather = await weather_service.get_weather_forecast(destination)
        fx = await currency_service.convert_currency(1.0, trip.currency_code, "INR")

        reply = (
            f"I've planned a {days}-day trip to {destination} within ₹{int(budget):,} (Estimated total: ₹{int(trip.budget_breakdown.total_estimated_inr):,}).\n"
            f"• Currency: 1 {trip.currency_code} = ₹{fx.rate} ({fx.data_label})\n"
            f"• Weather: {weather.current.condition}, {weather.current.temp_c}°C ({weather.data_label})\n"
            f"• Dates assumed: {dep} to {ret} from Chennai. Let me know your exact origin or dates if you'd like to adjust!"
        )
        return AgentChatResponse(
            reply=_translate_greeting(reply, req.language),
            language=req.language,
            tools_used=tools_used,
            updated_trip=trip,
            weather=weather,
            currency=fx,
            alerts=booking_alert_service.list_alerts(trip.id)[:3],
            data_label="Demo",
        )

    # 3. Currency conversion intent
    fx_match = re.search(r"(\d+(?:\.\d+)?)\s*(usd|eur|gbp|aed|sgd|jpy|thb|aud|inr)\s*(?:to|in)\s*(usd|eur|gbp|aed|sgd|jpy|thb|aud|inr)", lower)
    if fx_match or "currency" in lower or "exchange rate" in lower:
        tools_used.append("convert_currency")
        amt = float(fx_match.group(1)) if fx_match else 100.0
        src = fx_match.group(2).upper() if fx_match else (active_trip["currency_code"] if active_trip else "SGD")
        dst = fx_match.group(3).upper() if fx_match else "INR"
        fx = await currency_service.convert_currency(amt, src, dst)
        reply = f"{fx.amount} {fx.from_currency} = {fx.converted_amount} {fx.to_currency} (1 {fx.from_currency} = {fx.rate} {fx.to_currency}, INR equivalent: ₹{fx.inr_equivalent}) [{fx.data_label}]."
        return AgentChatResponse(
            reply=_translate_greeting(reply, req.language),
            language=req.language,
            tools_used=tools_used,
            currency=fx,
            data_label=fx.data_label,
        )

    # 4. Voice/text expense entry
    exp_match = re.search(r"(?:add|spent|log)\s+(?:expense\s+)?(\d+(?:\.\d+)?)\s*(inr|usd|sgd|eur|gbp|aed)?\s*(?:for|on)?\s*(.+)?", lower)
    if exp_match and any(w in lower for w in ["add expense", "spent", "log expense"]):
        tools_used.append("add_expense")
        amt = float(exp_match.group(1))
        curr = (exp_match.group(2) or "INR").upper()
        desc = (exp_match.group(3) or "Trip Expense").strip().title()
        cat = "food" if any(k in lower for k in ["food", "lunch", "dinner", "coffee"]) else "transport" if any(k in lower for k in ["taxi", "bus", "mrt", "train"]) else "shopping"
        rec = await expense_service.add_expense(
            ExpenseCreate(
                trip_id=req.trip_id or "active",
                title=desc,
                category=cat,  # type: ignore[arg-type]
                amount=amt,
                currency=curr,
                date=datetime.now().strftime("%Y-%m-%d"),
            )
        )
        reply = f"Logged expense: {rec.title} ({rec.amount} {rec.currency} = ₹{rec.amount_inr}) under {rec.category}."
        return AgentChatResponse(
            reply=_translate_greeting(reply, req.language),
            language=req.language,
            tools_used=tools_used,
            expense_added=rec,
            data_label="Demo",
        )

    # 5. Nearby places / travel guide
    if any(w in lower for w in ["nearby", "restaurant", "places", "guide", "attractions", "food"]):
        dest = active_trip["request"]["destination"] if active_trip else "Singapore"
        tools_used.append("get_travel_guide")
        guide = await guide_service.get_travel_guide(dest)
        places = guide.attractions[:4] + guide.nearby_facilities[:2]
        names = ", ".join(p.name for p in places[:4])
        reply = f"Top places & food in {guide.destination}: {names}. Local food picks: {', '.join(guide.local_food[:3])}."
        return AgentChatResponse(
            reply=_translate_greeting(reply, req.language),
            language=req.language,
            tools_used=tools_used,
            places=places,
            data_label=guide.data_label,
        )

    # Default helpful response
    dest_hint = active_trip["request"]["destination"] if active_trip else "Singapore"
    reply = (
        f"I'm SoonaPaana AI (Demo AI mode — add GEMINI_API_KEY in backend/.env for live Gemini tool calling). "
        f"Try asking: 'Plan a three-day trip to Singapore within ₹30,000', 'It is raining tomorrow. Change my itinerary', "
        f"'Convert 50 SGD to INR', or 'Find nearby restaurants in {dest_hint}'."
    )
    return AgentChatResponse(
        reply=_translate_greeting(reply, req.language),
        language=req.language,
        tools_used=tools_used,
        data_label="Demo",
    )

