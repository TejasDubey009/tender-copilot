"""
Q7: Absolute complementarity rules — score >= 0.85 enforced at DB level (CHECK constraint)
    and at application level before proposing any match.
Q8: Partial-blind identity — discovery queries hit v_consortium_public view,
    which strips company_id. Identity revealed only post-lock.
"""
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel
from supabase import Client

from app.core.auth import UserContext, get_current_user, get_supabase

router = APIRouter(prefix="/api/v1/matchmaking", tags=["matchmaking"])

COMPLEMENTARITY_THRESHOLD = 0.85


class ProfileCreateRequest(BaseModel):
    turnover_band: str
    region: str
    asset_gap_tags: list[str] = []
    capability_tags: list[str] = []


class PublicProfileResponse(BaseModel):
    id: UUID
    turnover_band: str
    region: str
    asset_gap_tags: list[str]
    capability_tags: list[str]


def compute_complementarity(profile_a: dict, profile_b: dict) -> float:
    """Q7: Geometric mean of bidirectional gap-fill scores."""
    a_gaps = set(profile_a.get("asset_gap_tags", []))
    b_caps = set(profile_b.get("capability_tags", []))
    b_gaps = set(profile_b.get("asset_gap_tags", []))
    a_caps = set(profile_a.get("capability_tags", []))
    forward = len(a_gaps & b_caps) / max(len(a_gaps), 1)
    reverse = len(b_gaps & a_caps) / max(len(b_gaps), 1)
    return round((forward * reverse) ** 0.5, 4)


@router.post("/profile", status_code=status.HTTP_201_CREATED)
async def create_profile(
    payload: ProfileCreateRequest,
    user: UserContext = Depends(get_current_user),
    db: Client = Depends(get_supabase),
):
    result = db.table("consortium_profiles").upsert(
        {"company_id": str(user.id), **payload.model_dump(), "is_active": True},
        on_conflict="company_id",
    ).execute()
    return result.data[0]


@router.get("/discover", response_model=list[PublicProfileResponse])
async def discover_matches(
    user: UserContext = Depends(get_current_user),
    db: Client = Depends(get_supabase),
):
    """Q8: Hits v_consortium_public — company_id stripped. Q7: filters >= 0.85."""
    my = db.table("consortium_profiles").select("*").eq("company_id", str(user.id)).maybe_single().execute()
    if not my.data:
        raise HTTPException(status_code=404, detail="Create a profile first.")
    candidates = db.table("v_consortium_public").select("*").eq("is_active", True).neq("id", my.data["id"]).execute()
    return [p for p in (candidates.data or []) if compute_complementarity(my.data, p) >= COMPLEMENTARITY_THRESHOLD]


@router.post("/lock/{match_id}", status_code=status.HTTP_200_OK)
async def lock_match(
    match_id: UUID,
    user: UserContext = Depends(get_current_user),
    db: Client = Depends(get_supabase),
):
    """Q8: Sets identity_revealed=true only after explicit lock by a participant."""
    match = db.table("consortium_matches").select(
        "*, profile_a:consortium_profiles!profile_a_id(company_id,id), profile_b:consortium_profiles!profile_b_id(company_id,id)"
    ).eq("id", str(match_id)).single().execute()
    if not match.data:
        raise HTTPException(status_code=404, detail="Match not found.")
    participants = {match.data["profile_a"]["company_id"], match.data["profile_b"]["company_id"]}
    if str(user.id) not in participants:
        raise HTTPException(status_code=403, detail="Not a match participant.")
    db.table("consortium_matches").update({"match_status": "locked"}).eq("id", str(match_id)).execute()
    db.table("consortium_profiles").update({"identity_revealed": True}).in_(
        "id", [match.data["profile_a"]["id"], match.data["profile_b"]["id"]]
    ).execute()
    return {"match_id": str(match_id), "status": "locked", "identities_revealed": True}
