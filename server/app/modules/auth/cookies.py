from datetime import UTC, datetime
from math import ceil

from fastapi import Response
from server.app.modules.auth.csrf import generate_csrf_token

from app.core.config import settings


def set_auth_cookies(
    session_expires_at: datetime,
    response: Response,
    access_token: str,
    refresh_token: str,
) -> None:
    remaining_seconds = max(
        0, ceil((session_expires_at - datetime.now(UTC)).total_seconds())
    )

    access_max_age = min(settings.access_token_expiry_minutes * 60, remaining_seconds)

    refresh_max_age = min(
        settings.refresh_token_expiry_days * 60 * 60 * 2, remaining_seconds
    )

    response.set_cookie(
        key="access_token",
        value=access_token,
        max_age=access_max_age,
        secure=not settings.debug,
        samesite="none" if not settings.debug else "lax",
        httponly=True,
        path="/",
    )

    response.set_cookie(
        key="refresh_token",
        value=refresh_token,
        max_age=refresh_max_age,
        secure=not settings.debug,
        samesite="none" if not settings.debug else "lax",
        httponly=True,
        path="/api/v1/auth",
    )

    csrf_token = generate_csrf_token()

    response.set_cookie(
        key="csrf_token",
        value=csrf_token,
        max_age=remaining_seconds,
        secure=not settings.debug,
        samesite="none" if not settings.debug else "lax",
        httponly=False,
        path="/",
    )


def clear_cookies(response: Response) -> None:
    cookie_settings = {
        "secure": not settings.debug,
        "samesite": "none" if not settings.debug else "lax",
    }

    response.delete_cookie(
        key="access_token", path="/", httponly=True, **cookie_settings
    )

    response.delete_cookie(
        key="refresh_token", path="/api/v1/auth", httponly=True, **cookie_settings
    )

    response.delete_cookie(
        key="csrf_token", path="/", httponly=False, **cookie_settings
    )
