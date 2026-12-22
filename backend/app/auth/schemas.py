"""Authentication & User Profile Pydantic schemas."""

from typing import Any, Dict, List, Optional
from pydantic import BaseModel, EmailStr, Field


class RegisterRequest(BaseModel):
    name: str = Field(..., min_length=2, max_length=100)
    email: EmailStr
    phone: str = Field(..., min_length=6, max_length=20)
    password: str = Field(..., min_length=6, max_length=100)
    confirm_password: str = Field(..., min_length=6, max_length=100)
    accepted_terms: bool = True


class LoginRequest(BaseModel):
    email: EmailStr
    password: str = Field(..., min_length=1)
    remember_me: bool = False


class ForgotPasswordRequest(BaseModel):
    email: EmailStr


class ResetPasswordRequest(BaseModel):
    email: EmailStr
    reset_token: str
    new_password: str = Field(..., min_length=6)


class ChangePasswordRequest(BaseModel):
    current_password: str
    new_password: str = Field(..., min_length=6)


class ProfileUpdateRequest(BaseModel):
    name: Optional[str] = None
    phone: Optional[str] = None
    dob: Optional[str] = None
    gender: Optional[str] = None
    nationality: Optional[str] = None
    profile_image: Optional[str] = None
    preferred_language: Optional[str] = None
    theme: Optional[str] = None
    notification_prefs: Optional[Dict[str, Any]] = None
    privacy_prefs: Optional[Dict[str, Any]] = None


class PreferencesUpdateRequest(BaseModel):
    preferred_destinations: List[str] = Field(default_factory=list)
    budget_category: str = "Budget-Smart"
    preferred_transportation: str = "flight"
    accommodation_preferences: str = "budget hotel"
    food_preferences: str = "local"
    travel_interests: List[str] = Field(default_factory=list)
    travel_companions: str = "Solo"
    accessibility_requirements: str = "None"

