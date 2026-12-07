from fastapi import APIRouter, status

from server.core.dependencies import CurrentUserDep
from server.schemas.auth import UserResponse

router = APIRouter(prefix="/users", tags=["Users"])


@router.get("/me", response_model=UserResponse, status_code=status.HTTP_200_OK)
async def get_me(user: CurrentUserDep) -> UserResponse:
    return UserResponse.model_validate(user)
