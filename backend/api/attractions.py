"""Attractions search endpoint."""

from typing import Optional
from fastapi import APIRouter, Query
from services.tourism_service import search_attractions

router = APIRouter(prefix="/api/attractions", tags=["Attractions"])


@router.get("/search")
async def search_places(destination: str = Query("Ooty"), preferences: Optional[str] = None):
    pref_list = [p.strip() for p in preferences.split(",")] if preferences else None
    return await search_attractions(destination, pref_list)

