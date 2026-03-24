from datetime import datetime, date
from typing import Optional
from pydantic import BaseModel, Field, field_validator
from app.models.contract import ContractStatus, ContractType, RiskLevel


# ── Request DTOs (what comes IN) ──

class PartyCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=200)
    email: Optional[str] = None
    role: str = "counterparty"
    organization: Optional[str] = None


class ObligationCreate(BaseModel):
    title: str = Field(..., min_length=1, max_length=300)
    description: Optional[str] = None
    due_date: Optional[date] = None
    responsible_party: Optional[str] = None


class ContractCreate(BaseModel):
    """Create contract — like MentorDTO with @NotNull and @Size"""
    title: str = Field(..., min_length=1, max_length=300)
    contract_type: ContractType = ContractType.OTHER
    description: Optional[str] = Field(None, max_length=2000)
    parties: list[PartyCreate] = []
    effective_date: Optional[date] = None
    expiry_date: Optional[date] = None
    total_value: Optional[float] = Field(None, ge=0)
    currency: str = Field("USD", max_length=3)
    template_id: Optional[str] = None
    tags: list[str] = []
    custom_fields: dict = {}
    language: str = "en"
    notice_period_days: int = Field(30, ge=0)

    @field_validator("expiry_date")
    @classmethod
    def expiry_after_effective(cls, v, info):
        effective = info.data.get("effective_date")
        if v and effective and v <= effective:
            raise ValueError("Expiry date must be after effective date")
        return v


class ContractUpdate(BaseModel):
    """Partial update — all fields optional"""
    title: Optional[str] = Field(None, min_length=1, max_length=300)
    contract_type: Optional[ContractType] = None
    description: Optional[str] = Field(None, max_length=2000)
    parties: Optional[list[PartyCreate]] = None
    effective_date: Optional[date] = None
    expiry_date: Optional[date] = None
    total_value: Optional[float] = Field(None, ge=0)
    currency: Optional[str] = Field(None, max_length=3)
    tags: Optional[list[str]] = None
    custom_fields: Optional[dict] = None
    notice_period_days: Optional[int] = Field(None, ge=0)


# ── Response DTOs (what goes OUT) ──

class PartyResponse(BaseModel):
    name: str
    email: Optional[str] = None
    role: str
    organization: Optional[str] = None


class RiskAnalysisResponse(BaseModel):
    overall_risk: RiskLevel
    risk_score: float
    risk_factors: list[dict] = []
    analyzed_at: Optional[datetime] = None


class ContractResponse(BaseModel):
    id: str
    title: str
    contract_number: Optional[str] = None
    contract_type: ContractType
    description: Optional[str] = None
    status: ContractStatus
    parties: list[PartyResponse] = []
    owner_id: Optional[str] = None
    effective_date: Optional[date] = None
    expiry_date: Optional[date] = None
    signed_date: Optional[date] = None
    total_value: Optional[float] = None
    currency: str = "USD"
    risk_analysis: Optional[RiskAnalysisResponse] = None
    tags: list[str] = []
    language: str = "en"
    created_at: datetime
    updated_at: datetime


class ContractListResponse(BaseModel):
    """Paginated list — mirrors Spring Page<Mentor>"""
    items: list[ContractResponse]
    total: int
    page: int
    page_size: int
    total_pages: int
