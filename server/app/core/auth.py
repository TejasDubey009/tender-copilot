from dataclasses import dataclass
from uuid import UUID

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from supabase import Client, create_client

from app.core.config import Settings, get_settings

_bearer = HTTPBearer()


def get_supabase(settings: Settings = Depends(get_settings)) -> Client:
    """Anon client — respects RLS policies."""
    return create_client(settings.supabase_url, settings.supabase_anon_key)


def get_supabase_admin(settings: Settings = Depends(get_settings)) -> Client:
    """Service-role client — bypasses RLS. Use only in trusted job/admin routes."""
    return create_client(settings.supabase_url, settings.supabase_service_key)


@dataclass
class UserContext:
    id: UUID
    email: str
    role: str = "contractor"


async def get_current_user(
    creds: HTTPAuthorizationCredentials = Depends(_bearer),
    settings: Settings = Depends(get_settings),
) -> UserContext:
    """
    Q11: Supabase Magic Link issues a standard JWT.
    We validate it by calling supabase.auth.get_user(token) — the same
    flow works for both Magic Link and any future OAuth tokens.
    """
    try:
        client: Client = create_client(settings.supabase_url, settings.supabase_anon_key)
        response = client.auth.get_user(creds.credentials)
        user = response.user
        if user is None:
            raise ValueError("No user in response")
    except Exception:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired token.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    return UserContext(
        id=UUID(user.id),
        email=user.email or "",
        role=user.user_metadata.get("role", "contractor"),
    )
