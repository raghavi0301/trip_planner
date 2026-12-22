"""Amadeus API service for transport & hotel search with explicit DEMO DATA fallback."""

from __future__ import annotations

from typing import Dict, List
import httpx

from config import get_settings


async def _get_amadeus_token() -> str | None:
    s = get_settings()
    if not s.amadeus_client_id.strip() or not s.amadeus_client_secret.strip():
        return None
    try:
        async with httpx.AsyncClient(timeout=6.0) as client:
            resp = await client.post(
                f"{s.amadeus_base_url}/v1/security/oauth2/token",
                data={
                    "grant_type": "client_credentials",
                    "client_id": s.amadeus_client_id.strip(),
                    "client_secret": s.amadeus_client_secret.strip(),
                },
            )
            if resp.status_code == 200:
                return resp.json().get("access_token")
    except Exception:
        return None
    return None


async def search_transport_options(
    origin: str,
    destination: str,
    travellers: int,
    transport_pref: str = "any",
) -> List[Dict]:
    """Search transport options (Flight via Amadeus if configured, plus Train/Bus/Car DEMO DATA)."""
    options: List[Dict] = []
    token = await _get_amadeus_token()

    if token and transport_pref in ("any", "flight"):
        try:
            # Attempt live Amadeus flight offers if IATA codes are standard 3-letter or mapped
            iata = {"chennai": "MAA", "bengaluru": "BLR", "delhi": "DEL", "mumbai": "BOM", "coimbatore": "CJB", "singapore": "SIN", "goa": "GOI"}
            orig_code = iata.get(origin.lower().strip())
            dest_code = iata.get(destination.lower().strip())
            if orig_code and dest_code:
                s = get_settings()
                async with httpx.AsyncClient(timeout=8.0) as client:
                    r = await client.get(
                        f"{s.amadeus_base_url}/v2/shopping/flight-offers",
                        headers={"Authorization": f"Bearer {token}"},
                        params={"originLocationCode": orig_code, "destinationLocationCode": dest_code, "adults": travellers, "max": 2, "currencyCode": "INR"},
                    )
                    if r.status_code == 200:
                        for idx, offer in enumerate(r.json().get("data", [])[:2]):
                            total_p = float(offer["price"]["total"])
                            options.append({
                                "id": f"tr-live-{idx+1}",
                                "mode": "flight",
                                "provider": "Amadeus Live Flight",
                                "route_label": f"{orig_code} ⇄ {dest_code}",
                                "departure_time": "08:30",
                                "arrival_time": "10:15",
                                "duration_hours": 1.75,
                                "price_per_person_inr": round(total_p / max(1, travellers), 0),
                                "total_roundtrip_inr": round(total_p, 0),
                                "comfort_score": 9.0,
                                "available": True,
                                "data_source": "LIVE DATA",
                            })
        except Exception:
            pass

    # Realistic multi-modal DEMO DATA (roundtrip for all travellers)
    is_ooty = "ooty" in destination.lower()
    demo_pool = [
        {
            "id": "tr-bus-1",
            "mode": "bus",
            "provider": "SETC / KPN AC Sleeper",
            "route_label": f"{origin} ⇄ {destination}" + (" (via Mettupalayam)" if is_ooty else ""),
            "departure_time": "21:30",
            "arrival_time": "06:45",
            "duration_hours": 9.25,
            "price_per_person_inr": 1450.0,
            "total_roundtrip_inr": float(1450 * travellers),
            "comfort_score": 6.8,
            "available": True,
            "data_source": "DEMO DATA",
        },
        {
            "id": "tr-train-1",
            "mode": "train",
            "provider": "Nilgiri Express (3A) + Toy Train" if is_ooty else "Indian Railways 3A Express",
            "route_label": f"{origin} ⇄ {destination}",
            "departure_time": "21:05",
            "arrival_time": "08:30",
            "duration_hours": 11.4,
            "price_per_person_inr": 1750.0,
            "total_roundtrip_inr": float(1750 * travellers),
            "comfort_score": 8.2,
            "available": True,
            "data_source": "DEMO DATA",
        },
        {
            "id": "tr-car-1",
            "mode": "car",
            "provider": "Savaari / Outstation Sedan",
            "route_label": f"{origin} ⇄ {destination} Private Cab",
            "departure_time": "06:00",
            "arrival_time": "14:30",
            "duration_hours": 8.5,
            "price_per_person_inr": round(9200 / max(1, travellers), 0),
            "total_roundtrip_inr": 9200.0,
            "comfort_score": 8.8,
            "available": True,
            "data_source": "DEMO DATA",
        },
        {
            "id": "tr-flight-1",
            "mode": "flight",
            "provider": "IndiGo + Airport Cab" if is_ooty else "IndiGo Saver",
            "route_label": f"{origin} ⇄ Coimbatore + {destination}" if is_ooty else f"{origin} ⇄ {destination}",
            "departure_time": "07:15",
            "arrival_time": "11:00",
            "duration_hours": 3.75,
            "price_per_person_inr": 5600.0,
            "total_roundtrip_inr": float(5600 * travellers),
            "comfort_score": 9.3,
            "available": True,
            "data_source": "DEMO DATA",
        },
    ]

    if not options:
        options = demo_pool
    else:
        options.extend([o for o in demo_pool if o["mode"] != "flight"])

    if transport_pref and transport_pref != "any":
        preferred = [o for o in options if o["mode"] == transport_pref.lower()]
        others = [o for o in options if o["mode"] != transport_pref.lower()]
        return preferred + others
    return options


