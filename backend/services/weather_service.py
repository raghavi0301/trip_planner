"""Weather service (OpenWeather API with DEMO DATA fallback)."""

from __future__ import annotations

from typing import Dict
import httpx

from config import get_settings


async def get_destination_weather(destination: str) -> Dict:
    s = get_settings()
    if s.openweather_api_key.strip():
        try:
            async with httpx.AsyncClient(timeout=5.0) as client:
                r = await client.get(
                    "https://api.openweathermap.org/data/2.5/weather",
                    params={"q": destination, "appid": s.openweather_api_key.strip(), "units": "metric"},
                )
                if r.status_code == 200:
                    d = r.json()
                    cond = d["weather"][0]["main"]
                    return {
                        "temp_c": round(float(d["main"]["temp"]), 1),
                        "condition": cond,
                        "rain_risk": "rain" in cond.lower() or "storm" in cond.lower(),
                        "data_source": "LIVE DATA",
                    }
        except Exception:
            pass

    is_hill = any(k in destination.lower() for k in ("ooty", "munnar", "coorg", "shimla", "manali"))
    return {
        "temp_c": 17.5 if is_hill else 28.0,
        "condition": "Cool Mist & Clouds" if is_hill else "Partly Cloudy",
        "rain_risk": False,
        "data_source": "DEMO DATA",
    }

