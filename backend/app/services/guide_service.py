"""AI Travel Guide & Places service (curated RAG-lite KB + Google Places API New)."""

from __future__ import annotations

from typing import Any, Dict, List, Optional
import httpx

from ..config import get_settings
from ..models.schemas import PlaceItem, TravelGuideResponse


DESTINATION_KB: Dict[str, Dict[str, Any]] = {
    "singapore": {
        "center": (1.2897, 103.8501),
        "overview": "Singapore is a compact, ultra-clean island city-state blending futuristic architecture, lush gardens, and vibrant multicultural heritage across Chinatown, Little India, and Kampong Glam.",
        "history_and_culture": "Founded as a British trading post in 1819 by Sir Stamford Raffles and independent since 1965, Singapore weaves Malay, Chinese, Indian, and Peranakan traditions into its neighbourhoods and hawker culture.",
        "best_time_to_visit": "February to April offers slightly drier weather, though Singapore is a year-round tropical destination with brief afternoon showers.",
        "local_food": [
            "Hainanese Chicken Rice (Maxwell Food Centre)",
            "Laksa & Chilli Crab",
            "Kaya Toast & Kopi",
            "Roti Prata & Teh Tarik in Little India",
        ],
        "tips_and_customs": [
            "Get an EZ-Link or SimplyGo contactless card for cheap MRT & bus rides.",
            "Tap water is safe to drink; carry a reusable bottle to save money.",
            "No eating or drinking on MRT trains; hefty fines apply for littering.",
            "Hawker centres offer Michelin-recognized meals for ₹300-₹600.",
        ],
        "attractions": [
            {
                "id": "sg-1",
                "name": "Merlion Park & Marina Bay Waterfront",
                "category": "sightseeing",
                "description": "Iconic waterfront promenade with views of Marina Bay Sands and the Merlion statue.",
                "lat": 1.2868,
                "lng": 103.8545,
                "rating": 4.7,
                "opening_hours": "Open 24 hours",
                "is_outdoor": True,
                "estimated_cost_inr": 0,
                "indoor_alternative": "ArtScience Museum at Marina Bay",
            },
            {
                "id": "sg-2",
                "name": "Gardens by the Bay (Supertree Grove)",
                "category": "nature",
                "description": "Futuristic vertical gardens with evening light show; Flower Dome & Cloud Forest are indoor.",
                "lat": 1.2816,
                "lng": 103.8636,
                "rating": 4.8,
                "opening_hours": "05:00 - 02:00",
                "is_outdoor": True,
                "estimated_cost_inr": 1800,
                "indoor_alternative": "Cloud Forest & Flower Dome Conservatories",
            },
            {
                "id": "sg-3",
                "name": "Chinatown Heritage & Buddha Tooth Relic Temple",
                "category": "culture",
                "description": "Historic shophouses, vibrant temple architecture, and Maxwell Food Centre nearby.",
                "lat": 1.2815,
                "lng": 103.8443,
                "rating": 4.7,
                "opening_hours": "07:00 - 19:00",
                "is_outdoor": False,
                "estimated_cost_inr": 500,
                "indoor_alternative": "Chinatown Heritage Centre",
            },
            {
                "id": "sg-4",
                "name": "Little India & Tekka Centre",
                "category": "culture",
                "description": "Colourful streets, Sri Veeramakaliamman Temple, and budget-friendly Indian & Malay food.",
                "lat": 1.3066,
                "lng": 103.8518,
                "rating": 4.6,
                "opening_hours": "08:00 - 21:00",
                "is_outdoor": True,
                "estimated_cost_inr": 600,
                "indoor_alternative": "Indian Heritage Centre",
            },
            {
                "id": "sg-5",
                "name": "ArtScience Museum",
                "category": "museum",
                "description": "Lotus-shaped interactive museum blending art, science, and digital installations.",
                "lat": 1.2863,
                "lng": 103.8593,
                "rating": 4.7,
                "opening_hours": "10:00 - 19:00",
                "is_outdoor": False,
                "estimated_cost_inr": 1600,
                "indoor_alternative": "National Gallery Singapore",
            },
            {
                "id": "sg-6",
                "name": "Sentosa Island & Palawan Beach",
                "category": "adventure",
                "description": "Island resort with beaches, boardwalks, and cable car views.",
                "lat": 1.2494,
                "lng": 103.8303,
                "rating": 4.6,
                "opening_hours": "09:00 - 22:00",
                "is_outdoor": True,
                "estimated_cost_inr": 1200,
                "indoor_alternative": "S.E.A. Aquarium Sentosa",
            },
            {
                "id": "sg-7",
                "name": "National Museum of Singapore",
                "category": "museum",
                "description": "Singapore's oldest museum with immersive galleries on island history.",
                "lat": 1.2966,
                "lng": 103.8485,
                "rating": 4.6,
                "opening_hours": "10:00 - 19:00",
                "is_outdoor": False,
                "estimated_cost_inr": 950,
                "indoor_alternative": "National Museum of Singapore",
            },
            {
                "id": "sg-8",
                "name": "Jewel Changi Rain Vortex",
                "category": "sightseeing",
                "description": "World's tallest indoor waterfall surrounded by a lush indoor forest.",
                "lat": 1.3602,
                "lng": 103.9898,
                "rating": 4.8,
                "opening_hours": "Open 24 hours",
                "is_outdoor": False,
                "estimated_cost_inr": 0,
                "indoor_alternative": "Jewel Changi Canopy Park",
            },
        ],
    },
    "goa": {
        "center": (15.4909, 73.8278),
        "overview": "Goa pairs sun-drenched Arabian Sea beaches with Portuguese-era churches, spice plantations, and laid-back Konkani cuisine.",
        "history_and_culture": "Ruled by the Portuguese for over 450 years until 1961, Goa features baroque cathedrals in Old Goa alongside vibrant Hindu temples and coastal fishing villages.",
        "best_time_to_visit": "November to February for cool, dry beach weather; June to September for lush monsoon waterfalls.",
        "local_food": ["Goan Fish Curry & Rice", "Bebinca", "Prawn Balchão", "Poi Bread & Ros Omelette"],
        "tips_and_customs": [
            "Renting a scooter is economical (~₹400/day); always carry a helmet and license.",
            "Dress modestly when visiting Old Goa churches and temples.",
            "South Goa beaches are quieter; North Goa has livelier markets and nightlife.",
        ],
        "attractions": [
            {"id": "goa-1", "name": "Fort Aguada & Sinquerim Beach", "category": "sightseeing", "description": "17th-century Portuguese fort overlooking the Arabian Sea.", "lat": 15.4922, "lng": 73.7737, "rating": 4.5, "opening_hours": "09:30 - 18:00", "is_outdoor": True, "estimated_cost_inr": 100, "indoor_alternative": "Museum of Christian Art"},
            {"id": "goa-2", "name": "Basilica of Bom Jesus (Old Goa)", "category": "culture", "description": "UNESCO World Heritage baroque church with historic architecture.", "lat": 15.5009, "lng": 73.9116, "rating": 4.7, "opening_hours": "09:00 - 18:30", "is_outdoor": False, "estimated_cost_inr": 0, "indoor_alternative": "Archaeological Museum of Goa"},
            {"id": "goa-3", "name": "Fontainhas Latin Quarter", "category": "culture", "description": "Pastel-coloured heritage lanes, art galleries, and bakeries in Panaji.", "lat": 15.4968, "lng": 73.8305, "rating": 4.6, "opening_hours": "08:00 - 20:00", "is_outdoor": True, "estimated_cost_inr": 300, "indoor_alternative": "Goa State Museum"},
            {"id": "goa-4", "name": "Baga & Anjuna Flea Market", "category": "shopping", "description": "Coastal market for handicrafts, apparel, and sunset cafes.", "lat": 15.5736, "lng": 73.7407, "rating": 4.4, "opening_hours": "09:00 - 22:00", "is_outdoor": True, "estimated_cost_inr": 500, "indoor_alternative": "Houses of Goa Museum"},
            {"id": "goa-5", "name": "Goa State Museum", "category": "museum", "description": "Indoor museum showcasing Goan sculptures, coins, and cultural history.", "lat": 15.4929, "lng": 73.8364, "rating": 4.3, "opening_hours": "09:30 - 17:30", "is_outdoor": False, "estimated_cost_inr": 50, "indoor_alternative": "Goa State Museum"},
            {"id": "goa-6", "name": "Dona Paula Viewpoint", "category": "nature", "description": "Scenic bay viewpoint near Panaji.", "lat": 15.4529, "lng": 73.8012, "rating": 4.4, "opening_hours": "06:00 - 21:00", "is_outdoor": True, "estimated_cost_inr": 50, "indoor_alternative": "Goa Science Centre"},
        ],
    },
    "jaipur": {
        "center": (26.9124, 75.7873),
        "overview": "Jaipur, the Pink City of Rajasthan, dazzles with hilltop forts, royal palaces, astronomical observatories, and bustling bazaars.",
        "history_and_culture": "Founded in 1727 by Maharaja Sawai Jai Singh II, Jaipur is renowned for Rajput architecture, block-printed textiles, and traditional Rajasthani hospitality.",
        "best_time_to_visit": "October to March when daytime temperatures are pleasant for fort walks.",
        "local_food": ["Dal Baati Churma", "Pyaaz Kachori", "Ghewar", "Lassi at MI Road"],
        "tips_and_customs": [
            "Buy the composite ticket to save on Amber Fort, Jantar Mantar, and Nahargarh.",
            "Bargain politely in Johari and Bapu Bazaars.",
            "Start Amber Fort visits early at 8:00 AM to beat midday heat.",
        ],
        "attractions": [
            {"id": "jai-1", "name": "Amber Fort", "category": "culture", "description": "Majestic hilltop sandstone & marble fortress overlooking Maota Lake.", "lat": 26.9855, "lng": 75.8513, "rating": 4.8, "opening_hours": "08:00 - 17:30", "is_outdoor": True, "estimated_cost_inr": 200, "indoor_alternative": "City Palace Museum"},
            {"id": "jai-2", "name": "Hawa Mahal", "category": "sightseeing", "description": "Iconic five-storey pink honeycomb facade in the heart of the old city.", "lat": 26.9239, "lng": 75.8267, "rating": 4.6, "opening_hours": "09:00 - 17:00", "is_outdoor": True, "estimated_cost_inr": 100, "indoor_alternative": "Albert Hall Museum"},
            {"id": "jai-3", "name": "City Palace & Museum", "category": "museum", "description": "Royal courtyard complex with textile, armoury, and art galleries.", "lat": 26.9258, "lng": 75.8237, "rating": 4.7, "opening_hours": "09:30 - 17:00", "is_outdoor": False, "estimated_cost_inr": 300, "indoor_alternative": "City Palace Museum"},
            {"id": "jai-4", "name": "Jantar Mantar", "category": "culture", "description": "UNESCO-listed 18th-century astronomical observatory.", "lat": 26.9248, "lng": 75.8246, "rating": 4.6, "opening_hours": "09:00 - 16:30", "is_outdoor": True, "estimated_cost_inr": 100, "indoor_alternative": "Anokhi Museum of Hand Printing"},
            {"id": "jai-5", "name": "Albert Hall Museum", "category": "museum", "description": "Indo-Saracenic indoor museum with rich Rajasthani artifacts.", "lat": 26.9116, "lng": 75.8194, "rating": 4.6, "opening_hours": "09:00 - 17:00", "is_outdoor": False, "estimated_cost_inr": 100, "indoor_alternative": "Albert Hall Museum"},
            {"id": "jai-6", "name": "Johari & Bapu Bazaar", "category": "shopping", "description": "Traditional markets for mojris, block-print fabrics, and street snacks.", "lat": 26.9196, "lng": 75.8252, "rating": 4.5, "opening_hours": "10:30 - 21:30", "is_outdoor": True, "estimated_cost_inr": 500, "indoor_alternative": "Jawahar Kala Kendra"},
        ],
    },
}


