import asyncio
from datetime import UTC, datetime, timedelta
from uuid import uuid4

from fastapi import HTTPException, Response, status
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.modules.auth.cookies import set_auth_cookies
from app.modules.auth.models import User
from app.modules.auth.schemas import (
    SigninRequest,
    SignUpRequest,
)
from app.modules.auth.security import (
    DUMMY_HASH_PASSWORD,
    hash_password,
    verify_password,
)
from app.modules.auth.token import create_auth_token


async def signup_controller(data: SignUpRequest, session: AsyncSession) -> User:
    email = data.email.strip().lower()

    existing_user = await session.scalar(select(User).where(User.email == email))

    if existing_user:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="An account with this email already exists",
        )

    hashed_password = await asyncio.to_thread(hash_password, data.password)

    user = User(
        email=email, hashed_password=hashed_password, full_name=data.full_name.strip()
    )

    session.add(user)

    try:
        await session.commit()
        await session.refresh(user)
    except IntegrityError:
        await session.rollback()

        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="An account with this email already exists",
        ) from None

    return user


async def signin_controller(
    data: SigninRequest, session: AsyncSession, response: Response
) -> User:
    email = data.email.strip().lower()

    user = await session.scalar(select(User).where(User.email == email))

    password = data.password

    hashed_password = (
        user.hashed_password if user and user.hashed_password else DUMMY_HASH_PASSWORD
    )

    password_valid = await asyncio.to_thread(verify_password, password, hashed_password)

    if user is None or not user.hashed_password or not password_valid:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid credentials"
        )

    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN, detail="Your account is inactive"
        )

    if not user.is_verified:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Please verify your email before signing in",
        )

    session_id = uuid4()
    now = datetime.now(UTC)
    session_expires_at = now + timedelta(days=settings.session_expiry_days)

    tokens = create_auth_token(
        user_id=user.id,
        session_id=session_id,
        auth_version=user.auth_version,
        session_expires_at=session_expires_at,
    )

    set_auth_cookies(
        session_expires_at=session_expires_at,
        response=response,
        access_token=tokens["access_token"],
        refresh_token=tokens["refresh_token"],
    )

    return user
