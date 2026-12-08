import uuid
import jwt
import pytest

from server.core.dependencies import get_current_user, get_verified_user
from server.core.exceptions import AccountInactive, EmailNotVerified, InvalidToken
from server.models.user import User
from server.schemas.auth import LoginRequest
from unittest.mock import patch

from server.services.user_service import UserService

user_service = UserService()


# ========= get current user ==========
@pytest.mark.asyncio
@patch("server.core.dependencies.decode_token")
async def test_get_current_user_pass(mock_decode_token, session):
    user_id = uuid.uuid4()
    mock_decode_token.return_value = {"sub": str(user_id)}

    existing_user = User(
        id=user_id,
        email="testuser@email.com",
        full_name="testuser",
        hashed_password="hashed-password",
        is_active=True,
    )

    session.add(existing_user)
    await session.commit()

    current_user = await get_current_user(
        session=session,
        session_token="any-dummy-token",
    )

    assert current_user.id == user_id
    assert current_user.email == "testuser@email.com"
    mock_decode_token.assert_called_once_with(
        "any-dummy-token",
        expected_type="session",
    )


@pytest.mark.asyncio
async def test_get_current_user_missing_token(session):
    with pytest.raises(InvalidToken):
        await get_current_user(session=session, session_token=None)


@pytest.mark.asyncio
@patch("server.core.dependencies.decode_token")
async def test_get_current_user_invalid_token(mock_decode_token, session):
    # decode_token raises jwt.InvalidTokenError when a token is expired or tampered with
    mock_decode_token.side_effect = jwt.InvalidTokenError("Token expired")

    with pytest.raises(InvalidToken):
        await get_current_user(session=session, session_token="bad-token")

    mock_decode_token.assert_called_once_with("bad-token", expected_type="session")


@pytest.mark.asyncio
@patch("server.core.dependencies.decode_token")
async def test_get_current_user_not_found(mock_decode_token, session):
    # Valid JWT structure, but the user_id does not exist in the DB
    mock_decode_token.return_value = {"sub": str(uuid.uuid4())}

    with pytest.raises(InvalidToken):
        await get_current_user(session=session, session_token="valid-token")


@pytest.mark.asyncio
@patch("server.core.dependencies.decode_token")
async def test_get_current_user_inactive(mock_decode_token, session):
    user_id = uuid.uuid4()
    mock_decode_token.return_value = {"sub": str(user_id)}

    inactive_user = User(
        id=user_id,
        email="inactive@email.com",
        full_name="inactiveuser",
        hashed_password="hashed-password",
        is_active=False,
    )
    session.add(inactive_user)
    await session.commit()

    with pytest.raises(AccountInactive):
        await get_current_user(session=session, session_token="valid-token")


# ======== get verified user ===============
@pytest.mark.asyncio
async def test_get_verified_user_pass(session):
    user_id = uuid.uuid4()
    existing_user = User(
        id=user_id,
        email="testuser@email.com",
        full_name="testuser",
        hashed_password="hashed-password",
        is_active=True,
        is_verified=True,
    )

    session.add(existing_user)
    await session.commit()

    verified_user = await get_verified_user(existing_user)

    assert verified_user.email == "testuser@email.com"
    assert verified_user.is_verified


@pytest.mark.asyncio
async def test_get_verified_user_fail(session):
    user_id = uuid.uuid4()
    existing_user = User(
        id=user_id,
        email="testuser@email.com",
        full_name="testuser",
        hashed_password="hashed-password",
        is_active=True,
        is_verified=False,
    )

    session.add(existing_user)
    await session.commit()

    with pytest.raises(EmailNotVerified):
        await get_verified_user(existing_user)
