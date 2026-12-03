"""Application configuration loaded from environment variables / .env."""

from functools import lru_cache
from pathlib import Path

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict

ROOT_DIR = Path(__file__).resolve().parents[3]


class Settings(BaseSettings):
    app_name: str = "ECO-LOOP"
    environment: str = "development"
    api_prefix: str = "/api/v1"
    secret_key: str = "development-only-change-me"
    access_token_minutes: int = Field(default=60, ge=5, le=1440)
    database_url: str = "sqlite:///./ecoloop.db"
    cors_origins: str = "http://localhost:5174,http://127.0.0.1:5174"
    upload_dir: str = "backend/uploads"
    max_upload_mb: int = Field(default=8, ge=1, le=50)
    osrm_base_url: str = "https://router.project-osrm.org"
    route_timeout_seconds: float = Field(default=8.0, gt=0, le=60)
    model_version: str = "trashnet-classifier:prithivMLmods/Trash-Net"
    waste_classifier_model: str = "prithivMLmods/Trash-Net"
    model_config = SettingsConfigDict(
        env_file=str(ROOT_DIR / ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    @property
    def cors_origin_list(self) -> list[str]:
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]

    @property
    def upload_path(self) -> Path:
        path = Path(self.upload_dir)
        return path if path.is_absolute() else ROOT_DIR / path


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
