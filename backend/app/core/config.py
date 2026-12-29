"""Core configuration settings loaded from environment variables."""

from functools import lru_cache
import json
from pathlib import Path
from typing import List, Union

from pydantic import Field, field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


BASE_DIR = Path(__file__).resolve().parents[2]


class Settings(BaseSettings):
    """Application settings with strict environment-based configuration."""

    APP_NAME: str = "V Nalini Vidyalaya School CMS API"
    APP_ENV: str = "development"
    DEBUG: bool = False
    API_V1_PREFIX: str = "/api/v1"

    DATABASE_URL: str

    # PostgreSQL connection pooling & safety timeouts (tuned for concurrent read bursts)
    DB_POOL_SIZE: int = Field(default=20, ge=1, le=200)
    DB_MAX_OVERFLOW: int = Field(default=30, ge=0, le=200)
    DB_POOL_TIMEOUT_SECONDS: int = Field(default=30, ge=1, le=120)
    DB_POOL_RECYCLE_SECONDS: int = Field(default=1800, ge=60, le=86400)
    DB_STATEMENT_TIMEOUT_MS: int = Field(default=10000, ge=1000, le=120000)

    JWT_SECRET_KEY: str
    JWT_ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = Field(default=120, ge=5, le=1440)

    # Brute-force protection on admin login (per-process sliding window)
    LOGIN_RATE_LIMIT_MAX_ATTEMPTS: int = Field(default=10, ge=1, le=1000)
    LOGIN_RATE_LIMIT_WINDOW_SECONDS: int = Field(default=300, ge=10, le=3600)
    # Only trust X-Forwarded-For when direct peer IP matches this list (empty = never trust)
    TRUSTED_PROXY_IPS: Union[List[str], str] = []

    STORAGE_PROVIDER: str = "local"
    UPLOAD_DIR: str = "uploads"
    MAX_IMAGE_SIZE_MB: int = Field(default=5, ge=1, le=50)
    MAX_PDF_SIZE_MB: int = Field(default=15, ge=1, le=100)
    UPLOAD_READ_CHUNK_BYTES: int = Field(default=1024 * 1024, ge=65536, le=4 * 1024 * 1024)
    MEDIA_CACHE_MAX_AGE_SECONDS: int = Field(default=86400, ge=0, le=31536000)
    # Optional Nginx internal redirect prefix (e.g. '/_protected_uploads') when offloading via X-Accel-Redirect
    MEDIA_PROXY_ACCEL_PREFIX: str = ""
    # Short-lived in-memory micro-cache for public read-only notice APIs (0 disables caching)
    PUBLIC_NOTICE_CACHE_TTL_SECONDS: int = Field(default=5, ge=0, le=300)

    DISPLAY_TIMEZONE: str = "Asia/Kolkata"
    EXPIRY_CHECK_INTERVAL_SECONDS: int = Field(default=60, ge=5, le=3600)
    ENABLE_EXPIRY_SCHEDULER: bool = True
    ENABLE_SECURITY_HEADERS: bool = True

    CORS_ORIGINS: Union[List[str], str] = ["http://localhost:5173", "http://127.0.0.1:5173"]

    model_config = SettingsConfigDict(
        env_file=str(BASE_DIR / ".env"),
        env_file_encoding="utf-8",
        case_sensitive=True,
        extra="ignore",
    )

    @field_validator("CORS_ORIGINS", "TRUSTED_PROXY_IPS", mode="before")
    @classmethod
    def parse_str_list(cls, value: Union[List[str], str]) -> List[str]:
        if isinstance(value, str):
            stripped = value.strip()
            if not stripped:
                return []
            if stripped.startswith("["):
                try:
                    parsed = json.loads(stripped)
                except json.JSONDecodeError as exc:
                    raise ValueError("List setting must be a valid JSON list or comma-separated values") from exc
                if not isinstance(parsed, list):
                    raise ValueError("JSON list setting must be a list of strings")
                return [str(item).strip() for item in parsed if str(item).strip()]
            return [item.strip() for item in stripped.split(",") if item.strip()]
        return value

    @field_validator("STORAGE_PROVIDER", mode="after")
    @classmethod
    def validate_storage_provider(cls, value: str) -> str:
        normalized = value.strip().lower()
        if normalized not in {"local", "cloudinary"}:
            raise ValueError(
                f"Unsupported STORAGE_PROVIDER '{value}'. Allowed values: 'local', 'cloudinary'."
            )
        return normalized

    @model_validator(mode="after")
    def validate_production_settings(self) -> "Settings":
        if self.APP_ENV.strip().lower() == "production":
            if self.DEBUG:
                raise ValueError("DEBUG must be false when APP_ENV=production")
            secret = self.JWT_SECRET_KEY.strip()
            if len(secret) < 32 or "change-this" in secret.lower():
                raise ValueError(
                    "JWT_SECRET_KEY must be at least 32 characters and not a placeholder in production"
                )
            if isinstance(self.CORS_ORIGINS, list) and "*" in self.CORS_ORIGINS:
                raise ValueError("CORS_ORIGINS must not contain '*' when credentials are enabled in production")
        return self

    @property
    def upload_path(self) -> Path:
        path = Path(self.UPLOAD_DIR)
        if not path.is_absolute():
            path = BASE_DIR / path
        return path.resolve()


@lru_cache()
def get_settings() -> Settings:
    """Return cached settings instance."""
    return Settings()