def _match_kb(destination: str) -> Optional[Dict[str, Any]]:
    d = destination.lower()
    for key, data in DESTINATION_KB.items():
        if key in d:
            return data
    return None


def _generic_destination_places(destination: str) -> List[PlaceItem]:
    base_lat, base_lng = 13.0827, 80.2707
    return [
        PlaceItem(id="gen-1", name=f"{destination} Old Town & Heritage Walk", category="culture", description=f"Explore the historic heart and local architecture of {destination}.", lat=base_lat, lng=base_lng, rating=4.6, opening_hours="08:00 - 20:00", is_outdoor=True, estimated_cost_inr=200, data_label="Demo"),
        PlaceItem(id="gen-2", name=f"{destination} Central Museum & Gallery", category="museum", description=f"Indoor museum highlighting the history and art of {destination}.", lat=base_lat + 0.012, lng=base_lng + 0.01, rating=4.5, opening_hours="10:00 - 18:00", is_outdoor=False, estimated_cost_inr=400, data_label="Demo"),
        PlaceItem(id="gen-3", name=f"{destination} Botanical Garden & Park", category="nature", description="Lush green park ideal for morning walks and photography.", lat=base_lat - 0.01, lng=base_lng + 0.014, rating=4.5, opening_hours="06:00 - 19:00", is_outdoor=True, estimated_cost_inr=150, data_label="Demo"),
        PlaceItem(id="gen-4", name=f"{destination} Local Food Market", category="food", description="Covered market for authentic street food and regional dishes.", lat=base_lat + 0.008, lng=base_lng - 0.011, rating=4.7, opening_hours="09:00 - 22:00", is_outdoor=False, estimated_cost_inr=500, data_label="Demo"),
        PlaceItem(id="gen-5", name=f"{destination} Waterfront / Viewpoint", category="sightseeing", description="Popular scenic viewpoint for sunset.", lat=base_lat - 0.015, lng=base_lng - 0.008, rating=4.6, opening_hours="Open 24 hours", is_outdoor=True, estimated_cost_inr=0, data_label="Demo"),
        PlaceItem(id="gen-6", name=f"{destination} Cultural & Craft Centre", category="shopping", description="Indoor artisan centre with workshops and souvenirs.", lat=base_lat + 0.018, lng=base_lng + 0.003, rating=4.4, opening_hours="10:00 - 20:00", is_outdoor=False, estimated_cost_inr=300, data_label="Demo"),
    ]


