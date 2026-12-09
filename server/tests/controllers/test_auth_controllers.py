from datetime import UTC, datetime, timedelta
from uuid import uuid4
import uuid
from fastapi import Response
import jwt
import pytest
from unittest.mock import AsyncMock, MagicMock, call, patch
from redis.exceptions import ConnectionError as RedisConnectionError

from server.controllers.auth_controller import (
    logout_controller,
    refresh_controller,
    signin_controller,
    signup_controller,
)
from server.core.exceptions import (
    AccountInactive,
    EmailAlreadyExists,
    InvalidCredentials,
    InvalidToken,
)
from server.core.security import DUMMY_PASSWORD_HASH
from server.models.user import User
from server.schemas.auth import LoginRequest, SignupRequest, UserResponse
from server.services.user_service import UserService

user_service = UserService()
user_id = uuid4()


# ======= signup controller =========
@pytest.mark.asyncio
@patch("server.controllers.auth_controller.send_verification_email")
@patch("server.controllers.auth_controller.hash_password")
async def test_signup_controller_pass(
    mock_hash_password, mock_send_verification_email, session
):
    mock_hash_password.return_value = "mocked_hashed_password"

    # 2. Pass a SignupRequest object into the controller
    signup_data = SignupRequest(
        full_name="testuser",
        email="testuser@email.com",
        password="random-password",
    )

    response = await signup_controller(data=signup_data, session=session)

    # 4. Verify the response and mock calls
    assert isinstance(response, UserResponse)
    assert response.email == "testuser@email.com"
    assert response.full_name == "testuser"
    mock_hash_password.assert_called_once_with("random-password")
    mock_send_verification_email.delay.assert_called_once()


@pytest.mark.asyncio
@patch("server.controllers.auth_controller.send_verification_email")
async def test_signup_controller_fail(mock_send_verification_email, session):
    existing_user = User(
        id=user_id,
        email="testuser@email.com",
        full_name="testuser",
        hashed_password="hashed-password",
    )

    session.add(existing_user)
    await session.commit()
    await session.refresh(existing_user)

    signup_data = SignupRequest(
        full_name="testuser",
        email="testuser@email.com",
        password="random-password",
    )

    with pytest.raises(EmailAlreadyExists):
        await signup_controller(data=signup_data, session=session)

    mock_send_verification_email.delay.assert_not_called()


# ====== signin controller ========
@pytest.mark.asyncio
@patch("server.controllers.auth_controller.set_auth_cookies")
@patch("server.controllers.auth_controller.verify_password")
async def test_signin_controller_pass(mock_verify_password, mock_set_cookies, session):
    user = User(
        id=uuid4(),
        email="testuser@email.com",
        full_name="testuser",
        hashed_password="stored_hashed_password",
        is_active=True,
    )
    session.add(user)
    await session.commit()

    mock_verify_password.return_value = True

    signin_data = LoginRequest(
        email="testuser@email.com",
        password="random-password",
    )

    # 2. Pass a Response object (real or MagicMock) required by signin_controller
    mock_response = MagicMock(spec=Response)

    result = await signin_controller(
        data=signin_data,
        session=session,
        response=mock_response,
    )

    # 3. Verify response, password check arguments, and cookie setter
    assert isinstance(result, UserResponse)
    assert result.email == "testuser@email.com"
    mock_verify_password.assert_called_once_with(
        "random-password", "stored_hashed_password"
    )
    mock_set_cookies.assert_called_once()


@pytest.mark.asyncio
@patch("server.controllers.auth_controller.verify_password")
async def test_signin_controller_unknown_email(mock_verify_password, session):
    mock_verify_password.return_value = False

    signin_data = LoginRequest(
        email="nonexistent@email.com",
        password="random-password",
    )
    mock_response = MagicMock(spec=Response)

    with pytest.raises(InvalidCredentials):
        await signin_controller(
            data=signin_data,
            session=session,
            response=mock_response,
        )

    # Ensures timing-attack protection still runs against the dummy hash
    mock_verify_password.assert_called_once_with("random-password", DUMMY_PASSWORD_HASH)


