from functools import lru_cache
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8")

    # ── Supabase ─────────────────────────────────────────────────────────
    supabase_url: str
    supabase_anon_key: str
    supabase_service_key: str   # Admin key — never exposed to client

    # ── Gemini ───────────────────────────────────────────────────────────
    gemini_api_key: str

    # ── Government Verification APIs (Q3) ───────────────────────────────
    gov_gst_api_url: str = "https://api.gst.gov.in/commonapi/v1.1/search"
    gov_gst_api_key: str = ""       # Set via .env when credentials obtained
    gov_udyam_api_url: str = "https://udyamregistration.gov.in/API/verify"
    gov_udyam_api_key: str = ""

    # ── WhatsApp / Meta ──────────────────────────────────────────────────
    whatsapp_verify_token: str = "tender_copilot_verify_2025"
    meta_app_secret: str = ""

    # ── Embedding model flag (Q5) ────────────────────────────────────────
    # "gemini" → text-embedding-004 (768-dim, zero-padded to 1024)
    # "local"  → custom ONNX model (1024-dim native)
    embedding_backend: str = "gemini"
    embedding_dim: int = 768        # Actual output dim of the chosen model

    # ── App ──────────────────────────────────────────────────────────────
    app_env: str = "development"
    cors_origins: list[str] = ["http://localhost:3000"]


@lru_cache
def get_settings() -> Settings:
    return Settings()
