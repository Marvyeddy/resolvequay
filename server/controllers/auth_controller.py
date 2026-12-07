import asyncio
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession
from server.core.exceptions import EmailAlreadyExists
from server.core.logger import get_app_logger
from server.core.security import hash_password
from server.schemas.auth import SignupRequest, UserResponse
from server.services.user_service import UserService

logger = get_app_logger(__name__)
user_service = UserService()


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