async def search_places_live(query: str, lat: Optional[float] = None, lng: Optional[float] = None) -> List[PlaceItem]:
    """Use Google Places API (New) if GOOGLE_MAPS_API_KEY is configured."""
    settings = get_settings()
    if not settings.google_maps_api_key.strip():
        return []
    try:
        headers = {
            "X-Goog-Api-Key": settings.google_maps_api_key.strip(),
            "X-Goog-FieldMask": "places.id,places.displayName,places.formattedAddress,places.location,places.rating,places.types",
            "Content-Type": "application/json",
        }
        body: Dict[str, Any] = {"textQuery": query, "maxResultCount": 8}
        if lat is not None and lng is not None:
            body["locationBias"] = {"circle": {"center": {"latitude": lat, "longitude": lng}, "radius": 8000.0}}
        async with httpx.AsyncClient(timeout=8.0) as client:
            resp = await client.post("https://places.googleapis.com/v1/places:searchText", headers=headers, json=body)
        if resp.status_code != 200:
            return []
        places = []
        for p in resp.json().get("places", []):
            loc = p.get("location", {})
            types = p.get("types", [])
            is_indoor = any(t in types for t in ["museum", "shopping_mall", "restaurant", "cafe", "art_gallery", "aquarium"])
            places.append(
                PlaceItem(
                    id=p.get("id", "live-place"),
                    name=p.get("displayName", {}).get("text", "Place"),
                    category=types[0] if types else "attraction",
                    description=p.get("formattedAddress", "Live Google Places result"),
                    lat=float(loc.get("latitude", 0.0)),
                    lng=float(loc.get("longitude", 0.0)),
                    rating=p.get("rating"),
                    opening_hours="Check Google Maps",
                    is_outdoor=not is_indoor,
                    estimated_cost_inr=0.0,
                    address=p.get("formattedAddress"),
                    data_label="Live",
                )
            )
        return places
    except Exception:
        return []


