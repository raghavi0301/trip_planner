"""Authentication API routes."""

from __future__ import annotations

import json
import uuid
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from ..database import UserDB, get_db
from .schemas import (
    ChangePasswordRequest,
    ForgotPasswordRequest,
    LoginRequest,
    RegisterRequest,
    ResetPasswordRequest,
)
from .service import create_access_token, get_current_user, hash_password, verify_password

router = APIRouter(prefix="/api/auth", tags=["Authentication"])

# In-memory demo reset tokens (when email integration is unavailable)
_DEMO_RESET_TOKENS: dict[str, str] = {}


def serialize_user(u: UserDB) -> dict:
    return {
        "id": u.id,
        "name": u.name,
        "email": u.email,
        "phone": u.phone,
        "dob": u.dob,
        "gender": u.gender,
        "nationality": u.nationality,
        "profile_image": u.profile_image,
        "preferred_language": u.preferred_language,
        "membership_status": u.membership_status,
        "preferences": json.loads(u.preferences_json or "{}"),
        "notification_prefs": json.loads(u.notification_prefs_json or "{}"),
        "privacy_prefs": json.loads(u.privacy_prefs_json or "{}"),
        "theme": u.theme or "light",
        "created_at": u.created_at.isoformat() if u.created_at else "",
    }


@router.post("/register", status_code=status.HTTP_201_CREATED)
async def register(req: RegisterRequest, db: Session = Depends(get_db)):
    if req.password != req.confirm_password:
        raise HTTPException(status_code=400, detail="Passwords do not match")
    if not req.accepted_terms:
        raise HTTPException(status_code=400, detail="You must accept Terms & Conditions")

    existing = db.query(UserDB).filter(UserDB.email == req.email.lower()).first()
    if existing:
        raise HTTPException(status_code=409, detail="An account with this email already exists")

    user = UserDB(
        id=f"usr-{uuid.uuid4().hex[:8]}",
        name=req.name.strip(),
        email=req.email.lower().strip(),
        phone=req.phone.strip(),
        password_hash=hash_password(req.password),
        preferences_json=json.dumps({
            "preferred_destinations": [],
            "budget_category": "Budget-Smart",
            "preferred_transportation": "flight",
            "accommodation_preferences": "budget hotel",
            "food_preferences": "local",
            "travel_interests": ["culture", "food"],
            "travel_companions": "Solo",
            "accessibility_requirements": "None",
        }),
        notification_prefs_json=json.dumps({"weather": True, "budget": True, "bookings": True, "push_available": False}),
        privacy_prefs_json=json.dumps({"profile_visible": False, "share_analytics": True}),
        theme="light",
    )
    db.add(user)
    db.commit()
    db.refresh(user)

    token = create_access_token(user.id, user.email)
    return {"access_token": token, "token_type": "bearer", "user": serialize_user(user)}


@router.post("/login")
async def login(req: LoginRequest, db: Session = Depends(get_db)):
    user = db.query(UserDB).filter(UserDB.email == req.email.lower().strip()).first()
    if not user or not verify_password(req.password, user.password_hash):
        raise HTTPException(status_code=401, detail="Invalid email or password")

    token = create_access_token(user.id, user.email, remember_me=req.remember_me)
    return {"access_token": token, "token_type": "bearer", "user": serialize_user(user)}


@router.post("/logout")
async def logout():
    return {"status": "logged_out"}


@router.get("/me")
async def me(current_user: UserDB = Depends(get_current_user)):
    return serialize_user(current_user)


@router.post("/forgot-password")
async def forgot_password(req: ForgotPasswordRequest, db: Session = Depends(get_db)):
    user = db.query(UserDB).filter(UserDB.email == req.email.lower().strip()).first()
    if not user:
        raise HTTPException(status_code=404, detail="No account found for this email")
    token = f"DEMO-{uuid.uuid4().hex[:6].upper()}"
    _DEMO_RESET_TOKENS[user.email] = token
    return {
        "mode": "DEMO MODE (Email integration not configured)",
        "message": "Use the demo reset code below to set a new password.",
        "demo_reset_token": token,
    }


@router.post("/reset-password")
async def reset_password(req: ResetPasswordRequest, db: Session = Depends(get_db)):
    email = req.email.lower().strip()
    expected = _DEMO_RESET_TOKENS.get(email)
    if not expected or expected != req.reset_token.strip():
        raise HTTPException(status_code=400, detail="Invalid or expired reset code")
    user = db.query(UserDB).filter(UserDB.email == email).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    user.password_hash = hash_password(req.new_password)
    db.commit()
    _DEMO_RESET_TOKENS.pop(email, None)
    return {"status": "password_reset_success"}


@router.post("/change-password")
async def change_password(
    req: ChangePasswordRequest,
    current_user: UserDB = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if not verify_password(req.current_password, current_user.password_hash):
        raise HTTPException(status_code=400, detail="Current password is incorrect")
    current_user.password_hash = hash_password(req.new_password)
    db.commit()
    return {"status": "password_updated"}

