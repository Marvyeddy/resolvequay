from fastapi import APIRouter, Response, status

from app.db.session import SessionDep
from app.modules.auth.controllers import signin_controller, signup_controller
from app.modules.auth.schemas import (
    AuthResponse,
    SigninRequest,
    SignUpRequest,
    UserResponse,
)

auth_router = APIRouter(prefix="/auth", tags=["Authentication"])


@auth_router.post(
    "/signup", status_code=status.HTTP_201_CREATED, response_model=UserResponse
)
async def signup_router(data: SignUpRequest, session: SessionDep) -> UserResponse:
    return await signup_controller(data, session)


@auth_router.post(
    "/signin", status_code=status.HTTP_200_OK, response_model=AuthResponse
)
async def signin_router(
    data: SigninRequest, session: SessionDep, response: Response
) -> AuthResponse:
    user = await signin_controller(data, session, response)

    return AuthResponse(user=user, message="Signed in successfully")
