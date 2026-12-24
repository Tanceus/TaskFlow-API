from functools import lru_cache
from typing import Literal

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

INSECURE_JWT_SECRETS = frozenset(
    {
        "change-me",
        "changeme",
        "change-me-to-a-long-random-string",
        "dev-only-taskflow-jwt-secret-change-me",
    }
)


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_name: str = "TaskFlow API"
    environment: Literal["development", "test", "production"] = "development"
    database_url: str = "postgresql+psycopg2://taskflow:taskflow@localhost:5432/taskflow"
    redis_url: str = "redis://localhost:6379/0"
    jwt_secret: str = "change-me-to-a-long-random-string"
    jwt_algorithm: str = "HS256"
    access_token_expire_minutes: int = Field(default=60, ge=1)
    cache_ttl_seconds: int = Field(default=60, ge=1)
    rate_limit_enabled: bool = True
    rate_limit_requests: int = Field(default=100, ge=1)
    rate_limit_window_seconds: int = Field(default=60, ge=1)
    auth_rate_limit_requests: int = Field(default=10, ge=1)
    auth_rate_limit_window_seconds: int = Field(default=60, ge=1)
    cors_origins: str = "http://localhost:5173,http://127.0.0.1:5173"

    @field_validator("environment", mode="before")
    @classmethod
    def normalize_environment(cls, value: object) -> object:
        return value.strip().lower() if isinstance(value, str) else value


def assert_runtime_safety(settings: Settings) -> None:
    """Refuse to boot production with a placeholder or short signing secret."""
    if settings.jwt_algorithm != "HS256":
        raise RuntimeError("Only HS256 JWT tokens are supported")
    if settings.environment != "production":
        return
    secret = settings.jwt_secret
    if secret in INSECURE_JWT_SECRETS or len(secret) < 32:
        raise RuntimeError("Refusing to start in production with a weak JWT_SECRET")


@lru_cache
def get_settings() -> Settings:
    return Settings()
