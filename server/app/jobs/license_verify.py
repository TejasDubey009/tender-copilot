"""
Q3: Automated backend hooks for government verification.
    Stubs gracefully when API keys not configured.
"""
import asyncio
import httpx
from app.core.config import Settings


async def verify_gst(gstin: str, settings: Settings) -> dict:
    if not settings.gov_gst_api_key:
        return {"verified": False, "status": "api_key_not_configured", "gstin": gstin}
    async with httpx.AsyncClient(timeout=10.0) as client:
        try:
            r = await client.get(settings.gov_gst_api_url, params={"gstin": gstin},
                                 headers={"Authorization": f"Bearer {settings.gov_gst_api_key}"})
            d = r.json()
            return {"verified": r.status_code == 200 and d.get("sts") == "Active",
                    "status": d.get("sts", "unknown"), "gstin": gstin}
        except Exception as e:
            return {"verified": False, "status": "api_error", "error": str(e), "gstin": gstin}


async def verify_udyam(udyam_number: str, settings: Settings) -> dict:
    if not settings.gov_udyam_api_key:
        return {"verified": False, "status": "api_key_not_configured", "udyam_number": udyam_number}
    async with httpx.AsyncClient(timeout=10.0) as client:
        try:
            r = await client.post(settings.gov_udyam_api_url,
                                  json={"udyamRegistrationNumber": udyam_number},
                                  headers={"Authorization": f"Bearer {settings.gov_udyam_api_key}",
                                           "Content-Type": "application/json"})
            d = r.json()
            return {"verified": r.status_code == 200 and d.get("status") == "ACTIVE",
                    "status": d.get("status", "unknown"), "udyam_number": udyam_number}
        except Exception as e:
            return {"verified": False, "status": "api_error", "error": str(e), "udyam_number": udyam_number}


async def run_verification_pipeline(user_id: str, credentials: dict, settings: Settings, supabase_admin) -> None:
    tasks = []
    if credentials.get("gstin"):
        tasks.append(verify_gst(credentials["gstin"], settings))
    if credentials.get("udyam_number"):
        tasks.append(verify_udyam(credentials["udyam_number"], settings))
    results = await asyncio.gather(*tasks, return_exceptions=True)
    all_verified = all(isinstance(r, dict) and r.get("verified") for r in results)
    supabase_admin.table("company_vault").update({
        "verification_status": "gov_check_passed" if all_verified else "gov_check_failed",
        "gov_verified": all_verified,
    }).eq("user_id", user_id).execute()


async def enqueue_verification(user_id: str, credentials: dict, settings: Settings) -> None:
    from supabase import create_client
    admin = create_client(settings.supabase_url, settings.supabase_service_key)
    asyncio.create_task(run_verification_pipeline(user_id, credentials, settings, admin))
