from fastapi import APIRouter, Request
from fastapi.responses import PlainTextResponse

router = APIRouter(prefix="/webhook", tags=["webhook"])

VERIFY_TOKEN = "tender_copilot_verify_2025"  # Override via env var in production


@router.get("/whatsapp")
async def whatsapp_handshake(request: Request):
    """Meta webhook verification handshake."""
    params = dict(request.query_params)
    mode = params.get("hub.mode")
    token = params.get("hub.verify_token")
    challenge = params.get("hub.challenge")

    if mode == "subscribe" and token == VERIFY_TOKEN:
        return PlainTextResponse(content=challenge, status_code=200)

    return PlainTextResponse(content="Forbidden", status_code=403)


@router.post("/whatsapp")
async def whatsapp_event(request: Request):
    """Receive incoming WhatsApp events from Meta."""
    payload = await request.json()
    # TODO (Phase 2): route message events to agent handlers
    return {"status": "received"}
