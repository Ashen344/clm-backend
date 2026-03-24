from datetime import datetime
from typing import Optional
from pydantic import BaseModel, Field
from app.models.workflow import WorkflowTrigger, WorkflowStatus, StepType, StepStatus
from app.models.approval import ApprovalType


class WorkflowStepCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=200)
    step_type: StepType
    assigned_to: list[str] = []
    due_date: Optional[datetime] = None


class WorkflowCreate(BaseModel):
    contract_id: str
    trigger: WorkflowTrigger
    steps: list[WorkflowStepCreate] = []
    approval_type: ApprovalType = ApprovalType.ALL


class EscalationRuleCreate(BaseModel):
    trigger_after_hours: int = Field(24, ge=1)
    escalate_to: str
    notify_via: str = "email"


# ── Responses ──

class WorkflowStepResponse(BaseModel):
    step_number: int
    name: str
    step_type: StepType
    status: StepStatus
    assigned_to: list[str] = []
    completed_by: Optional[str] = None
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    comments: Optional[str] = None


class WorkflowResponse(BaseModel):
    id: str
    contract_id: str
    trigger: WorkflowTrigger
    status: WorkflowStatus
    steps: list[WorkflowStepResponse] = []
    current_step: int
    initiated_by: str
    completed_at: Optional[datetime] = None
    created_at: datetime
    updated_at: datetime


class WorkflowListResponse(BaseModel):
    items: list[WorkflowResponse]
    total: int
    page: int
    page_size: int
