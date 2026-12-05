from fastapi import Request, status
from fastapi.responses import JSONResponse


class AppException(Exception):
    status_code = status.HTTP_500_INTERNAL_SERVER_ERROR
    detail = "An unexpected error occured"

    def __init__(self) -> None:
        super().__init__(self.detail)


class EmailAlreadyExists(AppException):
    status_code = status.HTTP_409_CONFLICT
    detail = "Email address already registered"


class InvalidCredentials(AppException):
    status_code = status.HTTP_401_UNAUTHORIZED
    detail = "Invalid email or password"


class UserNotFound(AppException):
    status_code = status.HTTP_404_NOT_FOUND
    detail = "User not found"


class InvalidToken(AppException):
    status_code = status.HTTP_401_UNAUTHORIZED
    detail = "Invalid or expired token"


class AccountInactive(AppException):
    status_code = status.HTTP_403_FORBIDDEN
    detail = "Account is inactive"


class EmailNotVerified(AppException):
    status_code = status.HTTP_403_FORBIDDEN
    detail = "Email address has not been verified"


async def app_exception_handler(request: Request, exc: AppException) -> JSONResponse:

    return JSONResponse(status_code=exc.status_code, content={"detail": exc.detail})
