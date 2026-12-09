from datetime import UTC, datetime, timedelta
from unittest.mock import AsyncMock, patch
import uuid
from fastapi import Response
import pytest

from server.core.security import create_refresh_token, decode_token
from server.models.user import User
from server.schemas.auth import LoginRequest, SignupRequest


# =========== signup route ========
@pytest.mark.asyncio
async def test_signup_route(client):
    signup_data = SignupRequest(
        full_name="testuser",
        email="testuser@email.com",
        password="random-password",
    ).model_dump()

    response = await client.post("/api/v1/auth/signup", json=signup_data)

    assert response.status_code == 201, response.text

    data = response.json()
    assert data["email"] == "testuser@email.com"
    assert data["full_name"] == "testuser"
    assert "password" not in data
    assert "hashed_password" not in data


# ========= signin route =================
@pytest.mark.asyncio
async def test_signin_route(client):
    signup_data = SignupRequest(
        full_name="testuser",
        email="testuser@email.com",
        password="random-password",
    ).model_dump()
    signup_res = await client.post("/api/v1/auth/signup", json=signup_data)
    assert signup_res.status_code == 201, signup_res.text

    signin_data = LoginRequest(
        email="testuser@email.com",
        password="random-password",
    ).model_dump()

    result = await client.post("/api/v1/auth/signin", json=signin_data)

    assert result.status_code == 200, result.text

    data = result.json()
    assert data["email"] == "testuser@email.com"
    assert data["full_name"] == "testuser"
    assert "password" not in data
    assert "hashed_password" not in data

    assert "set-cookie" in result.headers


# =========== logout route ===========


@pytest.mark.asyncio
async def test_logout_endpoint(
    client,
):
    client.cookies.set(
        "session-token",
        "dummy-session-token",
        domain="localhost.local",
        path="/",
    )

    client.cookies.set(
        "refresh-token",
        "dummy-refresh-token",
        domain="localhost.local",
        path="/api/v1/auth",
    )

    response = await client.post("/api/v1/auth/logout")

    assert response.status_code == 204
    assert response.content == b""

    assert client.cookies.get("session-token") is None
    assert client.cookies.get("refresh-token") is None

    cookies = response.headers.get_list("set-cookie")

    assert any(
        "session-token=" in cookie and "Max-Age=0" in cookie and "Path=/" in cookie
        for cookie in cookies
    )

    assert any(
        "refresh-token=" in cookie
        and "Max-Age=0" in cookie
        and "Path=/api/v1/auth" in cookie
        for cookie in cookies
    )


@pytest.mark.asyncio
async def test_logout_endpoint_without_tokens(client):
    response = await client.post("/api/v1/auth/logout")

    assert response.status_code == 204
    assert response.content == b""


# ======= refresh route ==========
@pytest.mark.asyncio
@patch(
    "server.controllers.auth_controller.token_service.is_session_revoked",
    new_callable=AsyncMock,
)
@patch(
    "server.controllers.auth_controller.token_service.consume_one_time_token",
    new_callable=AsyncMock,
)
async def test_refresh_endpoint(
    mock_consume_one_time_token,
    mock_is_session_revoked,
    client,
    session,
):
    user = User(
        full_name="Test User",
        email="testuser@email.com",
        hashed_password="hashed-password",
    )

    session.add(user)
    await session.commit()
    await session.refresh(user)

    sid = uuid.uuid4()
    session_exp = int((datetime.now(UTC) + timedelta(days=30)).timestamp())

    refresh_token = create_refresh_token(
        user_id=user.id,
        sid=sid,
        session_exp=session_exp,
    )

    mock_consume_one_time_token.return_value = True
    mock_is_session_revoked.return_value = False

    client.cookies.set(
        "refresh-token",
        refresh_token,
        domain="localhost.local",
        path="/api/v1/auth",
    )

    response = await client.post("/api/v1/auth/refresh")

    assert response.status_code == 200, response.text
    assert response.json()["id"] == str(user.id)

    new_session_token = client.cookies.get("session-token")
    new_refresh_token = client.cookies.get("refresh-token")

    assert new_session_token
    assert new_refresh_token
    assert new_refresh_token != refresh_token

    mock_is_session_revoked.assert_awaited_once_with(str(sid))
    mock_consume_one_time_token.assert_awaited_once()