@pytest.mark.asyncio
@patch("server.controllers.auth_controller.verify_password")
async def test_signin_controller_wrong_password(mock_verify_password, session):
    user = User(
        id=uuid4(),
        email="testuser@email.com",
        full_name="testuser",
        hashed_password="stored_hashed_password",
        is_active=True,
    )
    session.add(user)
    await session.commit()

    mock_verify_password.return_value = False

    signin_data = LoginRequest(
        email="testuser@email.com",
        password="wrong-password",
    )
    mock_response = MagicMock(spec=Response)

    with pytest.raises(InvalidCredentials):
        await signin_controller(
            data=signin_data,
            session=session,
            response=mock_response,
        )


@pytest.mark.asyncio
@patch("server.controllers.auth_controller.verify_password")
async def test_signin_controller_inactive_account(mock_verify_password, session):
    user = User(
        id=uuid4(),
        email="inactive@email.com",
        full_name="inactiveuser",
        hashed_password="stored_hashed_password",
        is_active=False,
    )
    session.add(user)
    await session.commit()

    mock_verify_password.return_value = True

    signin_data = LoginRequest(
        email="inactive@email.com",
        password="random-password",
    )
    mock_response = MagicMock(spec=Response)

    with pytest.raises(AccountInactive):
        await signin_controller(
            data=signin_data,
            session=session,
            response=mock_response,
        )


# ======== logout controller =============
@pytest.mark.asyncio
@patch("server.controllers.auth_controller.clear_auth_cookie")
@patch(
    "server.controllers.auth_controller.token_service.revoke_session",
    new_callable=AsyncMock,
)
@patch(
    "server.controllers.auth_controller.token_service.revoke_token",
    new_callable=AsyncMock,
)
@patch("server.controllers.auth_controller.decode_token")
async def test_logout_controller_pass(
    mock_decode_token,
    mock_revoke_token,
    mock_revoke_session,
    mock_clear_auth_cookie,
):
    response = Response()

    session_jti = str(uuid.uuid4())
    refresh_jti = str(uuid.uuid4())
    shared_sid = str(uuid.uuid4())

    mock_decode_token.side_effect = [
        {
            "jti": session_jti,
            "exp": 2000,
            "sid": shared_sid,
            "session_exp": 5000,
        },
        {
            "jti": refresh_jti,
            "exp": 3000,
            "sid": shared_sid,
            "session_exp": 5000,
        },
    ]

    await logout_controller(
        response=response,
        session_token="dummy-session-token",
        refresh_token="dummy-refresh-token",
    )

    assert mock_decode_token.call_args_list == [
        call(
            "dummy-session-token",
            expected_type="session",
        ),
        call(
            "dummy-refresh-token",
            expected_type="refresh",
        ),
    ]

    assert mock_revoke_token.await_args_list == [
        call(jti=session_jti, exp=2000),
        call(jti=refresh_jti, exp=3000),
    ]

    # Ensures revoke_session is only called once when both tokens share the same sid
    mock_revoke_session.assert_awaited_once_with(
        sid=shared_sid,
        session_exp=5000,
    )

    mock_clear_auth_cookie.assert_called_once_with(response)


@pytest.mark.asyncio
@patch("server.controllers.auth_controller.clear_auth_cookie")
@patch(
    "server.controllers.auth_controller.token_service.revoke_session",
    new_callable=AsyncMock,
)
@patch(
    "server.controllers.auth_controller.token_service.revoke_token",
    new_callable=AsyncMock,
)
@patch("server.controllers.auth_controller.decode_token")
async def test_logout_different_sids_revokes_both_sessions(
    mock_decode_token,
    mock_revoke_token,
    mock_revoke_session,
    mock_clear_auth_cookie,
):
    response = Response()

    session_jti = str(uuid.uuid4())
    refresh_jti = str(uuid.uuid4())
    sid_1 = str(uuid.uuid4())
    sid_2 = str(uuid.uuid4())

    mock_decode_token.side_effect = [
        {
            "jti": session_jti,
            "exp": 2000,
            "sid": sid_1,
            "session_exp": 4000,
        },
        {
            "jti": refresh_jti,
            "exp": 3000,
            "sid": sid_2,
            "session_exp": 5000,
        },
    ]

    await logout_controller(
        response=response,
        session_token="dummy-session-token",
        refresh_token="dummy-refresh-token",
    )

    assert mock_revoke_session.await_args_list == [
        call(sid=sid_1, session_exp=4000),
        call(sid=sid_2, session_exp=5000),
    ]
    mock_clear_auth_cookie.assert_called_once_with(response)


