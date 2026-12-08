import asyncio
import jwt
from fastapi import Response
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession
from server.core.cookies import clear_auth_cookie, set_auth_cookies
from server.core.exceptions import (
    AccountInactive,
    EmailAlreadyExists,
    InvalidCredentials,
)
from server.core.logger import get_app_logger
from server.core.security import (
    DUMMY_PASSWORD_HASH,
    create_refresh_token,
    create_session_token,
    decode_token,
    hash_password,
    verify_password,
)
from server.schemas.auth import LoginRequest, SignupRequest, UserResponse
from server.services.token_service import TokenService
from server.services.user_service import UserService

logger = get_app_logger(__name__)
user_service = UserService()
token_service = TokenService()


async def signup_controller(data: SignupRequest, session: AsyncSession) -> UserResponse:
    existing_user = await user_service.get_user_by_email(data.email, session)

    if existing_user:
        raise EmailAlreadyExists()

    hashed_password = await asyncio.to_thread(hash_password, data.password)

    try:
        user = await user_service.create_user(
            full_name=data.full_name,
            email=data.email,
            password=hashed_password,
            session=session,
        )

        await session.commit()
    except IntegrityError as exc:
        await session.rollback()

        if getattr(exc.orig, "sqlstate", None) == "23505" and getattr(
            getattr(exc.orig, "diag", None), "constraint_name", None
        ):
            raise EmailAlreadyExists() from exc

        raise

    logger.info("User registered successfully | user_id=%s", user.id)

    return UserResponse.model_validate(user)


async def signin_controller(
    data: LoginRequest, session: AsyncSession, response: Response
) -> UserResponse:
    user = await user_service.get_user_by_email(data.email, session)

    hashed_password = user.hashed_password if user else DUMMY_PASSWORD_HASH

    is_valid = await asyncio.to_thread(verify_password, data.password, hashed_password)

    if not user or not is_valid:
        raise InvalidCredentials()

    if not user.is_active:
        raise AccountInactive()

    session_token = create_session_token(user.id)
    refresh_token = create_refresh_token(user.id)

    set_auth_cookies(response, session_token, refresh_token)

    logger.info("User logged in successfully | user_id=%s", user.id)

    return UserResponse.model_validate(user)


async def logout_controller(
    response: Response,
    session_token: str | None,
    refresh_token: str | None,
) -> None:

    if session_token:
        try:
            payload = decode_token(
                session_token,
                expected_type="session",
            )

        except jwt.InvalidTokenError:
            logger.debug("Invalid session token during logout")

        else:
            await token_service.revoke_token(
                jti=payload["jti"],
                exp=payload["exp"],
            )

    if refresh_token:
        try:
            payload = decode_token(
                refresh_token,
                expected_type="refresh",
            )

        except jwt.InvalidTokenError:
            logger.debug("Invalid refresh token during logout")

        else:
            await token_service.revoke_token(
                jti=payload["jti"],
                exp=payload["exp"],
            )

    clear_auth_cookie(response)

    logger.info("Logout completed")
