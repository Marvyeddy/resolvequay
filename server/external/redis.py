from redis.asyncio import Redis
from server.core.config import config as cfg

redis_client = Redis.from_url(url=cfg.redis_url, decode_responses=True)
