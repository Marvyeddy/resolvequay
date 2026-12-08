from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager
import sys
import asyncio
from fastapi import FastAPI
from sqlalchemy import text
from server.api.v1.router import api_router
from server.core.config import config as cfg
from server.core.logger import get_app_logger
from server.external.database import async_engine
from server.core.exceptions import AppException, app_exception_handler
from server.external.redis import redis_client

logger = get_app_logger(__name__)

if sys.platform == "win32":
    asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator[None, None]:
    try:
        async with async_engine.connect() as connection:
            await connection.execute(text("SELECT 1"))

        logger.info("PSQL connection established")
        await redis_client.ping()
        logger.info("Redis connection established")

        yield
    finally:
        await async_engine.dispose()
        await redis_client.aclose()
        logger.info("Application connections closed")


app = FastAPI(
    title=cfg.app_name,
    description="AI-powered support and incident resolution platform",
    version=cfg.app_version,
    docs_url=(None if cfg.is_production else f"{cfg.api_v1_prefix}/docs"),
    redoc_url=(None if cfg.is_production else f"{cfg.api_v1_prefix}/redoc"),
    openapi_url=(None if cfg.is_production else f"{cfg.api_v1_prefix}/openapi.json"),
    license_info={
        "name": "Apache 2.0",
        "url": (
            "https://www.apache.org/licenses/LICENSE-2.0.html"
            if cfg.is_production
            else None
        ),
    },
    lifespan=lifespan,
)

app.add_exception_handler(AppException, app_exception_handler)

app.include_router(api_router, prefix=f"{cfg.api_v1_prefix}")


@app.get("/")
async def root():
    return {"message": f"{cfg.app_name} API is running"}
