import asyncio
from datetime import UTC, datetime, timedelta
from urllib.parse import urlencode
from uuid import UUID, uuid4
from server.core.config import config as cfg
import jwt
from fastapi import Response
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession
from server.core.cookies import clear_auth_cookie, set_auth_cookies
from server.core.exceptions import (
    AccountInactive,
    EmailAlreadyExists,
    InvalidCredentials,
    InvalidToken,
)
from server.core.logger import get_app_logger
from server.core.security import (
    DUMMY_PASSWORD_HASH,
    create_auth_tokens,
    create_email_verification_token,
    decode_token,
    hash_password,
    verify_password,
)
from server.schemas.auth import (
    EmailVerificationRequest,
    LoginRequest,
    SignupRequest,
    UserResponse,
)
from server.services.token_service import TokenService
from server.services.user_service import UserService
from server.tasks.email_tasks import send_verification_email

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

    verification_token = create_email_verification_token(user.id)

    verification_url = (
        f"{cfg.frontend_url.rstrip('/')}/verify-email?"
        f"{urlencode({'token': verification_token})}"
    )

    send_verification_email.delay(
        recipient=user.email,
        full_name=user.full_name,
        verification_url=verification_url,
    )

    logger.info("User registered successfully | user_id=%s", user.id)

    return UserResponse.model_validate(user)


async def signin_controller(
    data: LoginRequest,
    session: AsyncSession,
    response: Response,
) -> UserResponse:
    user = await user_service.get_user_by_email(data.email, session)

    hashed_password = user.hashed_password if user else DUMMY_PASSWORD_HASH

    is_valid = await asyncio.to_thread(
        verify_password,
        data.password,
        hashed_password,
    )

    if not user or not is_valid:
        raise InvalidCredentials()

    if not user.is_active:
        raise AccountInactive()

    sid = uuid4()

    session_exp = int(
        (
            datetime.now(UTC) + timedelta(days=cfg.absolute_session_expire_days)
        ).timestamp()
    )

    session_token, refresh_token = create_auth_tokens(
        user_id=user.id,
        sid=sid,
        session_exp=session_exp,
    )

    set_auth_cookies(response, session_token, refresh_token, session_exp)

    logger.info("User logged in successfully | user_id=%s", user.id)

    return UserResponse.model_validate(user)


async def logout_controller(
    response: Response,
    session_token: str | None,
    refresh_token: str | None,
) -> None:
    revoked_sessions: set[str] = set()

    tokens = (
        (session_token, "session"),
        (refresh_token, "refresh"),
    )

    for token, token_type in tokens:
        if not token:
            continue

        try:
            payload = decode_token(
                token,
                expected_type=token_type,
            )
        except jwt.InvalidTokenError:
            logger.debug(
                "Invalid token encountered during logout | type=%s",
                token_type,
            )
            continue

        await token_service.revoke_token(
            jti=payload["jti"],
            exp=payload["exp"],
        )

        sid = payload["sid"]

        if sid not in revoked_sessions:
            await token_service.revoke_session(
                sid=sid,
                session_exp=payload["session_exp"],
            )
            revoked_sessions.add(sid)

    clear_auth_cookie(response)

    logger.info("Logout completed")


# =========== refresh controller ===========
async def refresh_controller(
    response: Response,
    session: AsyncSession,
    refresh_token: str | None,
) -> UserResponse:
    if not refresh_token:
        logger.debug("Refresh token cookie is missing")
        raise InvalidToken()

    try:
        payload = decode_token(
            refresh_token,
            expected_type="refresh",
        )

        user_id = UUID(payload["sub"])
        sid = UUID(payload["sid"])
        session_exp = payload["session_exp"]
    except (
        jwt.InvalidTokenError,
        KeyError,
        ValueError,
        TypeError,
    ) as exc:
        logger.debug(
            "Refresh token validation failed | reason=%s",
            type(exc).__name__,
        )
        raise InvalidToken() from exc

    if await token_service.is_session_revoked(str(sid)):
        logger.debug("Refresh rejected because session is revoked | sid=%s", sid)
        raise InvalidToken()

    user = await user_service.get_user_by_id(
        user_id=user_id,
        session=session,
    )

    if user is None:
        raise InvalidToken()

    if not user.is_active:
        raise AccountInactive()

    consumed = await token_service.consume_one_time_token(
        jti=payload["jti"],
        exp=payload["exp"],
    )

    if not consumed:
        logger.warning(
            "Refresh token consumption rejected | user_id=%s",
            user_id,
        )

        await token_service.revoke_session(
            sid=str(sid),
            session_exp=payload["session_exp"],
        )

        raise InvalidToken()

    session_token, new_refresh_token = create_auth_tokens(
        user_id=user.id,
        sid=sid,
        session_exp=session_exp,
    )

    set_auth_cookies(response, session_token, new_refresh_token, session_exp)

    logger.info(
        "Authentication tokens refreshed | user_id=%s",
        user.id,
    )

    return UserResponse.model_validate(user)


# ========= verify controller ==========
async def verify_email_controller(
    data: EmailVerificationRequest, session: AsyncSession
) -> dict[str, str]:
    try:
        payload = decode_token(data.token, expected_type="email_verification")

        user_id = UUID(payload["sub"])
    except (jwt.InvalidTokenError, KeyError, ValueError) as exc:
        logger.warning(
            "Email verification token validation failed | reason=%s",
            type(exc).__name__,
        )
        raise InvalidToken() from exc

    user = await user_service.get_user_by_id(user_id, session)

    if user is None:
        InvalidToken()

    consumed = await token_service.consume_one_time_token(
        jti=payload["jti"],
        exp=payload["exp"],
    )

    if not consumed:
        raise InvalidToken()

    if not user.is_verified:
        user.is_verified = True
        await session.commit()

    logger.info(
        "Email verified successfully | user_id=%s",
        user.id,
    )

    return {"message": "Email verified successfully"}
