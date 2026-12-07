from uuid import uuid4
import pytest

from server.models.user import User
from server.services.user_service import UserService

user_id = uuid4()
user_service = UserService()


@pytest.mark.asyncio
async def test_get_user_by_id(session):
    existing_user = User(
        id=user_id,
        email="testuser@email.com",
        full_name="testuser",
        hashed_password="hashed-password",
    )

    session.add(existing_user)
    await session.commit()
    await session.refresh(existing_user)

    user = await user_service.get_user_by_id(existing_user.id, session)

    assert user.email == "testuser@email.com"
    assert user.full_name == "testuser"
    assert user.hashed_password == "hashed-password"


@pytest.mark.asyncio
async def test_get_user_by_email(session):
    existing_user = User(
        id=user_id,
        email="testuser@email.com",
        full_name="testuser",
        hashed_password="hashed-password",
    )

    session.add(existing_user)
    await session.commit()
    await session.refresh(existing_user)

    user = await user_service.get_user_by_email(existing_user.email, session)

    assert user.email == "testuser@email.com"
    assert user.full_name == "testuser"


@pytest.mark.asyncio
async def test_create_user(session):
    user_data = {
        "full_name": "testuser",
        "email": "testuser@email.com",
        "password": "hashed-password",
    }

    user = await user_service.create_user(**user_data, session=session)

    assert user.full_name == "testuser"
    assert user.email == "testuser@email.com"
    assert user.hashed_password == "hashed-password"
