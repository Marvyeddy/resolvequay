import jwt
from typing import Annotated
from uuid import UUID

from fastapi import Cookie, Depends

from server.core.exceptions import (
    AccountInactive,
    EmailNotVerified,
    InvalidToken,
)
from server.core.logger import get_app_logger
from server.core.security import decode_token
from server.external.database import SessionDep
from server.services.token_service import TokenService
from server.services.user_service import UserService
from server.models.user import User

logger = get_app_logger(__name__)
user_service = UserService()
token_service = TokenService()


async def get_current_user(
    session: SessionDep,
    session_token: Annotated[
        str | None,
        Cookie(alias="session-token"),
    ] = None,
) -> User:
    if not session_token:
        logger.debug("Session cookie is missing")
        raise InvalidToken()

    try:
        payload = decode_token(
            session_token,
            expected_type="session",
        )

        user_id = UUID(payload["sub"])

    except jwt.InvalidTokenError as exc:
        logger.warning(
            "JWT validation failed | reason=%s",
            type(exc).__name__,
        )
        raise InvalidToken() from exc

    if await token_service.is_token_revoked(payload["jti"]):
        logger.warning("Revoked session token rejected")
        raise InvalidToken()

    if await token_service.is_session_revoked(payload["sid"]):
        raise InvalidToken()

    user = await user_service.get_user_by_id(
        user_id=user_id,
        session=session,
    )

    if user is None:
        logger.warning(
            "Authenticated user not found | user_id=%s",
            user_id,
        )
        raise InvalidToken()

    if not user.is_active:
        logger.warning(
            "Inactive account access denied | user_id=%s",
            user.id,
        )
        raise AccountInactive()

    return user


CurrentUserDep = Annotated[User, Depends(get_current_user)]


async def get_verified_user(user: CurrentUserDep) -> User:
    if not user.is_verified:
        logger.debug(
            "Unverified account access denied | user_id=%s",
            user.id,
        )
        raise EmailNotVerified()

    return user


VerifiedUserDep = Annotated[User, Depends(get_verified_user)]
