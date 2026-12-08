from fastapi import Response
from server.core.config import config as cfg


from time import time


def set_auth_cookies(
    response: Response,
    session_token: str,
    refresh_token: str,
    session_exp: int,
):
    remaining_session_seconds = max(0, int(session_exp - time()))

    response.set_cookie(
        key="session-token",
        value=session_token,
        max_age=min(
            cfg.session_token_expire_minutes * 60,
            remaining_session_seconds,
        ),
        secure=cfg.cookie_secure,
        samesite="lax",
        httponly=True,
        path="/",
    )

    response.set_cookie(
        key="refresh-token",
        value=refresh_token,
        max_age=min(
            cfg.refresh_token_expiry_days * 86400,
            remaining_session_seconds,
        ),
        secure=cfg.cookie_secure,
        samesite="lax",
        httponly=True,
        path="/api/v1/auth",
    )


def clear_auth_cookie(response: Response):
    response.delete_cookie(
        key="session-token",
        path="/",
        httponly=True,
        samesite="lax",
        secure=cfg.cookie_secure,
    )

    response.delete_cookie(
        key="refresh-token",
        path="/api/v1/auth",
        httponly=True,
        samesite="lax",
        secure=cfg.cookie_secure,
    )
