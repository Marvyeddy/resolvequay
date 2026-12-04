from fastapi import APIRouter, status
from server.core.config import config as cfg

router = APIRouter(prefix="/health", tags=["Health"])


@router.get("", status_code=status.HTTP_200_OK)
async def health_check():
    return {
        "status": "healthy",
        "service": cfg.app_name,
        "version": cfg.app_version,
    }
