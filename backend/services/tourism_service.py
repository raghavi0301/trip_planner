"""Tourism & Attractions service (OpenTripMap + curated DEMO DATA fallback)."""

from __future__ import annotations

from typing import Dict, List
import httpx

from config import get_settings

ATTRACTION_DB: Dict[str, List[Dict]] = {
    "ooty": [
        {"id": "ooty-1", "name": "Government Botanical Garden", "category": "nature", "description": "55-acre terraced botanical garden with rare flora and a 20-million-year-old fossilized tree.", "duration_hours": 2.5, "estimated_cost_inr": 100.0, "lat": 11.4193, "lng": 76.7113, "is_outdoor": True, "priority_score": 9.5, "food_nearby": "Earl's Secret / Sidewalk Cafe"},
        {"id": "ooty-2", "name": "Ooty Lake & Boat House", "category": "relaxation", "description": "Scenic artificial lake surrounded by eucalyptus groves with pedal & row boating.", "duration_hours": 2.0, "estimated_cost_inr": 350.0, "lat": 11.4046, "lng": 76.6902, "is_outdoor": True, "priority_score": 9.2, "food_nearby": "Lakeview Hot Chocolate & Corn"},
        {"id": "ooty-3", "name": "Doddabetta Peak", "category": "nature", "description": "Highest peak in the Nilgiris (2,637m) with panoramic valley views and telescope house.", "duration_hours": 2.0, "estimated_cost_inr": 60.0, "lat": 11.4006, "lng": 76.7358, "is_outdoor": True, "priority_score": 9.4, "food_nearby": "Nilgiri Tea & Varkey Stall"},
        {"id": "ooty-4", "name": "Tea Factory & Tea Museum", "category": "food", "description": "Indoor heritage tea processing tour with fresh Nilgiri tea tasting and chocolate shop.", "duration_hours": 1.5, "estimated_cost_inr": 80.0, "estimated_cost": 80, "lat": 11.4041, "lng": 76.7279, "is_outdoor": False, "priority_score": 8.9, "food_nearby": "Moddy's Homemade Chocolates"},
        {"id": "ooty-5", "name": "St. Stephen's Church & Rose Garden", "category": "historical", "description": "19th-century Gothic church and terraced rose garden with over 20,000 varieties.", "duration_hours": 2.0, "estimated_cost_inr": 100.0, "lat": 11.4066, "lng": 76.7094, "is_outdoor": True, "priority_score": 8.6, "food_nearby": "Hyderabad Biryani House"},
        {"id": "ooty-6", "name": "Pykara Lake & Waterfalls", "category": "adventure", "description": "Picturesque cascades and speedboat rides along the Pykara river.", "duration_hours": 2.5, "estimated_cost_inr": 300.0, "lat": 11.4601, "lng": 76.5978, "is_outdoor": True, "priority_score": 9.0, "food_nearby": "Pykara Boathouse Canteen"},
        {"id": "ooty-7", "name": "Government Tribal Museum", "category": "historical", "description": "Indoor cultural museum showcasing Toda, Kota, and Kurumba heritage.", "duration_hours": 1.5, "estimated_cost_inr": 50.0, "lat": 11.3910, "lng": 76.7042, "is_outdoor": False, "priority_score": 8.1, "food_nearby": "Nahar Sidewalk Cafe"},
        {"id": "ooty-8", "name": "Charring Cross & Tibetan Market", "category": "shopping", "description": "Bustling market for winter woollens, eucalyptus oil, spices, and homemade fudge.", "duration_hours": 2.0, "estimated_cost_inr": 400.0, "lat": 11.4118, "lng": 76.7034, "is_outdoor": False, "priority_score": 8.5, "food_nearby": "Shinkow's Chinese / Adyar Ananda Bhavan"},
    ],
    "goa": [
        {"id": "goa-1", "name": "Fort Aguada", "category": "historical", "description": "17th-century Portuguese fort overlooking the Arabian Sea.", "duration_hours": 2.0, "estimated_cost_inr": 100.0, "lat": 15.4922, "lng": 73.7737, "is_outdoor": True, "priority_score": 9.1, "food_nearby": "Sinquerim Beach Shacks"},
        {"id": "goa-2", "name": "Basilica of Bom Jesus", "category": "historical", "description": "UNESCO World Heritage baroque church in Old Goa.", "duration_hours": 1.5, "estimated_cost_inr": 0.0, "lat": 15.5009, "lng": 73.9116, "is_outdoor": False, "priority_score": 9.3, "food_nearby": "Old Goa Bakery"},
        {"id": "goa-3", "name": "Fontainhas Latin Quarter", "category": "shopping", "description": "Pastel heritage lanes, galleries, and Goan cafes.", "duration_hours": 2.0, "estimated_cost_inr": 300.0, "lat": 15.4968, "lng": 73.8305, "is_outdoor": True, "priority_score": 8.9, "food_nearby": "Venite & Viva Panjim"},
        {"id": "goa-4", "name": "Baga & Anjuna Coast", "category": "relaxation", "description": "Popular beaches, water sports, and sunset markets.", "duration_hours": 3.0, "estimated_cost_inr": 500.0, "lat": 15.5736, "lng": 73.7407, "is_outdoor": True, "priority_score": 9.0, "food_nearby": "Britto's / Curlies"},
        {"id": "goa-5", "name": "Goa State Museum", "category": "historical", "description": "Indoor museum of Goan sculptures and maritime history.", "duration_hours": 1.5, "estimated_cost_inr": 50.0, "lat": 15.4929, "lng": 73.8364, "is_outdoor": False, "priority_score": 8.0, "food_nearby": "Panaji Market Eateries"},
        {"id": "goa-6", "name": "Dona Paula Viewpoint", "category": "nature", "description": "Scenic bay cliffside viewpoint.", "duration_hours": 1.5, "estimated_cost_inr": 50.0, "lat": 15.4529, "lng": 73.8012, "is_outdoor": True, "priority_score": 8.4, "food_nearby": "Miramar Coastal Cafes"},
    ],
}


