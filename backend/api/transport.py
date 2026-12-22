"""Transport search endpoint."""

from fastapi import APIRouter, Query
from services.amadeus_service import search_transport_options

router = APIRouter(prefix="/api/transport", tags=["Transport"])


@router.get("/search")
async def search_transport(
    origin: str = Query("Chennai"),
    destination: str = Query("Ooty"),
    travellers: int = Query(2, ge=1, le=20),
    preference: str = Query("any"),
):
    return await search_transport_options(origin, destination, travellers, preference)

