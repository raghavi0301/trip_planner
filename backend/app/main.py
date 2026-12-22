"""FastAPI application entrypoint for TravelMate AI."""

from pathlib import Path
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from .auth.routes import router as auth_router
from .config import get_settings
from .database import init_db_and_seed
from .routers.bookings_notifications import router as bookings_notifications_router
from .routers.expenses_services import router as expenses_services_router
from .routers.trips_itinerary import router as trips_itinerary_router
from .users.routes import router as users_router

init_db_and_seed()
settings = get_settings()

app = FastAPI(
    title="SoonaPaana AI API",
    description="Authenticated, budget-aware AI travel planning & assistance platform",
    version="3.0.0",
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
        "service": "SoonaPaana AI",
        "gemini_configured": bool(settings.gemini_api_key.strip()),
        "openweather_configured": bool(settings.openweather_api_key.strip()),
        "google_maps_configured": bool(settings.maps_server_key),
    }


app.include_router(auth_router)
app.include_router(users_router)
app.include_router(trips_itinerary_router)
app.include_router(bookings_notifications_router)
app.include_router(expenses_services_router)

# Serve built React frontend from the same origin so everything is accessible at one link
FRONTEND_DIST = Path(__file__).resolve().parent.parent.parent / "frontend" / "dist"
if FRONTEND_DIST.exists():
    assets_dir = FRONTEND_DIST / "assets"
    if assets_dir.exists():
        app.mount("/assets", StaticFiles(directory=str(assets_dir)), name="assets")

    @app.get("/{full_path:path}", include_in_schema=False)
    async def serve_spa(full_path: str):
        if full_path.startswith("api/"):
            raise HTTPException(status_code=404, detail="API route not found")
        target = FRONTEND_DIST / full_path
        if full_path and target.is_file():
            return FileResponse(str(target))
        return FileResponse(str(FRONTEND_DIST / "index.html"))