async def search_attractions(destination: str, preferences: List[str] | None = None) -> List[Dict]:
    s = get_settings()
    dest_l = destination.lower().strip()

    # Try OpenTripMap if API key is configured
    if s.opentripmap_api_key.strip():
        try:
            async with httpx.AsyncClient(timeout=6.0) as client:
                geo = await client.get(
                    "https://api.opentripmap.com/0.1/en/places/geoname",
                    params={"name": destination, "apikey": s.opentripmap_api_key.strip()},
                )
                if geo.status_code == 200 and geo.json().get("lat"):
                    lat, lon = geo.json()["lat"], geo.json()["lon"]
                    rad = await client.get(
                        "https://api.opentripmap.com/0.1/en/places/radius",
                        params={"radius": 10000, "lon": lon, "lat": lat, "limit": 8, "format": "json", "apikey": s.opentripmap_api_key.strip()},
                    )
                    if rad.status_code == 200:
                        items = []
                        for i, p in enumerate(rad.json()):
                            if not p.get("name"):
                                continue
                            items.append({
                                "id": f"otm-{i+1}",
                                "name": p["name"],
                                "category": "nature" if "natural" in p.get("kinds", "") else "historical",
                                "description": f"Live OpenTripMap point of interest ({p.get('kinds', '').split(',')[0]}).",
                                "duration_hours": 2.0,
                                "estimated_cost_inr": 150.0,
                                "lat": p["point"]["lat"],
                                "lng": p["point"]["lon"],
                                "is_outdoor": True,
                                "priority_score": 8.5,
                                "food_nearby": f"Local {destination} Cafe",
                                "available": True,
                                "data_source": "LIVE DATA",
                            })
                        if items:
                            return items
        except Exception:
            pass

    for key, places in ATTRACTION_DB.items():
        if key in dest_l:
            result = [{**p, "available": True, "data_source": "DEMO DATA"} for p in places]
            if preferences:
                pref_set = {x.lower() for x in preferences}
                result.sort(key=lambda x: (1 if x["category"].lower() in pref_set else 0, x["priority_score"]), reverse=True)
            return result

    # Generic fallback for any city
    base_lat, base_lng = 12.9716, 77.5946
    d_title = destination.strip().title()
    return [
        {"id": "gen-1", "name": f"{d_title} Heritage Fort & Old Quarter", "category": "historical", "description": f"Explore iconic landmarks in {d_title}.", "duration_hours": 2.5, "estimated_cost_inr": 150.0, "lat": base_lat, "lng": base_lng, "is_outdoor": True, "priority_score": 9.0, "food_nearby": "Old Town Spice Kitchen", "available": True, "data_source": "DEMO DATA"},
        {"id": "gen-2", "name": f"{d_title} Botanical Park", "category": "nature", "description": "Lush green park and walking trails.", "duration_hours": 2.0, "estimated_cost_inr": 100.0, "lat": base_lat + 0.015, "lng": base_lng + 0.012, "is_outdoor": True, "priority_score": 8.8, "food_nearby": "Garden Tea House", "available": True, "data_source": "DEMO DATA"},
        {"id": "gen-3", "name": f"{d_title} Central Museum", "category": "historical", "description": "Indoor museum showcasing regional culture.", "duration_hours": 1.5, "estimated_cost_inr": 120.0, "lat": base_lat - 0.01, "lng": base_lng + 0.014, "is_outdoor": False, "priority_score": 8.5, "food_nearby": "Museum Bistro", "available": True, "data_source": "DEMO DATA"},
        {"id": "gen-4", "name": f"{d_title} Local Food Street", "category": "food", "description": "Evening culinary walk and regional snacks.", "duration_hours": 2.0, "estimated_cost_inr": 350.0, "lat": base_lat + 0.008, "lng": base_lng - 0.01, "is_outdoor": False, "priority_score": 9.1, "food_nearby": "Street Food Market", "available": True, "data_source": "DEMO DATA"},
        {"id": "gen-5", "name": f"{d_title} Scenic Lake / Viewpoint", "category": "relaxation", "description": "Peaceful sunset viewpoint.", "duration_hours": 2.0, "estimated_cost_inr": 80.0, "lat": base_lat - 0.014, "lng": base_lng - 0.008, "is_outdoor": True, "priority_score": 8.7, "food_nearby": "Lakeside Cafe", "available": True, "data_source": "DEMO DATA"},
        {"id": "gen-6", "name": f"{d_title} Artisan Craft Bazaar", "category": "shopping", "description": "Handicrafts, souvenirs, and local produce.", "duration_hours": 1.5, "estimated_cost_inr": 250.0, "lat": base_lat + 0.019, "lng": base_lng + 0.002, "is_outdoor": False, "priority_score": 8.3, "food_nearby": "Bazaar Chai Corner", "available": True, "data_source": "DEMO DATA"},
    ]

