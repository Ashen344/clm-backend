from datetime import datetime, date
from typing import Optional
from enum import Enum
from pydantic import BaseModel, Field


# ═══════════════════════════════════════════
#  Enums — derived from workflow document
# ═══════════════════════════════════════════

class ContractStatus(str, Enum):
    """Maps to the 9 workflow stages in the CLM"""
    DRAFT = "draft"                 # 1. Request / Initiation
    AUTHORING = "authoring"         # 2. Authoring / Drafting
    IN_REVIEW = "in_review"         # 3. Review & Negotiation
    PENDING_APPROVAL = "pending_approval"  # 4. Approval
    APPROVED = "approved"           # 4. Approval (completed)
    EXECUTING = "executing"         # 5. Execution (Signing)
    ACTIVE = "active"               # 6. Storage / Repository + 7. Monitoring
    RENEWED = "renewed"             # 8. Renewal / Amendment
    AMENDED = "amended"             # 8. Renewal / Amendment
    EXPIRED = "expired"             # 9. Expiration / Termination
    TERMINATED = "terminated"       # 9. Expiration / Termination


class ContractType(str, Enum):
    NDA = "nda"
    MSA = "msa"
    SOW = "sow"
    SLA = "sla"
    EMPLOYMENT = "employment"
    VENDOR = "vendor"
    LEASE = "lease"
    PARTNERSHIP = "partnership"
    OTHER = "other"


class RiskLevel(str, Enum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


# ═══════════════════════════════════════════
#  Embedded sub-documents
# ═══════════════════════════════════════════

class Party(BaseModel):
    """A party involved in the contract (internal or external)"""
    name: str
    email: Optional[str] = None
    role: str = "counterparty"         # e.g. "client", "vendor", "counterparty"
    organization: Optional[str] = None


class Obligation(BaseModel):
    """Tracked obligation within a contract (Stage 7: Monitoring)"""
    id: Optional[str] = None
    title: str
    description: Optional[str] = None
    due_date: Optional[date] = None
    responsible_party: Optional[str] = None
    is_completed: bool = False
    completed_at: Optional[datetime] = None


class FileAttachment(BaseModel):
    """Uploaded contract document or supporting file"""
    filename: str
    file_path: str
    file_type: str                      # pdf, docx, etc.
    file_size_bytes: int = 0
    uploaded_by: Optional[str] = None
    uploaded_at: datetime = Field(default_factory=datetime.utcnow)
    version: int = 1


class RiskAnalysis(BaseModel):
    """AI-generated risk assessment"""
    overall_risk: RiskLevel = RiskLevel.LOW
    risk_score: float = 0.0             # 0-100
    risk_factors: list[dict] = []       # [{"clause": "...", "risk": "...", "severity": "high"}]
    analyzed_at: Optional[datetime] = None
    model_used: Optional[str] = None


class StatusChange(BaseModel):
    """Audit entry for status transitions"""
    from_status: ContractStatus
    to_status: ContractStatus
    changed_by: str
    changed_at: datetime = Field(default_factory=datetime.utcnow)
    reason: Optional[str] = None


# ═══════════════════════════════════════════
#  Main Contract Document
# ═══════════════════════════════════════════

class Contract(BaseModel):
    id: Optional[str] = Field(default=None, alias="_id")

    # ── Core info ──
    title: str
    contract_number: Optional[str] = None   # auto-generated ref (e.g. CLM-2026-0001)
    contract_type: ContractType = ContractType.OTHER
    description: Optional[str] = None
    status: ContractStatus = ContractStatus.DRAFT

    # ── Parties ──
    parties: list[Party] = []
    owner_id: Optional[str] = None          # user who created/owns this

    # ── Dates ──
    effective_date: Optional[date] = None
    expiry_date: Optional[date] = None
    signed_date: Optional[date] = None
    renewal_date: Optional[date] = None
    notice_period_days: int = 30            # days before expiry to alert

    # ── Financial ──
    total_value: Optional[float] = None
    currency: str = "USD"

    # ── Documents ──
    attachments: list[FileAttachment] = []
    template_id: Optional[str] = None       # if created from a template

    # ── Obligations (Stage 7: Monitoring) ──
    obligations: list[Obligation] = []

    # ── AI Risk Analysis ──
    risk_analysis: Optional[RiskAnalysis] = None

    # ── Workflow tracking ──
    current_workflow_id: Optional[str] = None
    status_history: list[StatusChange] = []

    # ── Metadata ──
    tags: list[str] = []
    custom_fields: dict = {}
    language: str = "en"

    # ── Timestamps ──
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)

    model_config = {"populate_by_name": True}


# ── MongoDB collection name ──
COLLECTION = "contracts"
