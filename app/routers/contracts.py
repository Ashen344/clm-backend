from typing import Optional
from fastapi import APIRouter, Query
from app.schemas.contract import (
    ContractCreate, ContractUpdate,
    ContractResponse, ContractListResponse,
)
from app.services.contract_service import contract_service

router = APIRouter(prefix="/api/v1/contracts", tags=["Contracts"])


@router.get("", response_model=ContractListResponse)
async def get_all_contracts(
    page: int = Query(1, ge=1),
    page_size: int = Query(10, ge=1, le=100),
    status: Optional[str] = None,
    contract_type: Optional[str] = None,
    owner_id: Optional[str] = None,
    search: Optional[str] = None,
):
    """List contracts with pagination, filtering, and search."""
    result = await contract_service.get_all_contracts(
        page=page, page_size=page_size,
        status=status, contract_type=contract_type,
        owner_id=owner_id, search=search,
    )
    return result


@router.get("/{contract_id}")
async def get_contract(contract_id: str):
    """Get contract by ID."""
    return await contract_service.get_contract_by_id(contract_id)


@router.post("", status_code=201)
async def create_contract(data: ContractCreate):
    """Create a new contract."""
    # TODO: extract owner_id from auth token (like MentorController does with UserPrincipal)
    owner_id = "system"
    return await contract_service.create_contract(data.model_dump(), owner_id)


@router.put("/{contract_id}")
async def update_contract(contract_id: str, data: ContractUpdate):
    """Update contract fields."""
    return await contract_service.update_contract(
        contract_id, data.model_dump(exclude_unset=True)
    )


@router.delete("/{contract_id}", status_code=204)
async def delete_contract(contract_id: str):
    """Delete a contract."""
    await contract_service.delete_contract(contract_id)


@router.patch("/{contract_id}/status")
async def change_contract_status(
    contract_id: str,
    new_status: str = Query(...),
    reason: Optional[str] = None,
):
    """Change contract status (with audit trail)."""
    # TODO: extract user_id from auth
    user_id = "system"
    return await contract_service.change_status(contract_id, new_status, user_id, reason)
