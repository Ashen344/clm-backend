from datetime import datetime
from typing import Optional
from enum import Enum
from pydantic import BaseModel, Field


# ═══════════════════════════════════════════
#  Enums — from workflow document
# ═══════════════════════════════════════════

class WorkflowTrigger(str, Enum):
    """The 3 workflow triggers from the workflow document"""
    CREATION = "creation"
    MODIFICATION = "modification"
    RENEWAL = "renewal"


class WorkflowStatus(str, Enum):
    ACTIVE = "active"
    COMPLETED = "completed"
    CANCELLED = "cancelled"
    PAUSED = "paused"


class StepType(str, Enum):
    REVIEW = "review"
    APPROVAL = "approval"
    SIGNING = "signing"
    NOTIFICATION = "notification"
    AI_ANALYSIS = "ai_analysis"


class StepStatus(str, Enum):
    PENDING = "pending"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    REJECTED = "rejected"
    SKIPPED = "skipped"


# ═══════════════════════════════════════════
#  Embedded sub-documents
# ═══════════════════════════════════════════

class WorkflowStep(BaseModel):
    """A single step in the workflow pipeline"""
    step_number: int
    name: str
    step_type: StepType
    status: StepStatus = StepStatus.PENDING

    # Who is responsible for this step
    assigned_to: list[str] = []             # list of user IDs
    completed_by: Optional[str] = None

    # Timing
    due_date: Optional[datetime] = None
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None

    # Outcome
    comments: Optional[str] = None
    decision: Optional[str] = None          # approve / reject / request_changes


class EscalationRule(BaseModel):
    """Escalation when a step is overdue"""
    trigger_after_hours: int = 24
    escalate_to: str                        # user ID to escalate to
    notify_via: str = "email"               # email, in_app, both
    is_triggered: bool = False


# ═══════════════════════════════════════════
#  Main Workflow Document
# ═══════════════════════════════════════════

class Workflow(BaseModel):
    id: Optional[str] = Field(default=None, alias="_id")

    # ── Link to contract ──
    contract_id: str
    trigger: WorkflowTrigger                # what started this workflow
    status: WorkflowStatus = WorkflowStatus.ACTIVE

    # ── Steps pipeline ──
    steps: list[WorkflowStep] = []
    current_step: int = 0                   # index of active step

    # ── Escalation ──
    escalation_rules: list[EscalationRule] = []

    # ── Metadata ──
    initiated_by: str                       # user ID who triggered
    completed_at: Optional[datetime] = None
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)

    model_config = {"populate_by_name": True}


# ── MongoDB collection name ──
COLLECTION = "workflows"
