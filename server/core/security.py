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


def create_token(user_id: UUID, token_type: TokenType, expires_delta: timedelta) -> str:

    now = datetime.now(UTC)

    payload = {
        "sub": str(user_id),
        "type": token_type,
        "exp": now + expires_delta,
        "iat": now,
        "jti": str(uuid4()),
    }

    return jwt.encode(
        payload=payload,
        key=cfg.secret_key.get_secret_value(),
        algorithm=cfg.jwt_algorithm,
    )


def create_session_token(user_id: UUID) -> str:

    return create_token(
        user_id=user_id,
        token_type="session",
        expires_delta=timedelta(minutes=cfg.session_token_expire_minutes),
    )


def create_refresh_token(user_id: UUID) -> str:

    return create_token(
        user_id=user_id,
        token_type="refresh",
        expires_delta=timedelta(days=cfg.refresh_token_expiry_days),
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
        leeway=5,
        algorithms=[cfg.jwt_algorithm],
        options={"require": ["sub", "type", "jti", "iat", "exp"]},
    )

    if payload["type"] != expected_type:
        raise jwt.InvalidTokenError("Invalid token type")

    try:
        UUID(payload["sub"])
        UUID(payload["jti"])
    except (ValueError, TypeError, AttributeError) as exc:
        raise jwt.InvalidTokenError("Invalid token claims") from exc

    return payload
