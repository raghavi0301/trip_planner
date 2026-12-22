"""AI Agent execution status endpoint."""

import json
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from database.database import get_db
from database.models import AgentLog, Trip

router = APIRouter(prefix="/api/agents", tags=["AI Agents"])


@router.get("/status/{trip_id}")
async def get_agent_status(trip_id: str, db: Session = Depends(get_db)):
    trip = (
        db.query(Trip).order_by(Trip.created_at.desc()).first()
        if trip_id == "latest"
        else db.query(Trip).filter(Trip.id == trip_id).first()
    )
    if not trip:
        raise HTTPException(status_code=404, detail="Trip not found")

    logs = (
        db.query(AgentLog)
        .filter(AgentLog.trip_id == trip.id)
        .order_by(AgentLog.step_order)
        .all()
    )
    return {
        "trip_id": trip.id,
        "destination": trip.destination,
        "agents": [
            {
                "id": l.id,
                "agent_name": l.agent_name,
                "step_order": l.step_order,
                "status": l.status,
                "current_task": l.current_task,
                "api_calls": json.loads(l.api_calls_json or "[]"),
                "results_count": l.results_count,
                "decision_summary": l.decision_summary,
                "duration_ms": l.duration_ms,
            }
            for l in logs
        ],
    }

