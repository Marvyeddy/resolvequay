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
