from fastapi import APIRouter, status

from server.controllers.auth_controller import signup_controller
from server.external.database import SessionDep
from server.schemas.auth import SignupRequest, UserResponse

router = APIRouter(prefix="/auth", tags=["Auth"])


@router.post(
    "/signup", response_model=UserResponse, status_code=status.HTTP_201_CREATED
)
async def signup_router(data: SignupRequest, session: SessionDep) -> UserResponse:
    return await signup_controller(data, session)
