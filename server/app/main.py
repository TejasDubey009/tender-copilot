from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.core.config import get_settings
from app.routers import assets, matchmaking, vault, webhook, admin, tenders

settings = get_settings()

app = FastAPI(
    title="Tender Intelligence Co-Pilot API",
    version="0.2.0",
    description="Enterprise-grade autonomous B2B SaaS backend for Indian MSME contractors.",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ── Routers ───────────────────────────────────────────────────────────────
app.include_router(webhook.router)
app.include_router(vault.router)
app.include_router(assets.router)
app.include_router(matchmaking.router)
app.include_router(admin.router)
app.include_router(tenders.router)


@app.get("/health", tags=["infra"])
async def health():
    return {"status": "ok", "version": "0.2.0"}
