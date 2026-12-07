from fastapi import APIRouter
from server.api.v1.routes import health, auth

api_router = APIRouter()

api_router.include_router(health.router)
api_router.include_router(auth.router)
