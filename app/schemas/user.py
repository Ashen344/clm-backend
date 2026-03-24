from datetime import datetime
from typing import Optional
from pydantic import BaseModel, Field
from app.models.user import UserRole


class UserCreate(BaseModel):
    email: str = Field(..., max_length=100)
    display_name: str = Field(..., min_length=1, max_length=100)
    role: UserRole = UserRole.VIEWER
    department: Optional[str] = Field(None, max_length=100)


class UserUpdate(BaseModel):
    display_name: Optional[str] = Field(None, min_length=1, max_length=100)
    role: Optional[UserRole] = None
    department: Optional[str] = Field(None, max_length=100)


class UserResponse(BaseModel):
    id: str
    email: str
    display_name: str
    role: UserRole
    department: Optional[str] = None
    is_active: bool
    last_login: Optional[datetime] = None
    created_at: datetime


class ErrorResponse(BaseModel):
    """Mirrors SkillMentor's ErrorResponse DTO"""
    message: str
    error_code: str
    timestamp: str
    validation_errors: dict[str, str] = {}
