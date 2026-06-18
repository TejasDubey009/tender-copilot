"""
Q2: Asset Tracking — relational core fields + JSONB params extension.
    Core fields (category, capacity, location, status) are strict columns.
    Dynamic machinery-specific params go into the JSONB `params` column.
"""
from typing import Any
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import BaseModel
from supabase import Client

from app.core.auth import UserContext, get_current_user, get_supabase

router = APIRouter(prefix="/api/v1/assets", tags=["assets"])


# ── Schemas ───────────────────────────────────────────────────────────────

class AssetCreateRequest(BaseModel):
    # Strict relational core (Q2-A)
    category: str
    make: str
    model: str | None = None
    year_of_mfg: int | None = None
    capacity_value: float
    capacity_unit: str
    location_state: str
    location_district: str | None = None
    status: str = "active"
    # Flexible JSONB extension (Q2-B): any dynamic machinery params
    params: dict[str, Any] = {}


class AssetResponse(BaseModel):
    id: UUID
    category: str
    make: str
    capacity_value: float
    capacity_unit: str
    location_state: str
    status: str
    params: dict[str, Any]


# ── Endpoints ─────────────────────────────────────────────────────────────

@router.post("/", status_code=status.HTTP_201_CREATED, response_model=AssetResponse)
async def create_asset(
    payload: AssetCreateRequest,
    user: UserContext = Depends(get_current_user),
    db: Client = Depends(get_supabase),
):
    data = payload.model_dump()
    data["company_id"] = str(user.id)

    result = db.table("asset_inventory").insert(data).execute()

    if not result.data:
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail="Insert failed.")

    return result.data[0]


@router.get("/", response_model=list[AssetResponse])
async def list_assets(
    status_filter: str | None = Query(None, alias="status"),
    category: str | None = None,
    user: UserContext = Depends(get_current_user),
    db: Client = Depends(get_supabase),
):
    query = (
        db.table("asset_inventory")
        .select("id, category, make, capacity_value, capacity_unit, location_state, status, params")
        .eq("company_id", str(user.id))
    )

    if status_filter:
        query = query.eq("status", status_filter)
    if category:
        query = query.eq("category", category)

    result = query.execute()
    return result.data or []


@router.patch("/{asset_id}", status_code=status.HTTP_200_OK)
async def update_asset(
    asset_id: UUID,
    payload: dict[str, Any],
    user: UserContext = Depends(get_current_user),
    db: Client = Depends(get_supabase),
):
    result = (
        db.table("asset_inventory")
        .update(payload)
        .eq("id", str(asset_id))
        .eq("company_id", str(user.id))
        .execute()
    )
    if not result.data:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Asset not found.")
    return result.data[0]
