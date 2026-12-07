from fastapi import APIRouter, Response, status

from server.controllers.auth_controller import signin_controller, signup_controller
from server.external.database import SessionDep
from server.schemas.auth import LoginRequest, SignupRequest, UserResponse

router = APIRouter(prefix="/auth", tags=["Auth"])


@router.post(
    "/signup", response_model=UserResponse, status_code=status.HTTP_201_CREATED
)
async def signup_router(data: SignupRequest, session: SessionDep) -> UserResponse:
    return await signup_controller(data, session)


@router.post("/signin", response_model=UserResponse, status_code=status.HTTP_200_OK)
async def signin_router(
    data: LoginRequest, session: SessionDep, response: Response
) -> UserResponse:
    return await signin_controller(data, session, response)
