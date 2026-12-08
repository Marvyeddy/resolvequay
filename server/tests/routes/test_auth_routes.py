from unittest.mock import AsyncMock, patch
import uuid
from fastapi import Response
import pytest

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
