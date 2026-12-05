import sys
import asyncio
from fastapi import FastAPI
from server.api.v1.router import api_router
from server.core.config import config as cfg
from server.core.logger import get_app_logger

logger = get_app_logger(__name__)

if sys.platform == "win32":
    asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())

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
)

logger.info("ResolveQuay application initialized")

app.include_router(api_router, prefix=f"{cfg.api_v1_prefix}")


@app.get("/")
async def root():
    return {"message": f"{cfg.app_name} API is running"}