@pytest.mark.asyncio
@patch("server.controllers.auth_controller.clear_auth_cookie")
@patch(
    "server.controllers.auth_controller.token_service.revoke_session",
    new_callable=AsyncMock,
)
@patch(
    "server.controllers.auth_controller.token_service.revoke_token",
    new_callable=AsyncMock,
)
@patch("server.controllers.auth_controller.decode_token")
async def test_logout_expired_session(
    mock_decode_token,
    mock_revoke_token,
    mock_revoke_session,
    mock_clear_auth_cookie,
):
    response = Response()
    refresh_jti = str(uuid.uuid4())
    sid = str(uuid.uuid4())

    mock_decode_token.side_effect = [
        jwt.ExpiredSignatureError("Session expired"),
        {
            "jti": refresh_jti,
            "exp": 3000,
            "sid": sid,
            "session_exp": 5000,
        },
    ]

    await logout_controller(
        response=response,
        session_token="expired-session-token",
        refresh_token="valid-refresh-token",
    )

    mock_revoke_token.assert_awaited_once_with(
        jti=refresh_jti,
        exp=3000,
    )
    mock_revoke_session.assert_awaited_once_with(
        sid=sid,
        session_exp=5000,
    )
    mock_clear_auth_cookie.assert_called_once_with(response)


@pytest.mark.asyncio
@patch("server.controllers.auth_controller.clear_auth_cookie")
@patch(
    "server.controllers.auth_controller.token_service.revoke_session",
    new_callable=AsyncMock,
)
@patch(
    "server.controllers.auth_controller.token_service.revoke_token",
    new_callable=AsyncMock,
)
@patch("server.controllers.auth_controller.decode_token")
async def test_logout_invalid_refresh(
    mock_decode_token,
    mock_revoke_token,
    mock_revoke_session,
    mock_clear_auth_cookie,
):
    response = Response()
    session_jti = str(uuid.uuid4())
    sid = str(uuid.uuid4())

    mock_decode_token.side_effect = [
        {
            "jti": session_jti,
            "exp": 2000,
            "sid": sid,
            "session_exp": 4000,
        },
        jwt.InvalidTokenError("Invalid refresh token"),
    ]

    await logout_controller(
        response=response,
        session_token="valid-session-token",
        refresh_token="invalid-refresh-token",
    )

    mock_revoke_token.assert_awaited_once_with(
        jti=session_jti,
        exp=2000,
    )
    mock_revoke_session.assert_awaited_once_with(
        sid=sid,
        session_exp=4000,
    )
    mock_clear_auth_cookie.assert_called_once_with(response)


@pytest.mark.asyncio
@patch("server.controllers.auth_controller.clear_auth_cookie")
@patch(
    "server.controllers.auth_controller.token_service.revoke_session",
    new_callable=AsyncMock,
)
@patch(
    "server.controllers.auth_controller.token_service.revoke_token",
    new_callable=AsyncMock,
)
@patch("server.controllers.auth_controller.decode_token")
async def test_logout_missing_tokens(
    mock_decode_token,
    mock_revoke_token,
    mock_revoke_session,
    mock_clear_auth_cookie,
):
    response = Response()

    await logout_controller(
        response=response,
        session_token=None,
        refresh_token=None,
    )

    mock_decode_token.assert_not_called()
    mock_revoke_token.assert_not_called()
    mock_revoke_session.assert_not_called()
    mock_clear_auth_cookie.assert_called_once_with(response)


