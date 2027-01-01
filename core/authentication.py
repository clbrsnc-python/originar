"""Google OAuth 2.0 authentication and Guest Temporary Mode."""

import secrets
from dataclasses import dataclass
from urllib.parse import urlencode

import httpx
from sqlalchemy import select
from sqlalchemy.orm import Session

from config import get_settings
from core.models import User


@dataclass(frozen=True)
class SessionUser:
    """Represents the active Google-authenticated or guest user in Streamlit session."""

    user_id: int | None
    email: str | None
    display_name: str
    is_authenticated: bool
    auth_provider: str  # "guest" | "google"
    guest_session_id: str | None = None


def build_google_oauth_url(state_token: str) -> str | None:
    """Build a Google OAuth 2.0 authorization URL when credentials are configured."""
    settings = get_settings()
    if not settings.google_oauth_configured:
        return None

    params = {
        "client_id": settings.google_client_id,
        "redirect_uri": settings.google_redirect_uri,
        "response_type": "code",
        "scope": "openid email profile",
        "access_type": "online",
        "prompt": "select_account",
        "state": state_token,
    }
    return f"https://accounts.google.com/o/oauth2/v2/auth?{urlencode(params)}"


def exchange_google_code(code: str, db: Session) -> SessionUser:
    """Exchange a Google OAuth authorization code for user info and upsert SQLite User."""
    settings = get_settings()
    if not settings.google_oauth_configured:
        raise ValueError("Google OAuth credentials are not configured.")

    with httpx.Client(timeout=10.0) as client:
        token_resp = client.post(
            "https://oauth2.googleapis.com/token",
            data={
                "code": code,
                "client_id": settings.google_client_id,
                "client_secret": settings.google_client_secret,
                "redirect_uri": settings.google_redirect_uri,
                "grant_type": "authorization_code",
            },
        )
        token_resp.raise_for_status()
        access_token = token_resp.json().get("access_token")
        if not access_token:
            raise ValueError("Google token response did not include an access_token.")

        info_resp = client.get(
            "https://openidconnect.googleapis.com/v1/userinfo",
            headers={"Authorization": f"Bearer {access_token}"},
        )
        info_resp.raise_for_status()
        profile = info_resp.json()

    email = (profile.get("email") or "").strip().lower()
    if not email:
        raise ValueError("Google userinfo did not return an email address.")
    display_name = (profile.get("name") or email.split("@")[0]).strip()

    return upsert_google_user(email=email, display_name=display_name, db=db)


def upsert_google_user(email: str, display_name: str, db: Session) -> SessionUser:
    """Find or create a Google-authenticated user in the database."""
    clean_email = email.strip().lower()
    user = db.scalar(select(User).where(User.email == clean_email))
    if user is None:
        user = User(
            email=clean_email,
            display_name=display_name.strip() or clean_email,
            password_hash=None,
            role="user",
            is_active=True,
        )
        db.add(user)
        db.flush()
    else:
        user.display_name = display_name.strip() or user.display_name
        db.flush()

    return SessionUser(
        user_id=user.id,
        email=user.email,
        display_name=user.display_name,
        is_authenticated=True,
        auth_provider="google",
    )


def create_guest_user() -> SessionUser:
    """Create an isolated temporary guest session user."""
    return SessionUser(
        user_id=None,
        email=None,
        display_name="Guest (Temporary Mode)",
        is_authenticated=False,
        auth_provider="guest",
        guest_session_id=secrets.token_urlsafe(16),
    )
