"""Routing & distance service (Google Maps Routes API / Haversine fallback)."""

from __future__ import annotations

import math
from typing import Dict
import httpx

from config import get_settings


def haversine_km(lat1: float, lng1: float, lat2: float, lng2: float) -> float:
    r = 6371.0
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp = math.radians(lat2 - lat1)
    dl = math.radians(lng2 - lng1)
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return round(2 * r * math.atan2(math.sqrt(a), math.sqrt(1 - a)), 2)


async def get_segment_travel(lat1: float, lng1: float, lat2: float, lng2: float) -> Dict:
    s = get_settings()
    if s.google_maps_api_key.strip():
        try:
            async with httpx.AsyncClient(timeout=5.0) as client:
                r = await client.post(
                    "https://routes.googleapis.com/directions/v2:computeRoutes",
                    headers={
                        "X-Goog-Api-Key": s.google_maps_api_key.strip(),
                        "X-Goog-FieldMask": "routes.distanceMeters,routes.duration",
                    },
                    json={
                        "origin": {"location": {"latLng": {"latitude": lat1, "longitude": lng1}}},
                        "destination": {"location": {"latLng": {"latitude": lat2, "longitude": lng2}}},
                        "travelMode": "DRIVE",
                    },
                )
                if r.status_code == 200 and r.json().get("routes"):
                    rt = r.json()["routes"][0]
                    dist_km = round(float(rt.get("distanceMeters", 0)) / 1000.0, 2)
                    dur_min = max(5, round(int(str(rt.get("duration", "0s")).rstrip("s") or 0) / 60))
                    return {"distance_km": dist_km, "travel_time_min": dur_min, "data_source": "LIVE DATA"}
        except Exception:
            pass

    dist = haversine_km(lat1, lng1, lat2, lng2)
    # Hill-station / urban average ~22 km/h
    mins = max(6, int(round((dist / 22.0) * 60)))
    return {"distance_km": dist, "travel_time_min": mins, "data_source": "DEMO DATA"}

