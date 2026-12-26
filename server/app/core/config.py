from functools import lru_cache
from pathlib import Path

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict

ENV_NAME = Path(__file__).resolve().parents[2] / ".env"


class Settings(BaseSettings):
    app_name: str = Field(..., validation_alias="APP_NAME")
    app_version: str = Field(..., validation_alias="APP_VERSION")
    api_v1_prefix: str = Field(..., validation_alias="API_V1_PREFIX")
    debug: bool = Field(default=True, validation_alias="DEBUG")

    model_config = SettingsConfigDict(
        env_file=ENV_NAME, env_file_encoding="utf-8", extra="ignore"
    )


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