@pytest.mark.asyncio
@patch("server.controllers.auth_controller.clear_auth_cookie")
@patch(
    "server.controllers.auth_controller.token_service.revoke_session",
    new_callable=AsyncMock,
)
@patch(
    "server.controllers.auth_controller.token_service.revoke_token",
    new_callable=AsyncMock,
)
@patch("server.controllers.auth_controller.decode_token")
async def test_logout_redis_failure(
    mock_decode_token,
    mock_revoke_token,
    mock_revoke_session,
    mock_clear_auth_cookie,
):
    response = Response()

    mock_decode_token.return_value = {
        "jti": str(uuid.uuid4()),
        "exp": 2000,
        "sid": str(uuid.uuid4()),
        "session_exp": 4000,
    }

    mock_revoke_token.side_effect = RedisConnectionError("Redis unavailable")

    with pytest.raises(RedisConnectionError):
        await logout_controller(
            response=response,
            session_token="valid-session-token",
            refresh_token="valid-refresh-token",
        )

    mock_revoke_token.assert_awaited_once()
    mock_revoke_session.assert_not_called()
    mock_clear_auth_cookie.assert_not_called()


# ========== refresh controller ===========
@pytest.mark.asyncio
@patch("server.controllers.auth_controller.set_auth_cookies")
@patch("server.controllers.auth_controller.create_auth_tokens")
@patch(
    "server.controllers.auth_controller.token_service.consume_one_time_token",
    new_callable=AsyncMock,
)
@patch("server.controllers.auth_controller.decode_token")
async def test_refresh_pass(
    mock_decode_token,
    mock_consume_one_time_token,
    mock_create_auth_tokens,
    mock_set_auth_cookies,
    session,
):
    user_id = uuid.uuid4()
    jti = str(uuid.uuid4())
    sid = uuid.uuid4()

    now = datetime.now(UTC)

    session_exp = int((now + timedelta(days=30)).timestamp())

    exp = int((now + timedelta(days=7)).timestamp())

    existing_user = User(
        id=user_id,
        email="testuser@email.com",
        full_name="testuser",
        hashed_password="hashed-password",
        is_active=True,
    )

    session.add(existing_user)
    await session.commit()

    mock_decode_token.return_value = {
        "sub": str(user_id),
        "jti": jti,
        "sid": str(sid),
        "session_exp": session_exp,
        "exp": exp,
    }

    mock_consume_one_time_token.return_value = True

    mock_create_auth_tokens.return_value = (
        "new-session-token",
        "new-refresh-token",
    )

    response = Response()

    result = await refresh_controller(
        response=response,
        session=session,
        refresh_token="old-refresh-token",
    )

    assert result.id == user_id
    assert result.email == "testuser@email.com"

    mock_decode_token.assert_called_once_with(
        "old-refresh-token",
        expected_type="refresh",
    )

    mock_consume_one_time_token.assert_awaited_once_with(
        jti=jti,
        exp=exp,
    )

    mock_create_auth_tokens.assert_called_once_with(
        user_id=user_id,
        sid=sid,
        session_exp=session_exp,
    )

    mock_set_auth_cookies.assert_called_once_with(
        response, "new-session-token", "new-refresh-token", session_exp
    )


@pytest.mark.asyncio
@patch("server.controllers.auth_controller.decode_token")
async def test_refresh_missing_token(
    mock_decode_token,
    session,
):
    with pytest.raises(InvalidToken):
        await refresh_controller(
            response=Response(),
            session=session,
            refresh_token=None,
        )

    mock_decode_token.assert_not_called()


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "error",
    [
        jwt.ExpiredSignatureError,
        jwt.InvalidSignatureError,
        jwt.InvalidTokenError,
    ],
)
@patch("server.controllers.auth_controller.decode_token")
async def test_refresh_invalid_token(
    mock_decode_token,
    error,
    session,
):
    mock_decode_token.side_effect = error("Invalid token")

    with pytest.raises(InvalidToken):
        await refresh_controller(
            response=Response(),
            session=session,
            refresh_token="invalid-refresh-token",
        )
