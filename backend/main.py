"""FastAPI application entrypoint for TripPilot AI."""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from api import agents, attractions, bookings, hotels, itinerary, transport, trips
from config import get_settings
from database.database import Base, engine

# Create SQLite tables on startup
Base.metadata.create_all(bind=engine)

settings = get_settings()

app = FastAPI(
    title="TripPilot AI API",
    description="Autonomous, budget-aware multi-agent travel planning & booking platform",
    version="2.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/api/health")
async def health():
    return {
        "status": "ok",
        "service": "TripPilot AI",
        "gemini_configured": bool(settings.gemini_api_key.strip()),
        "amadeus_configured": bool(settings.amadeus_client_id.strip() and settings.amadeus_client_secret.strip()),
        "opentripmap_configured": bool(settings.opentripmap_api_key.strip()),
        "openweather_configured": bool(settings.openweather_api_key.strip()),
    }


app.include_router(trips.router)
app.include_router(transport.router)
app.include_router(hotels.router)
app.include_router(attractions.router)
app.include_router(itinerary.router)
app.include_router(bookings.router)
app.include_router(agents.router)

