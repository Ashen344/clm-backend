from datetime import datetime
from typing import Optional
from pydantic import BaseModel, Field
from app.models.approval import ApprovalType, ApprovalDecision


class ApprovalCreate(BaseModel):
    contract_id: str
    workflow_id: str
    workflow_step_number: int
    approval_type: ApprovalType = ApprovalType.ALL
    required_approvers: list[str] = Field(..., min_length=1)


class VoteCreate(BaseModel):
    decision: ApprovalDecision
    comments: Optional[str] = Field(None, max_length=1000)


# ── Responses ──

class ApproverVoteResponse(BaseModel):
    user_id: str
    user_name: Optional[str] = None
    decision: ApprovalDecision
    comments: Optional[str] = None
    decided_at: Optional[datetime] = None


class ApprovalResponse(BaseModel):
    id: str
    contract_id: str
    workflow_id: str
    workflow_step_number: int
    approval_type: ApprovalType
    required_approvers: list[str]
    votes: list[ApproverVoteResponse] = []
    overall_decision: ApprovalDecision
    is_escalated: bool
    created_at: datetime
    updated_at: datetime
