"""Smart Navigation service using Google Routes API with Haversine fallback."""

from __future__ import annotations

import math
from typing import List
import httpx

from ..config import get_settings
from ..models.schemas import RouteRequest, RouteResponse


def haversine_km(lat1: float, lng1: float, lat2: float, lng2: float) -> float:
    r = 6371.0
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp = math.radians(lat2 - lat1)
    dl = math.radians(lng2 - lng1)
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return round(2 * r * math.atan2(math.sqrt(a), math.sqrt(1 - a)), 2)


async def compute_route(req: RouteRequest) -> RouteResponse:
    settings = get_settings()
    if settings.google_maps_api_key.strip():
        try:
            headers = {
                "X-Goog-Api-Key": settings.google_maps_api_key.strip(),
                "X-Goog-FieldMask": "routes.duration,routes.distanceMeters,routes.legs.steps.navigationInstruction",
                "Content-Type": "application/json",
            }
            body = {
                "origin": {"location": {"latLng": {"latitude": req.origin_lat, "longitude": req.origin_lng}}},
                "destination": {"location": {"latLng": {"latitude": req.dest_lat, "longitude": req.dest_lng}}},
                "travelMode": req.mode,
            }
            async with httpx.AsyncClient(timeout=8.0) as client:
                resp = await client.post(
                    "https://routes.googleapis.com/directions/v2:computeRoutes",
                    headers=headers,
                    json=body,
                )
            if resp.status_code == 200:
                routes = resp.json().get("routes", [])
                if routes:
                    r0 = routes[0]
                    dist_km = round(float(r0.get("distanceMeters", 0)) / 1000.0, 2)
                    dur_sec = int(str(r0.get("duration", "0s")).rstrip("s") or 0)
                    dur_min = max(1, round(dur_sec / 60))
                    steps: List[str] = []
                    for leg in r0.get("legs", []):
                        for st in leg.get("steps", [])[:8]:
                            inst = st.get("navigationInstruction", {}).get("instructions")
                            if inst:
                                steps.append(inst)
                    if not steps:
                        steps = [f"Follow {req.mode.lower()} route for {dist_km} km ({dur_min} min)."]
                    return RouteResponse(
                        distance_km=dist_km,
                        duration_minutes=dur_min,
                        mode=req.mode,
                        polyline=[[req.origin_lat, req.origin_lng], [req.dest_lat, req.dest_lng]],
                        steps=steps,
                        data_label="Live",
                    )
        except Exception:
            pass

    dist = haversine_km(req.origin_lat, req.origin_lng, req.dest_lat, req.dest_lng)
    speed_kmh = 4.5 if req.mode == "WALK" else 28.0
    duration_min = max(3, int(round((dist / speed_kmh) * 60)))
    mid_lat = round((req.origin_lat + req.dest_lat) / 2 + 0.0015, 6)
    mid_lng = round((req.origin_lng + req.dest_lng) / 2 - 0.0015, 6)
    return RouteResponse(
        distance_km=dist,
        duration_minutes=duration_min,
        mode=req.mode,
        polyline=[
            [req.origin_lat, req.origin_lng],
            [mid_lat, mid_lng],
            [req.dest_lat, req.dest_lng],
        ],
        steps=[
            f"Head from origin ({req.origin_lat:.4f}, {req.origin_lng:.4f}) towards destination.",
            f"Estimated straight-line/urban {req.mode.lower()} distance: {dist} km.",
            f"Arrive at destination in ~{duration_min} mins.",
        ],
        data_label="Estimated",
    )

