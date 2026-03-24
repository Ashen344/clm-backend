from typing import Optional
from fastapi import APIRouter, Query
from app.schemas.workflow import WorkflowCreate, WorkflowResponse
from app.services.workflow_engine import workflow_engine

router = APIRouter(prefix="/api/v1/workflows", tags=["Workflows"])


@router.post("", status_code=201)
async def create_workflow(data: WorkflowCreate):
    """Start a new workflow for a contract."""
    user_id = "system"  # TODO: from auth
    return await workflow_engine.create_workflow(data.model_dump(), user_id)


@router.get("/{workflow_id}")
async def get_workflow(workflow_id: str):
    """Get workflow by ID."""
    return await workflow_engine.get_workflow(workflow_id)


@router.get("/contract/{contract_id}")
async def get_workflows_by_contract(contract_id: str):
    """Get all workflows for a contract."""
    return await workflow_engine.get_workflows_by_contract(contract_id)


@router.post("/{workflow_id}/advance")
async def advance_workflow(
    workflow_id: str,
    decision: Optional[str] = None,
    comments: Optional[str] = None,
):
    """Complete current step and advance to next."""
    user_id = "system"  # TODO: from auth
    return await workflow_engine.advance_step(workflow_id, user_id, decision, comments)


@router.post("/{workflow_id}/reject")
async def reject_workflow(
    workflow_id: str,
    comments: Optional[str] = None,
):
    """Reject at current step — cancels workflow."""
    user_id = "system"  # TODO: from auth
    return await workflow_engine.reject_step(workflow_id, user_id, comments)
