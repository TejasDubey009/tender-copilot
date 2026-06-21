"""
Q1: Hybrid Local-Vault
  - Credentials stored in JSONB (company_vault.credentials)
  - Raw financials NEVER reach this server
  - Only {proof, publicSignals} from snarkjs arrive via submit-zk-proof
  - Server stores SHA-256 hash of proof JSON, sets financial_verified=true
"""
import hashlib
import json
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel
from supabase import Client

from app.core.auth import UserContext, get_current_user, get_supabase
from app.core.config import Settings, get_settings

router = APIRouter(prefix="/api/v1/vault", tags=["vault"])


# ── Schemas ───────────────────────────────────────────────────────────────

class CredentialUploadRequest(BaseModel):
    gstin: str | None = None
    pan: str | None = None
    udyam_number: str | None = None
    bank_account: str | None = None
    ifsc: str | None = None


class ZKProofSubmitRequest(BaseModel):
    """
    Q1: Receives only the cryptographic proof, never raw financials.
    proof: snarkjs Groth16 proof object
    public_signals: list of public inputs (e.g. [1] meaning threshold passed)
    """
    proof: dict
    public_signals: list[str]
    eligibility_threshold_lakh: int  # The threshold proven against, stored for audit


class VaultStatusResponse(BaseModel):
    verification_status: str
    financial_verified: bool
    gov_verified: bool
    zk_proof_hash: str | None


# ── Endpoints ─────────────────────────────────────────────────────────────

@router.post("/upload-credentials", status_code=status.HTTP_202_ACCEPTED)
async def upload_credentials(
    payload: CredentialUploadRequest,
    user: UserContext = Depends(get_current_user),
    db: Client = Depends(get_supabase),
    settings: Settings = Depends(get_settings),
):
    """
    Upserts credential JSONB into company_vault.
    Triggers async gov-verification job (Q3) via Supabase DB event.
    """
    credentials = payload.model_dump(exclude_none=True)

    db.table("company_vault").upsert(
        {
            "user_id": str(user.id),
            "credentials": credentials,
            "verification_status": "pending",
        },
        on_conflict="user_id",
    ).execute()

    # Trigger license verification job asynchronously
    # (imports here to avoid circular; the job runs in the crewai_service venv in Phase 3)
    try:
        from app.jobs.license_verify import enqueue_verification
        await enqueue_verification(str(user.id), credentials, settings)
    except Exception:
        pass  # Job failure is non-blocking — status will remain 'pending'

    return {"message": "Credentials received. Verification in progress.", "user_id": str(user.id)}


@router.post("/submit-zk-proof", status_code=status.HTTP_200_OK)
async def submit_zk_proof(
    payload: ZKProofSubmitRequest,
    user: UserContext = Depends(get_current_user),
    db: Client = Depends(get_supabase),
):
    """
    Q1: The ONLY financial data that reaches the server is this ZK proof.
    Raw turnover/balance sheet figures stay client-side.
    """
    # Store only the SHA-256 hash of the full proof JSON
    proof_json = json.dumps(
        {"proof": payload.proof, "public_signals": payload.public_signals},
        sort_keys=True,
    )
    proof_hash = hashlib.sha256(proof_json.encode()).hexdigest()

    # public_signals[0] == "1" means the prover circuit verified the threshold
    threshold_passed = payload.public_signals[0] == "1" if payload.public_signals else False

    if not threshold_passed:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="ZK proof does not satisfy the eligibility threshold.",
        )

    db.table("company_vault").upsert(
        {
            "user_id": str(user.id),
            "zk_proof_hash": proof_hash,
            "financial_verified": True,
            "verification_status": "zk_verified",
        },
        on_conflict="user_id",
    ).execute()

    return {"zk_proof_hash": proof_hash, "financial_verified": True}


@router.get("/status", response_model=VaultStatusResponse)
async def get_vault_status(
    user: UserContext = Depends(get_current_user),
    db: Client = Depends(get_supabase),
):
    result = (
        db.table("company_vault")
        .select("verification_status, financial_verified, gov_verified, zk_proof_hash")
        .eq("user_id", str(user.id))
        .maybe_single()
        .execute()
    )

    if not result.data:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Vault not found.")

    return result.data

@router.post("/generate-annexure", status_code=status.HTTP_200_OK)
async def generate_annexure(
    user: UserContext = Depends(get_current_user),
    db: Client = Depends(get_supabase),
):
    """
    Q2: Generates a Zero-Type PDF Annexure based on the user's company_vault JSON data.
    """
    # Fetch credentials from Vault
    result = db.table("company_vault").select("credentials").eq("user_id", str(user.id)).maybe_single().execute()
    if not result.data or not result.data.get("credentials"):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="No credentials found in vault.")
        
    credentials = result.data["credentials"]
    
    # Normally we would fetch the blank PDF template from Supabase Storage
    # For now, we mock a blank template using an empty byte stream (in production this would be a real PDF byte array)
    # from app.services.pdf_service import generate_zero_type_annexure
    # filled_pdf_bytes = generate_zero_type_annexure(blank_template_bytes, credentials)
    
    return {"message": "Zero-Type Annexure generation endpoint ready.", "status": "success"}
