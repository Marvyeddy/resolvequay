import uuid
import jwt
import pytest

from server.core.dependencies import get_current_user, get_verified_user
from server.core.exceptions import AccountInactive, EmailNotVerified, InvalidToken
from server.models.user import User
from server.schemas.auth import LoginRequest
from unittest.mock import AsyncMock, patch

from server.services.user_service import UserService

user_service = UserService()


# ========= get current user ==========
@pytest.mark.asyncio
@patch(
    "server.core.dependencies.token_service.is_token_revoked",
    new_callable=AsyncMock,
)
@patch(
    "server.core.dependencies.token_service.is_session_revoked",
    new_callable=AsyncMock,
)
@patch("server.core.dependencies.decode_token")
async def test_get_current_user_pass(
    mock_decode_token,
    mock_is_session_revoked,
    mock_is_token_revoked,
    session,
):
    user_id = uuid.uuid4()
    jti = str(uuid.uuid4())
    sid = str(uuid.uuid4())

    mock_decode_token.return_value = {"sub": str(user_id), "jti": jti, "sid": sid}

    mock_is_token_revoked.return_value = False
    mock_is_session_revoked.return_value = False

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

    mock_is_token_revoked.assert_awaited_once_with(jti)
    mock_is_session_revoked.assert_awaited_once_with(sid)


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
@patch(
    "server.core.dependencies.token_service.is_token_revoked",
    new_callable=AsyncMock,
)
@patch(
    "server.core.dependencies.token_service.is_session_revoked",
    new_callable=AsyncMock,
)
@patch("server.core.dependencies.decode_token")
async def test_get_current_user_not_found(
    mock_decode_token,
    mock_is_session_revoked,
    mock_is_token_revoked,
    session,
):
    mock_decode_token.return_value = {
        "sub": str(uuid.uuid4()),
        "jti": str(uuid.uuid4()),
        "sid": str(uuid.uuid4()),
    }

    mock_is_token_revoked.return_value = False
    mock_is_session_revoked.return_value = False

    with pytest.raises(InvalidToken):
        await get_current_user(
            session=session,
            session_token="valid-token",
        )


@pytest.mark.asyncio
@patch(
    "server.core.dependencies.token_service.is_token_revoked",
    new_callable=AsyncMock,
)
@patch(
    "server.core.dependencies.token_service.is_session_revoked",
    new_callable=AsyncMock,
)
@patch("server.core.dependencies.decode_token")
async def test_get_current_user_inactive(
    mock_decode_token,
    mock_is_session_revoked,
    mock_is_token_revoked,
    session,
):
    user_id = uuid.uuid4()

    mock_decode_token.return_value = {
        "sub": str(user_id),
        "jti": str(uuid.uuid4()),
        "sid": str(uuid.uuid4()),
    }

    mock_is_token_revoked.return_value = False
    mock_is_session_revoked.return_value = False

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
        await get_current_user(
            session=session,
            session_token="valid-token",
        )


@pytest.mark.asyncio
@patch(
    "server.core.dependencies.user_service.get_user_by_id",
    new_callable=AsyncMock,
)
@patch(
    "server.core.dependencies.token_service.is_session_revoked",
    new_callable=AsyncMock,
)
@patch(
    "server.core.dependencies.token_service.is_token_revoked",
    new_callable=AsyncMock,
)
@patch("server.core.dependencies.decode_token")
async def test_get_current_user_revoked_session(
    mock_decode_token,
    mock_is_token_revoked,
    mock_is_session_revoked,
    mock_get_user_by_id,
    session,
):
    sid = str(uuid.uuid4())
    jti = str(uuid.uuid4())

    mock_decode_token.return_value = {
        "sub": str(uuid.uuid4()),
        "jti": jti,
        "sid": sid,
    }

    mock_is_token_revoked.return_value = False
    mock_is_session_revoked.return_value = True

    with pytest.raises(InvalidToken):
        await get_current_user(
            session=session,
            session_token="revoked-token",
        )

    mock_is_token_revoked.assert_awaited_once_with(jti)
    mock_is_session_revoked.assert_awaited_once_with(sid)
    mock_get_user_by_id.assert_not_called()


@pytest.mark.asyncio
@patch(
    "server.core.dependencies.user_service.get_user_by_id",
    new_callable=AsyncMock,
)
@patch(
    "server.core.dependencies.token_service.is_session_revoked",
    new_callable=AsyncMock,
)
@patch(
    "server.core.dependencies.token_service.is_token_revoked",
    new_callable=AsyncMock,
)
@patch("server.core.dependencies.decode_token")
async def test_get_current_user_revoked_token(
    mock_decode_token,
    mock_is_token_revoked,
    mock_is_session_revoked,
    mock_get_user_by_id,
    session,
):
    jti = str(uuid.uuid4())

    mock_decode_token.return_value = {
        "sub": str(uuid.uuid4()),
        "jti": jti,
        "sid": str(uuid.uuid4()),
    }

    mock_is_session_revoked.return_value = False
    mock_is_token_revoked.return_value = True

    with pytest.raises(InvalidToken):
        await get_current_user(
            session=session,
            session_token="revoked-token",
        )

    mock_is_token_revoked.assert_awaited_once_with(jti)
    mock_is_session_revoked.assert_not_awaited()
    mock_get_user_by_id.assert_not_called()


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
