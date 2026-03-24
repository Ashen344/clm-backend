from datetime import datetime
from typing import Optional
from enum import Enum
from pydantic import BaseModel, Field
class UserRole(str, Enum):
    ADMIN = "admin"
    MANAGER = "manager"
    LEGAL = "legal"
    REVIEWER = "reviewer"
    VIEWER = "viewer"


class User(BaseModel):
    id: Optional[str] = Field(default=None, alias="_id")
    email: str
    display_name: str
    role: UserRole = UserRole.VIEWER
    department: Optional[str] = None

    # AD / LDAP integration
    ad_object_id: Optional[str] = None      # Azure AD object ID
    ldap_dn: Optional[str] = None           # LDAP distinguished name
    ad_groups: list[str] = []               # AD group memberships

    # Clerk integration
    clerk_user_id: Optional[str] = None

    is_active: bool = True
    last_login: Optional[datetime] = None
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)

    model_config = {"populate_by_name": True}


# ── MongoDB collection name ──
COLLECTION = "users"
