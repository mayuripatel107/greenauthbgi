from functools import lru_cache
from typing import List

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    PROJECT_NAME: str = "GreenAuth API"
    API_V1_PREFIX: str = "/api/v1"
    DEBUG: bool = False

    SECRET_KEY: str = Field(
        default="development-secret-key-must-be-overridden-in-production-min-32",
        min_length=32,
    )

    SUPABASE_URL: str = ""
    SUPABASE_ANON_KEY: str = ""
    SUPABASE_SERVICE_ROLE_KEY: str = ""
    SUPABASE_JWT_SECRET: str = Field(
        default="",
        description="Project JWT secret (Settings → API → JWT Secret). Required to validate Supabase access tokens.",
    )

    DATABASE_URL: str = Field(
        default="postgresql+asyncpg://postgres:postgres@localhost:5432/greenauth",
        description="Async PostgreSQL URL, e.g. postgresql+asyncpg://user:pass@host:5432/db",
    )

    CORS_ORIGINS: List[str] = ["http://localhost:3000", "http://127.0.0.1:3000"]

    FRONTEND_URL: str = "http://localhost:3000"
    ALLOWED_REDIRECT_ORIGINS: List[str] = Field(
        default_factory=list,
        description="Optional allowlist for ?redirect_to= (magic links / OAuth). Empty = only FRONTEND_URL.",
    )

    JWT_AUDIENCE: str = "authenticated"
    JWT_AUTH_MIDDLEWARE_ENABLED: bool = True
    JWT_AUTH_REQUIRE_SUB: bool = True
    ACCESS_TOKEN_COOKIE_NAME: str = "access_token"
    REFRESH_TOKEN_COOKIE_NAME: str = "refresh_token"
    COOKIE_PATH: str = ""
    COOKIE_SECURE: bool = False
    COOKIE_SAMESITE: str = "lax"
    COOKIE_DOMAIN: str | None = None
    ACCESS_COOKIE_MAX_AGE: int = 3600
    REFRESH_COOKIE_MAX_AGE: int = 60 * 60 * 24 * 30

    @field_validator("CORS_ORIGINS", "ALLOWED_REDIRECT_ORIGINS", mode="before")
    @classmethod
    def split_csv(cls, v):
        if isinstance(v, str):
            return [o.strip() for o in v.split(",") if o.strip()]
        return v

    @field_validator("COOKIE_SAMESITE", mode="before")
    @classmethod
    def lower_samesite(cls, v: str) -> str:
        if isinstance(v, str):
            return v.lower()
        return v

    def cookie_path_resolved(self) -> str:
        if self.COOKIE_PATH:
            return self.COOKIE_PATH
        return self.API_V1_PREFIX.rstrip("/") or "/"

    def redirect_allowlist(self) -> List[str]:
        if self.ALLOWED_REDIRECT_ORIGINS:
            return list(self.ALLOWED_REDIRECT_ORIGINS)
        if self.FRONTEND_URL:
            return [self.FRONTEND_URL.rstrip("/")]
        return []


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
