from datetime import datetime
from typing import Optional, Any
from enum import Enum
from pydantic import BaseModel, Field


class AuditAction(str, Enum):
    CREATE = "create"
    UPDATE = "update"
    DELETE = "delete"
    STATUS_CHANGE = "status_change"
    APPROVAL_VOTE = "approval_vote"
    WORKFLOW_START = "workflow_start"
    WORKFLOW_COMPLETE = "workflow_complete"
    FILE_UPLOAD = "file_upload"
    FILE_DOWNLOAD = "file_download"
    AI_ANALYSIS = "ai_analysis"
    LOGIN = "login"
    EXPORT = "export"


class AuditLog(BaseModel):
    id: Optional[str] = Field(default=None, alias="_id")

    # ── What happened ──
    action: AuditAction
    resource_type: str                      # "contract", "workflow", "approval", etc.
    resource_id: str                        # ID of the affected resource

    # ── Who did it ──
    user_id: str
    user_email: Optional[str] = None
    ip_address: Optional[str] = None

    # ── Details ──
    description: Optional[str] = None
    changes: Optional[dict[str, Any]] = None  # {"field": {"old": x, "new": y}}
    metadata: dict = {}

    # ── Timestamp ──
    created_at: datetime = Field(default_factory=datetime.utcnow)

    model_config = {"populate_by_name": True}


COLLECTION = "audit_logs"
