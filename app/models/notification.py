from datetime import datetime
from typing import Optional
from enum import Enum
from pydantic import BaseModel, Field


class NotificationType(str, Enum):
    APPROVAL_REQUIRED = "approval_required"
    APPROVAL_DECISION = "approval_decision"
    CONTRACT_EXPIRING = "contract_expiring"
    OBLIGATION_DUE = "obligation_due"
    WORKFLOW_UPDATE = "workflow_update"
    STATUS_CHANGE = "status_change"
    ESCALATION = "escalation"
    SYSTEM = "system"


class NotificationChannel(str, Enum):
    IN_APP = "in_app"
    EMAIL = "email"
    BOTH = "both"


class Notification(BaseModel):
    id: Optional[str] = Field(default=None, alias="_id")

    # ── Target ──
    user_id: str
    notification_type: NotificationType
    channel: NotificationChannel = NotificationChannel.IN_APP

    # ── Content ──
    title: str
    message: str
    link: Optional[str] = None              # deep link to relevant page

    # ── Reference ──
    contract_id: Optional[str] = None
    workflow_id: Optional[str] = None

    # ── State ──
    is_read: bool = False
    read_at: Optional[datetime] = None
    is_sent: bool = False
    sent_at: Optional[datetime] = None

    # ── Timestamp ──
    created_at: datetime = Field(default_factory=datetime.utcnow)

    model_config = {"populate_by_name": True}


COLLECTION = "notifications"