async def get_travel_guide(destination: str, interest: Optional[str] = None) -> TravelGuideResponse:
    kb = _match_kb(destination)
    live_places = await search_places_live(f"top attractions in {destination}" if not interest else f"{interest} in {destination}")

    if kb:
        kb_places = [
            PlaceItem(
                id=a["id"],
                name=a["name"],
                category=a["category"],
                description=a["description"],
                lat=a["lat"],
                lng=a["lng"],
                rating=a.get("rating"),
                opening_hours=a.get("opening_hours"),
                is_outdoor=a.get("is_outdoor", True),
                estimated_cost_inr=a.get("estimated_cost_inr", 0),
                data_label="Demo",
            )
            for a in kb["attractions"]
        ]
        attractions = live_places if live_places else kb_places
        if interest:
            filtered = [p for p in attractions if interest.lower() in p.category.lower() or interest.lower() in p.description.lower()]
            if filtered:
                attractions = filtered
        c_lat, c_lng = kb["center"]
        nearby = [
            PlaceItem(id="fac-1", name=f"{destination} Transit Hub / Metro", category="transit", description="Main public transit hub", lat=c_lat + 0.004, lng=c_lng - 0.003, is_outdoor=False, data_label="Demo"),
            PlaceItem(id="fac-2", name=f"{destination} Central Clinic & Pharmacy", category="medical", description="24x7 pharmacy & clinic", lat=c_lat - 0.005, lng=c_lng + 0.004, is_outdoor=False, data_label="Demo"),
            PlaceItem(id="fac-3", name=f"{destination} Popular Local Eatery", category="restaurant", description="Budget-friendly local food spot", lat=c_lat + 0.002, lng=c_lng + 0.006, rating=4.5, is_outdoor=False, data_label="Demo"),
        ]
        return TravelGuideResponse(
            destination=destination.title(),
            overview=kb["overview"],
            history_and_culture=kb["history_and_culture"],
            best_time_to_visit=kb["best_time_to_visit"],
            local_food=kb["local_food"],
            tips_and_customs=kb["tips_and_customs"],
            attractions=attractions,
            nearby_facilities=nearby,
            data_label="Live" if live_places else "Demo",
        )

    places = live_places if live_places else _generic_destination_places(destination.title())
    return TravelGuideResponse(
        destination=destination.title(),
        overview=f"{destination.title()} offers a mix of cultural landmarks, local markets, green spaces, and regional cuisine suitable for budget and family travellers.",
        history_and_culture=f"Discover {destination.title()}'s heritage districts, museums, and local neighbourhoods.",
        best_time_to_visit="Check local seasonal weather before booking; shoulder months often offer better hotel rates.",
        local_food=[f"Traditional {destination.title()} street food", "Regional lunch thali / platter", "Local bakery & tea/coffee"],
        tips_and_customs=[
            "Use public transit or walking routes for clustered attractions.",
            "Keep digital and offline copies of bookings and emergency numbers.",
            "Carry local small-denomination currency for markets.",
        ],
        attractions=places,
        nearby_facilities=[],
        data_label="Live" if live_places else "Demo",
    )

