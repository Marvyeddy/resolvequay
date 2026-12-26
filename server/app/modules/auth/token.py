from datetime import UTC, datetime, timedelta
from typing import Literal
from uuid import UUID, uuid4

import jwt

from app.core.config import settings


def create_token(
    user_id: UUID,
    session_id: UUID,
    auth_version: int,
    session_expires_at: datetime,
    token_type: Literal["access", "refresh"],
) -> str:
    now = datetime.now(UTC)

    token_expires_at = (
        now + timedelta(minutes=settings.access_token_expiry_minutes)
        if token_type == "access"
        else now + timedelta(days=settings.refresh_token_expiry_days)
    )

    expires_at = min(token_expires_at, session_expires_at)

    if expires_at <= now:
        raise ValueError("Session has expired.")

    payload = {
        "sub": str(user_id),
        "jti": str(uuid4()),
        "iat": now,
        "type": token_type,
        "sid": str(session_id),
        "auth_version": auth_version,
        "session_exp": int(session_expires_at.timestamp()),
        "exp": expires_at,
    }

    return jwt.encode(
        payload=payload,
        key=settings.jwt_secret_key.get_secret_value(),
        algorithm=settings.jwt_algorithm,
    )


def decode_token(token: str, expected_type: Literal["access", "refresh"]) -> dict:
    payload = jwt.decode(
        jwt=token,
        key=settings.jwt_secret_key.get_secret_value(),
        algorithms=[settings.jwt_algorithm],
        options={
            "require": [
                "sub",
                "jti",
                "iat",
                "type",
                "sid",
                "auth_version",
                "session_exp",
                "exp",
            ]
        },
    )

    if payload["type"] != expected_type:
        raise jwt.InvalidTokenError("Invalid token type")

    return payload


def create_auth_token(
    user_id: UUID, session_id: UUID, auth_version: int, session_expires_at: datetime
):
    return {
        "access_token": create_token(
            user_id=user_id,
            session_id=session_id,
            auth_version=auth_version,
            session_expires_at=session_expires_at,
            token_type="access",
        ),
        "refresh_token": create_token(
            user_id=user_id,
            session_id=session_id,
            auth_version=auth_version,
            session_expires_at=session_expires_at,
            token_type="refresh",
        ),
    }
