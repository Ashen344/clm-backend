from datetime import datetime
from typing import Optional
from enum import Enum
from pydantic import BaseModel, Field


# ═══════════════════════════════════════════
#  Enums — from workflow document
# ═══════════════════════════════════════════

class ApprovalType(str, Enum):
    """The 3 approval conditions from the workflow document"""
    MAJORITY = "majority"           # >50% of approvers must approve
    FIRST_PERSON = "first_person"   # first approver's decision is final
    ALL = "all"                     # every approver must approve (unanimous)


class ApprovalDecision(str, Enum):
    PENDING = "pending"
    APPROVED = "approved"
    REJECTED = "rejected"
    REQUEST_CHANGES = "request_changes"


# ═══════════════════════════════════════════
#  Embedded sub-documents
# ═══════════════════════════════════════════

class ApproverVote(BaseModel):
    """Individual approver's decision"""
    user_id: str
    user_name: Optional[str] = None
    decision: ApprovalDecision = ApprovalDecision.PENDING
    comments: Optional[str] = None
    decided_at: Optional[datetime] = None


# ═══════════════════════════════════════════
#  Main Approval Document
# ═══════════════════════════════════════════

class Approval(BaseModel):
    id: Optional[str] = Field(default=None, alias="_id")

    # ── Links ──
    contract_id: str
    workflow_id: str
    workflow_step_number: int               # which step in the workflow

    # ── Approval config ──
    approval_type: ApprovalType = ApprovalType.ALL
    required_approvers: list[str] = []      # user IDs who need to vote
    votes: list[ApproverVote] = []

    # ── Outcome ──
    overall_decision: ApprovalDecision = ApprovalDecision.PENDING
    decided_at: Optional[datetime] = None

    # ── Escalation ──
    escalation_deadline: Optional[datetime] = None
    is_escalated: bool = False
    escalated_to: Optional[str] = None

    # ── Timestamps ──
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)

    model_config = {"populate_by_name": True}

    def evaluate_decision(self) -> ApprovalDecision:
        """
        Evaluate the overall decision based on the approval type.
        This is the core approval logic from the workflow document.
        """
        votes_cast = [v for v in self.votes if v.decision != ApprovalDecision.PENDING]

        if not votes_cast:
            return ApprovalDecision.PENDING

        # ── First Person: first vote decides ──
        if self.approval_type == ApprovalType.FIRST_PERSON:
            return votes_cast[0].decision

        # ── Check for any rejection requesting changes ──
        has_rejection = any(v.decision == ApprovalDecision.REJECTED for v in votes_cast)
        has_change_request = any(v.decision == ApprovalDecision.REQUEST_CHANGES for v in votes_cast)
        approved_count = sum(1 for v in votes_cast if v.decision == ApprovalDecision.APPROVED)
        total_required = len(self.required_approvers)

        # ── All: everyone must approve ──
        if self.approval_type == ApprovalType.ALL:
            if has_rejection:
                return ApprovalDecision.REJECTED
            if has_change_request:
                return ApprovalDecision.REQUEST_CHANGES
            if approved_count == total_required:
                return ApprovalDecision.APPROVED
            return ApprovalDecision.PENDING

        # ── Majority: >50% must approve ──
        if self.approval_type == ApprovalType.MAJORITY:
            majority_threshold = total_required / 2
            rejected_count = sum(1 for v in votes_cast if v.decision == ApprovalDecision.REJECTED)

            if approved_count > majority_threshold:
                return ApprovalDecision.APPROVED
            if rejected_count > majority_threshold:
                return ApprovalDecision.REJECTED
            # Not enough votes yet
            if len(votes_cast) < total_required:
                return ApprovalDecision.PENDING
            # All voted but no majority — treat as rejected
            return ApprovalDecision.REJECTED

        return ApprovalDecision.PENDING


# ── MongoDB collection name ──
COLLECTION = "approvals"
