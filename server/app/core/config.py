from functools import lru_cache
from pathlib import Path

from pydantic import Field, SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict

ENV_NAME = Path(__file__).resolve().parents[2] / ".env"


class Settings(BaseSettings):
    app_name: str = Field(..., validation_alias="APP_NAME")
    app_version: str = Field(..., validation_alias="APP_VERSION")
    api_v1_prefix: str = Field(..., validation_alias="API_V1_PREFIX")
    debug: bool = Field(default=True, validation_alias="DEBUG")
    db_url: str = Field(..., validation_alias="DB_URL")

    access_token_expiry_minutes: int = Field(
        default=30, validation_alias="ACCESS_TOKEN_EXPIRY_MINUTES"
    )
    refresh_token_expiry_days: int = Field(
        default=2, validation_alias="REFRESH_TOKEN_EXPIRY_DAYS"
    )
    verification_email_expiry_minutes: int = Field(
        default=30, validation_alias="VERIFICATION_EMAIL_EXPIRY_MINUTES"
    )
    password_reset_expiry_minutes: int = Field(
        default=30, validation_alias="PASSWORD_RESET_EXPIRY_MINUTES"
    )
    session_expiry_days: int = Field(default=30, validation_alias="SESSION_EXPIRY_DAYS")

    jwt_secret_key: SecretStr = Field(..., validation_alias="JWT_SECRET_KEY")
    jwt_algorithm: str = Field(..., validation_alias="JWT_ALGORITHM")
    frontend_url: str = Field(..., validation_alias="FRONTEND_URL")

    model_config = SettingsConfigDict(
        env_file=ENV_NAME, env_file_encoding="utf-8", extra="ignore"
    )


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
