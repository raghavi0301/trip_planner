"""User Profile & Preferences routes."""

import json
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from ..auth.routes import serialize_user
from ..auth.schemas import PreferencesUpdateRequest, ProfileUpdateRequest
from ..auth.service import get_current_user
from ..database import ExpenseDB, TripDB, UserDB, get_db

router = APIRouter(prefix="/api/users", tags=["Users"])


@router.get("/profile")
async def get_profile(current_user: UserDB = Depends(get_current_user), db: Session = Depends(get_db)):
    trips = db.query(TripDB).filter(TripDB.user_id == current_user.id).all()
    expenses = db.query(ExpenseDB).filter(ExpenseDB.user_id == current_user.id).all()
    total_exp = round(sum(e.inr_amount for e in expenses), 2)
    return {
        "user": serialize_user(current_user),
        "stats": {
            "total_trips": len(trips),
            "upcoming_trips": sum(1 for t in trips if t.status == "upcoming"),
            "ongoing_trips": sum(1 for t in trips if t.status == "ongoing"),
            "completed_trips": sum(1 for t in trips if t.status == "completed"),
            "cancelled_trips": sum(1 for t in trips if t.status == "cancelled"),
            "total_expenditure_inr": total_exp,
        },
    }


@router.put("/profile")
async def update_profile(
    req: ProfileUpdateRequest,
    current_user: UserDB = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if req.name is not None:
        current_user.name = req.name.strip()
    if req.phone is not None:
        current_user.phone = req.phone.strip()
    if req.dob is not None:
        current_user.dob = req.dob
    if req.gender is not None:
        current_user.gender = req.gender
    if req.nationality is not None:
        current_user.nationality = req.nationality
    if req.profile_image is not None:
        current_user.profile_image = req.profile_image
    if req.preferred_language is not None:
        current_user.preferred_language = req.preferred_language
    if req.theme in ("light", "dark"):
        current_user.theme = req.theme
    if req.notification_prefs is not None:
        current_user.notification_prefs_json = json.dumps(req.notification_prefs)
    if req.privacy_prefs is not None:
        current_user.privacy_prefs_json = json.dumps(req.privacy_prefs)

    db.commit()
    db.refresh(current_user)
    return serialize_user(current_user)


@router.put("/preferences")
async def update_preferences(
    req: PreferencesUpdateRequest,
    current_user: UserDB = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    current_user.preferences_json = json.dumps(req.model_dump())
    db.commit()
    db.refresh(current_user)
    return serialize_user(current_user)

