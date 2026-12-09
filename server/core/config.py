from functools import lru_cache
from pathlib import Path
from typing import Literal
from pydantic import Field, SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict

ENV_FILE = Path(__file__).resolve().parents[1] / ".env"


class Settings(BaseSettings):
    app_name: str = Field(..., alias="APP_NAME")
    app_version: str = Field(..., alias="APP_VERSION")
    environment: Literal["development", "production", "testing"] = Field(
        ..., alias="ENVIRONMENT"
    )
    debug: bool = Field(..., alias="DEBUG")
    api_v1_prefix: str = Field(..., alias="API_V1_PREFIX")
    frontend_url: str = Field(..., alias="FRONTEND_URL")
    database_url: str = Field(..., alias="DATABASE_URL")
    test_database_url: str = Field(..., alias="TEST_DATABASE_URL")
    jwt_algorithm: Literal["HS256"] = Field(default="HS256", alias="JWT_ALGORITHM")
    secret_key: SecretStr = Field(..., alias="SECRET_KEY")
    session_token_expire_minutes: int = Field(
        default=30, gt=0, alias="SESSION_TOKEN_EXPIRY_MINUTES"
    )
    refresh_token_expiry_days: int = Field(
        default=7, gt=0, alias="REFRESH_TOKEN_EXPIRY_DAYS"
    )
    email_token_expire_minutes: int = Field(
        default=30, gt=0, alias="EMAIL_TOKEN_EXPIRE_MINUTES"
    )
    cookie_secure: bool = Field(default=True, alias="COOKIE_SECURE")
    redis_url: str = Field(..., alias="REDIS_URL")
    absolute_session_expire_days: int = Field(
        default=30,
        ge=1,
        alias="ABSOLUTE_SESSION_EXPIRE_DAYS",
    )
    mail_username: str = Field(..., alias="MAIL_USERNAME")
    mail_password: SecretStr = Field(..., alias="MAIL_PASSWORD")
    mail_server: str = Field(default="smtp.gmail.com", alias="MAIL_SERVER")
    mail_from: str = Field(..., alias="MAIL_FROM")

    model_config = SettingsConfigDict(
        env_file=ENV_FILE, env_file_encoding="utf-8", extra="ignore"
    )

    @property
    def is_development(self) -> bool:
        return self.environment == "development"

    @property
    def is_production(self) -> bool:
        return self.environment == "production"


@lru_cache
def get_settings() -> Settings:
    return Settings()


config = get_settings()
