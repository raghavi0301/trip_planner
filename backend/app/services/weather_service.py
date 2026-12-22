"""Weather intelligence service using OpenWeather with Demo fallback."""

from __future__ import annotations

from datetime import datetime, timedelta
from typing import List
import httpx

from ..config import get_settings
from ..models.schemas import WeatherItem, WeatherResponse


def _build_demo_weather(destination: str, rainy_tomorrow: bool = False) -> WeatherResponse:
    now = datetime.now()
    base_temp = 29.0 if any(k in destination.lower() for k in ["singapore", "goa", "bali", "bangkok", "dubai", "chennai"]) else 22.0

    current = WeatherItem(
        datetime_str=now.strftime("%Y-%m-%d %H:00"),
        temp_c=base_temp,
        feels_like_c=base_temp + 1.5,
        humidity=74,
        rain_probability=20,
        condition="Partly Cloudy",
        description="Warm with light breeze (Demo weather)",
        icon="02d",
        is_rainy=False,
    )

    hourly: List[WeatherItem] = []
    for step in range(1, 9):
        dt = now + timedelta(hours=step * 3)
        is_rain = rainy_tomorrow and (dt.date() > now.date())
        hourly.append(
            WeatherItem(
                datetime_str=dt.strftime("%Y-%m-%d %H:00"),
                temp_c=round(base_temp - (2.0 if is_rain else 0.5 * (step % 3)), 1),
                feels_like_c=round(base_temp + 1.0, 1),
                humidity=88 if is_rain else 72,
                rain_probability=80 if is_rain else 20,
                condition="Rain" if is_rain else "Clouds",
                description="Moderate tropical showers" if is_rain else "Scattered clouds",
                icon="10d" if is_rain else "03d",
                is_rainy=is_rain,
            )
        )

    daily: List[WeatherItem] = []
    for d in range(5):
        day_dt = now + timedelta(days=d)
        is_rain = (d == 1) if rainy_tomorrow else (d == 2)
        daily.append(
            WeatherItem(
                datetime_str=day_dt.strftime("%Y-%m-%d"),
                temp_c=round(base_temp - (2.5 if is_rain else 0.0), 1),
                feels_like_c=round(base_temp + 1.0, 1),
                humidity=86 if is_rain else 70,
                rain_probability=82 if is_rain else 18,
                condition="Rain" if is_rain else "Clear",
                description="Showers expected; prefer indoor attractions" if is_rain else "Pleasant sightseeing weather",
                icon="10d" if is_rain else "01d",
                is_rainy=is_rain,
            )
        )

    warnings = []
    if any(item.is_rainy for item in daily):
        warnings.append("Rain expected on upcoming day(s). Outdoor slots can be swapped to indoor alternatives.")

    return WeatherResponse(
        destination=destination,
        current=current,
        hourly=hourly,
        daily=daily,
        warnings=warnings,
        indoor_suggestions=[
            "National / City Museum & Art Gallery",
            "Indoor Botanical Conservatory or Aquarium",
            "Local Food Hall / Heritage Market",
            "Cultural Performance or Science Centre",
        ],
        data_label="Demo",
    )


async def get_weather_forecast(destination: str, force_rain_demo: bool = False) -> WeatherResponse:
    settings = get_settings()
    if force_rain_demo or not settings.openweather_api_key.strip():
        return _build_demo_weather(destination, rainy_tomorrow=force_rain_demo)

    api_key = settings.openweather_api_key.strip()
    try:
        async with httpx.AsyncClient(timeout=8.0) as client:
            cur_resp = await client.get(
                "https://api.openweathermap.org/data/2.5/weather",
                params={"q": destination, "appid": api_key, "units": "metric"},
            )
            fc_resp = await client.get(
                "https://api.openweathermap.org/data/2.5/forecast",
                params={"q": destination, "appid": api_key, "units": "metric"},
            )

        if cur_resp.status_code != 200 or fc_resp.status_code != 200:
            return _build_demo_weather(destination, rainy_tomorrow=force_rain_demo)

        cur = cur_resp.json()
        fc = fc_resp.json()

        cur_cond = cur["weather"][0]["main"]
        current = WeatherItem(
            datetime_str=datetime.now().strftime("%Y-%m-%d %H:00"),
            temp_c=round(float(cur["main"]["temp"]), 1),
            feels_like_c=round(float(cur["main"]["feels_like"]), 1),
            humidity=int(cur["main"]["humidity"]),
            rain_probability=80 if "rain" in cur_cond.lower() else 15,
            condition=cur_cond,
            description=cur["weather"][0]["description"].title(),
            icon=cur["weather"][0].get("icon", "01d"),
            is_rainy="rain" in cur_cond.lower() or "storm" in cur_cond.lower(),
        )

        hourly: List[WeatherItem] = []
        daily_buckets = {}
        for entry in fc.get("list", []):
            dt_txt = entry["dt_txt"]
            cond = entry["weather"][0]["main"]
            pop = int(round(float(entry.get("pop", 0)) * 100))
            is_rainy = pop >= 50 or "rain" in cond.lower() or "storm" in cond.lower()
            item = WeatherItem(
                datetime_str=dt_txt[:16],
                temp_c=round(float(entry["main"]["temp"]), 1),
                feels_like_c=round(float(entry["main"]["feels_like"]), 1),
                humidity=int(entry["main"]["humidity"]),
                rain_probability=pop,
                condition=cond,
                description=entry["weather"][0]["description"].title(),
                icon=entry["weather"][0].get("icon", "01d"),
                is_rainy=is_rainy,
            )
            if len(hourly) < 12:
                hourly.append(item)

            day_key = dt_txt[:10]
            daily_buckets.setdefault(day_key, []).append(item)

        daily: List[WeatherItem] = []
        for day_key, items in list(daily_buckets.items())[:5]:
            avg_temp = round(sum(i.temp_c for i in items) / len(items), 1)
            max_pop = max(i.rain_probability for i in items)
            rainy = any(i.is_rainy for i in items) or max_pop >= 50
            rep = items[len(items) // 2]
            daily.append(
                WeatherItem(
                    datetime_str=day_key,
                    temp_c=avg_temp,
                    feels_like_c=rep.feels_like_c,
                    humidity=rep.humidity,
                    rain_probability=max_pop,
                    condition="Rain" if rainy else rep.condition,
                    description="Rain expected; consider indoor alternatives" if rainy else rep.description,
                    icon="10d" if rainy else rep.icon,
                    is_rainy=rainy,
                )
            )

        warnings = []
        if any(d.is_rainy for d in daily):
            rainy_days = [d.datetime_str for d in daily if d.is_rainy]
            warnings.append(f"Rain likely on {', '.join(rainy_days)}. Outdoor activities may need indoor backups.")

        return WeatherResponse(
            destination=cur.get("name", destination),
            current=current,
            hourly=hourly,
            daily=daily,
            warnings=warnings,
            indoor_suggestions=[
                "Local Museums & Heritage Galleries",
                "Indoor Markets & Food Halls",
                "Aquarium / Conservatory / Cultural Theatre",
            ],
            data_label="Live",
        )
    except Exception:
        return _build_demo_weather(destination, rainy_tomorrow=force_rain_demo)

