from datetime import datetime
from typing import Optional
from pydantic import BaseModel, Field
from app.models.contract import ContractType


class TemplateField(BaseModel):
    """A placeholder field in the template that users fill in"""
    field_key: str                          # e.g. "party_name", "effective_date"
    label: str                              # Display label
    field_type: str = "text"                # text, date, number, select
    is_required: bool = True
    default_value: Optional[str] = None
    options: list[str] = []                 # for select type


class Template(BaseModel):
    id: Optional[str] = Field(default=None, alias="_id")

    name: str
    description: Optional[str] = None
    contract_type: ContractType = ContractType.OTHER
    language: str = "en"

    # ── Template content ──
    content_html: Optional[str] = None      # rich text template body
    fields: list[TemplateField] = []        # dynamic fields to fill
    file_path: Optional[str] = None         # path to docx/pdf template file

    # ── Default workflow config ──
    default_approval_type: Optional[str] = None
    default_approvers: list[str] = []       # default approver user IDs

    # ── Metadata ──
    created_by: Optional[str] = None
    is_active: bool = True
    version: int = 1
    tags: list[str] = []

    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)

    model_config = {"populate_by_name": True}


COLLECTION = "templates"
