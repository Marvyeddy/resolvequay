from typing import Annotated
from fastapi import APIRouter, Cookie, Response, status

from server.controllers.auth_controller import (
    logout_controller,
    refresh_controller,
    signin_controller,
    signup_controller,
)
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


@router.post("/logout", status_code=status.HTTP_204_NO_CONTENT)
async def logout_router(
    response: Response,
    session_token: Annotated[str | None, Cookie(alias="session-token")] = None,
    refresh_token: Annotated[str | None, Cookie(alias="refresh-token")] = None,
):
    return await logout_controller(response, session_token, refresh_token)


@router.post("/refresh", response_model=UserResponse, status_code=status.HTTP_200_OK)
async def refresh_router(
    response: Response,
    session: SessionDep,
    refresh_token: Annotated[str | None, Cookie(alias="refresh-token")] = None,
):
    return await refresh_controller(
        refresh_token=refresh_token, response=response, session=session
    )
