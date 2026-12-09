from math import ceil
from time import time

from server.external.redis import redis_client


class TokenService:
    PREFIX = "resolvequay:auth:blocklist"

    async def revoke_token(self, exp: int, jti: str) -> None:
        ttl = ceil(exp + 5 - time())

        if ttl <= 0:
            return

        await redis_client.set(name=f"{self.PREFIX}:{jti}", value="1", ex=ttl)

    async def is_token_revoked(self, jti: str) -> bool:
        return bool(await redis_client.exists(f"{self.PREFIX}:{jti}"))

    async def revoke_session(self, sid: str, session_exp: int) -> None:
        ttl = ceil(session_exp + 5 - time())

        if ttl <= 0:
            return

        await redis_client.set(
            name=f"{self.PREFIX}:session:{sid}",
            value="1",
            ex=ttl,
        )

    async def is_session_revoked(self, sid: str) -> bool:
        return bool(await redis_client.exists(f"{self.PREFIX}:session:{sid}"))

    async def consume_one_time_token(self, exp: int, jti: str) -> bool:
        ttl = ceil(exp + 5 - time())

        if ttl <= 0:
            return False

        return bool(
            await redis_client.set(
                name=f"{self.PREFIX}:{jti}", value="1", ex=ttl, nx=True
            )
        )
