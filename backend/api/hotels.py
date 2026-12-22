"""Hotels search endpoint."""

from fastapi import APIRouter, Query
from services.amadeus_service import search_hotel_options

router = APIRouter(prefix="/api/hotels", tags=["Hotels"])


@router.get("/search")
async def search_hotels(
    destination: str = Query("Ooty"),
    nights: int = Query(2, ge=1, le=30),
    preference: str = Query("budget"),
):
    return await search_hotel_options(destination, nights, preference)

