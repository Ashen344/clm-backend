from fastapi import APIRouter
from app.schemas.approval import ApprovalCreate, VoteCreate, ApprovalResponse
from app.services.approval_service import approval_service

router = APIRouter(prefix="/api/v1/approvals", tags=["Approvals"])


@router.post("", status_code=201)
async def create_approval(data: ApprovalCreate):
    """Create a new approval request."""
    return await approval_service.create_approval(data.model_dump())


@router.get("/{approval_id}")
async def get_approval(approval_id: str):
    """Get approval by ID."""
    return await approval_service.get_approval(approval_id)


@router.post("/{approval_id}/vote")
async def cast_vote(approval_id: str, data: VoteCreate):
    """Cast a vote on an approval."""
    user_id = "system"  # TODO: from auth
    return await approval_service.cast_vote(
        approval_id, user_id, data.decision.value, data.comments
    )


@router.get("/pending/{user_id}")
async def get_pending_approvals(user_id: str):
    """Get all pending approvals for a user."""
    return await approval_service.get_pending_for_user(user_id)
