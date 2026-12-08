from time import time
import jwt
from datetime import UTC, datetime, timedelta
from typing import Literal
from uuid import UUID, uuid4
from pwdlib import PasswordHash
from server.core.config import config as cfg

password_hash = PasswordHash.recommended()

DUMMY_PASSWORD_HASH = password_hash.hash("ResolveQuay-dummy-password")

TokenType = Literal["session", "refresh", "email_verification", "password_reset"]


def hash_password(password: str) -> str:

    return password_hash.hash(password)


def verify_password(password: str, hash: str) -> bool:

    return password_hash.verify(password, hash)


def create_token(
    user_id: UUID,
    token_type: TokenType,
    expires_delta: timedelta,
    *,
    sid: UUID | None = None,
    session_exp: int | None = None,
) -> str:

    now = datetime.now(UTC)
    expires_at = int((now + expires_delta).timestamp())

    payload = {
        "sub": str(user_id),
        "type": token_type,
        "exp": expires_at,
        "iat": now,
        "jti": str(uuid4()),
    }

    if token_type in ("session", "refresh"):
        if sid is None or session_exp is None:
            raise ValueError("Authentication tokens require session information")

        if session_exp <= now.timestamp():
            raise ValueError("Authentication session has expired")

        payload["sid"] = str(sid)
        payload["session_exp"] = session_exp
        payload["exp"] = min(expires_at, session_exp)

    return jwt.encode(
        payload,
        cfg.secret_key.get_secret_value(),
        algorithm=cfg.jwt_algorithm,
    )


def create_session_token(
    user_id: UUID,
    sid: UUID,
    session_exp: int,
) -> str:

    return create_token(
        user_id=user_id,
        token_type="session",
        expires_delta=timedelta(minutes=cfg.session_token_expire_minutes),
        sid=sid,
        session_exp=session_exp,
    )


def create_refresh_token(
    user_id: UUID,
    sid: UUID,
    session_exp: int,
) -> str:

    return create_token(
        user_id=user_id,
        token_type="refresh",
        expires_delta=timedelta(days=cfg.refresh_token_expiry_days),
        sid=sid,
        session_exp=session_exp,
    )


def create_auth_tokens(
    user_id: UUID,
    sid: UUID,
    session_exp: int,
) -> tuple[str, str]:

    return (
        create_session_token(
            user_id=user_id,
            sid=sid,
            session_exp=session_exp,
        ),
        create_refresh_token(
            user_id=user_id,
            sid=sid,
            session_exp=session_exp,
        ),
    )


def create_email_verification_token(user_id: UUID) -> str:

    return create_token(
        user_id=user_id,
        token_type="email_verification",
        expires_delta=timedelta(minutes=cfg.email_token_expire_minutes),
    )


def create_password_reset_token(user_id: UUID) -> str:

    return create_token(
        user_id=user_id,
        token_type="password_reset",
        expires_delta=timedelta(minutes=cfg.email_token_expire_minutes),
    )


def decode_token(
    token: str,
    expected_type: TokenType,
) -> dict:
    payload = jwt.decode(
        token,
        cfg.secret_key.get_secret_value(),
        algorithms=[cfg.jwt_algorithm],
        options={
            "require": ["sub", "type", "jti", "iat", "exp"],
        },
    )

    if payload["type"] != expected_type:
        raise jwt.InvalidTokenError("Invalid token type")

    try:
        UUID(payload["sub"])
        UUID(payload["jti"])

        if expected_type in ("session", "refresh"):
            UUID(payload["sid"])

            session_exp = payload["session_exp"]

            if type(session_exp) is not int:
                raise ValueError("Invalid session expiration")

            if session_exp <= time():
                raise ValueError("Authentication session expired")

            if payload["exp"] > session_exp:
                raise ValueError("Token expires after its session")

    except (KeyError, ValueError, TypeError, AttributeError) as exc:
        raise jwt.InvalidTokenError("Invalid token claims") from exc

    return payload
