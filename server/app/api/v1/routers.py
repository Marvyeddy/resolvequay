from fastapi import APIRouter

from app.modules.auth.routers import auth_router

api_router = APIRouter()

api_router.include_router(auth_router)