async def search_hotel_options(
    destination: str,
    nights: int,
    accommodation_pref: str = "budget",
) -> List[Dict]:
    """Search hotel options with realistic DEMO DATA fallback."""
    nights = max(1, nights)
    dest_title = destination.strip().title()
    is_ooty = "ooty" in destination.lower()

    hotels = [
        {
            "id": "ht-budget-1",
            "name": "Nilgiri Valley Stay" if is_ooty else f"{dest_title} Central Inn",
            "tier": "budget",
            "price_per_night_inr": 2100.0,
            "total_stay_inr": float(2100 * nights),
            "rating": 4.2,
            "location": "Charring Cross, Ooty" if is_ooty else f"Central {dest_title}",
            "distance_to_center_km": 0.9,
            "amenities": ["Free Wi-Fi", "Hot Water", "Breakfast Included", "24h Desk"],
            "image_url": "https://images.unsplash.com/photo-1566073771259-6a8506099945?auto=format&fit=crop&w=800&q=80",
            "available": True,
            "data_source": "DEMO DATA",
        },
        {
            "id": "ht-budget-2",
            "name": "Pine Crest Cottage" if is_ooty else f"{dest_title} Heritage Hostel & Rooms",
            "tier": "budget",
            "price_per_night_inr": 2250.0,
            "total_stay_inr": float(2250 * nights),
            "rating": 4.4,
            "location": "Botanical Garden Road, Ooty" if is_ooty else f"Old Town, {dest_title}",
            "distance_to_center_km": 1.2,
            "amenities": ["Free Wi-Fi", "Mountain View", "Tea Maker", "Parking"],
            "image_url": "https://images.unsplash.com/photo-1582719478250-c89cae4dc85b?auto=format&fit=crop&w=800&q=80",
            "available": True,
            "data_source": "DEMO DATA",
        },
        {
            "id": "ht-mid-1",
            "name": "Tea Estate Boutique Lodge" if is_ooty else f"{dest_title} Grand Comfort",
            "tier": "mid-range",
            "price_per_night_inr": 3600.0,
            "total_stay_inr": float(3600 * nights),
            "rating": 4.6,
            "location": "Coonoor Road, Ooty" if is_ooty else f"Main Boulevard, {dest_title}",
            "distance_to_center_km": 1.8,
            "amenities": ["Breakfast", "Heater", "Valley View", "Room Service", "Wi-Fi"],
            "image_url": "https://images.unsplash.com/photo-1542314831-068cd1dbfeeb?auto=format&fit=crop&w=800&q=80",
            "available": True,
            "data_source": "DEMO DATA",
        },
        {
            "id": "ht-resort-1",
            "name": "Savoy Heritage Hill Resort" if is_ooty else f"{dest_title} Luxury Resort",
            "tier": "resort",
            "price_per_night_inr": 6500.0,
            "total_stay_inr": float(6500 * nights),
            "rating": 4.9,
            "location": "Sylks Road, Ooty" if is_ooty else f"Scenic Ridge, {dest_title}",
            "distance_to_center_km": 2.4,
            "amenities": ["Spa", "Fine Dining", "Bonfire", "Concierge", "Wi-Fi"],
            "image_url": "https://images.unsplash.com/photo-1571896349842-33c89424de2d?auto=format&fit=crop&w=800&q=80",
            "available": True,
            "data_source": "DEMO DATA",
        },
    ]

    if accommodation_pref:
        pref_l = accommodation_pref.lower()
        preferred = [h for h in hotels if pref_l in h["tier"]]
        others = [h for h in hotels if pref_l not in h["tier"]]
        return preferred + others
    return hotels
