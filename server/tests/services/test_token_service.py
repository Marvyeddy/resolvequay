import uuid
import pytest
from unittest.mock import AsyncMock, patch

from server.services.token_service import TokenService

token_service = TokenService()


# ========= redis token service ============
@pytest.mark.asyncio
@patch("server.services.token_service.time")
@patch("server.services.token_service.redis_client.set", new_callable=AsyncMock)
async def test_token_revoked_pass(mock_set, mock_time):
    jti = str(uuid.uuid4())

    mock_time.return_value = 1000
    exp = 1300

    await token_service.revoke_token(exp, jti)

    mock_set.assert_awaited_once_with(
        name=f"resolvequay:auth:blocklist:{jti}", value="1", ex=305
    )


@pytest.mark.asyncio
@patch("server.services.token_service.time")
@patch("server.services.token_service.redis_client.set", new_callable=AsyncMock)
async def test_revoke_expired_token(mock_set, mock_time):
    jti = str(uuid.uuid4())

    mock_time.return_value = 1000
    exp = 900

    await token_service.revoke_token(exp, jti)

    mock_set.assert_not_called()


@pytest.mark.asyncio
@patch("server.services.token_service.time")
@patch(
    "server.services.token_service.redis_client.set",
    new_callable=AsyncMock,
)
async def test_revoke_token_within_leeway(mock_set, mock_time):
    jti = str(uuid.uuid4())

    mock_time.return_value = 1000
    exp = 998

    await token_service.revoke_token(
        jti=jti,
        exp=exp,
    )

    mock_set.assert_awaited_once_with(
        name=f"resolvequay:auth:blocklist:{jti}",
        value="1",
        ex=3,
    )


@pytest.mark.asyncio
@patch(
    "server.services.token_service.redis_client.exists",
    new_callable=AsyncMock,
)
async def test_is_token_revoked_pass(mock_exists):
    jti = str(uuid.uuid4())

    mock_exists.return_value = 1

    result = await token_service.is_token_revoked(jti)

    assert result is True

    mock_exists.assert_awaited_once_with(f"resolvequay:auth:blocklist:{jti}")


@pytest.mark.asyncio
@patch(
    "server.services.token_service.redis_client.exists",
    new_callable=AsyncMock,
)
async def test_is_token_not_revoked(mock_exists):
    jti = str(uuid.uuid4())

    mock_exists.return_value = 0

    result = await token_service.is_token_revoked(jti)

    assert result is False

    mock_exists.assert_awaited_once_with(f"resolvequay:auth:blocklist:{jti}")


@pytest.mark.asyncio
@patch("server.services.token_service.time")
@patch(
    "server.services.token_service.redis_client.set",
    new_callable=AsyncMock,
)
async def test_consume_refresh_token_pass(
    mock_set,
    mock_time,
):
    jti = str(uuid.uuid4())

    mock_time.return_value = 1000
    mock_set.return_value = True

    result = await token_service.consume_one_time_token(
        jti=jti,
        exp=1300,
    )

    assert result is True

    mock_set.assert_awaited_once_with(
        name=f"resolvequay:auth:blocklist:{jti}",
        value="1",
        ex=305,
        nx=True,
    )


@pytest.mark.asyncio
@patch("server.services.token_service.time")
@patch(
    "server.services.token_service.redis_client.set",
    new_callable=AsyncMock,
)
async def test_consume_refresh_token_already_consumed(
    mock_set,
    mock_time,
):
    jti = str(uuid.uuid4())

    mock_time.return_value = 1000
    mock_set.return_value = None

    result = await token_service.consume_one_time_token(
        jti=jti,
        exp=1300,
    )

    assert result is False

    mock_set.assert_awaited_once_with(
        name=f"resolvequay:auth:blocklist:{jti}",
        value="1",
        ex=305,
        nx=True,
    )


@pytest.mark.asyncio
@patch("server.services.token_service.time")
@patch(
    "server.services.token_service.redis_client.set",
    new_callable=AsyncMock,
)
async def test_consume_expired_refresh_token(
    mock_set,
    mock_time,
):
    mock_time.return_value = 1000

    result = await token_service.consume_one_time_token(
        jti=str(uuid.uuid4()),
        exp=900,
    )

    assert result is False

    mock_set.assert_not_called()


@pytest.mark.asyncio
@patch("server.services.token_service.time")
@patch(
    "server.services.token_service.redis_client.set",
    new_callable=AsyncMock,
)
async def test_consume_refresh_token_within_leeway(
    mock_set,
    mock_time,
):
    jti = str(uuid.uuid4())

    mock_time.return_value = 1000
    mock_set.return_value = True

    result = await token_service.consume_one_time_token(
        jti=jti,
        exp=998,
    )

    assert result is True

    mock_set.assert_awaited_once_with(
        name=f"resolvequay:auth:blocklist:{jti}",
        value="1",
        ex=3,
        nx=True,
    )
