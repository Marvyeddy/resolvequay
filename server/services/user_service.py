from uuid import UUID
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from server.models.user import User


class UserService:
    async def get_user_by_email(self, email: str, session: AsyncSession) -> User | None:
        statement = select(User).where(User.email == email.lower())

        result = await session.execute(statement)

        return result.scalar_one_or_none()

    async def get_user_by_id(self, user_id: UUID, session: AsyncSession) -> User | None:
        return await session.get(User, user_id)

    async def create_user(
        self, full_name: str, email: str, password: str, session: AsyncSession
    ) -> User:
        user = User(full_name=full_name, email=email.lower(), hashed_password=password)

        session.add(user)

        await session.flush()
        await session.refresh(user)

        return user
