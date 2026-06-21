from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel
from supabase import Client
from app.core.auth import UserContext, get_current_user, get_supabase
from app.services.scraper_service import scrape_tenders
from app.services.xray_engine import evaluate_eligibility
import uuid

router = APIRouter(prefix="/api/v1/tenders", tags=["tenders"])

class ScrapeRequest(BaseModel):
    keyword: str

class AnalyzeRequest(BaseModel):
    tender_id: str

@router.post("/scrape", status_code=status.HTTP_200_OK)
async def api_scrape_tenders(
    payload: ScrapeRequest,
    user: UserContext = Depends(get_current_user)
):
    """
    Q12: Triggers the vision agent to scrape eprocure/GeM for tenders.
    """
    results = await scrape_tenders(payload.keyword)
    return {"tenders": [t.model_dump() for t in results]}

@router.post("/analyze", status_code=status.HTTP_200_OK)
async def api_analyze_tender(
    payload: AnalyzeRequest,
    user: UserContext = Depends(get_current_user),
    db: Client = Depends(get_supabase)
):
    """
    Q8: Evaluates a tender against the company vault + GraphRAG laws.
    """
    # 1. Fetch company vault
    res = db.table("company_vault").select("credentials").eq("user_id", str(user.id)).maybe_single().execute()
    if not res.data or not res.data.get("credentials"):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="No company credentials uploaded.")
    
    company_data = res.data["credentials"]
    
    # 2. Run X-Ray Engine
    analysis = await evaluate_eligibility(payload.tender_id, company_data, db)
    
    return {"tender_id": payload.tender_id, "analysis": analysis}
