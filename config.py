"""Application configuration for Originar."""

from functools import lru_cache
import os
from pathlib import Path
import tempfile
from typing import Literal

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


BASE_DIR = Path(__file__).resolve().parent


def _default_sqlite_url() -> str:
    target_dir = BASE_DIR if os.access(BASE_DIR, os.W_OK) else Path(tempfile.gettempdir())
    return f"sqlite:///{(target_dir / 'originar.db').as_posix()}"


class Settings(BaseSettings):
    """Typed runtime settings loaded from environment variables and .env."""

    model_config = SettingsConfigDict(
        env_file=str(BASE_DIR / ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    # Brand & application identity
    app_name: str = Field(default="Originar", alias="APP_NAME")
    app_descriptor: str = "Academic Similarity & Integrity Studio"
    app_tagline: str = "Origin. Observe. Outcome."
    app_version: str = "0.1.0"
    methodology_version: str = "1.0.0"

    app_env: Literal["development", "staging", "production"] = Field(
        default="development", alias="APP_ENV"
    )
    app_secret_key: str = Field(
        default="dev-insecure-change-in-production", alias="APP_SECRET_KEY"
    )

    # Database
    database_url: str = Field(
        default_factory=_default_sqlite_url,
        alias="DATABASE_URL",
    )

    # Scholarly & Web Discovery APIs
    openalex_api_key: str = Field(default="", alias="OPENALEX_API_KEY")
    openalex_mailto: str = Field(default="", alias="OPENALEX_MAILTO")
    semantic_scholar_api_key: str = Field(default="", alias="SEMANTIC_SCHOLAR_API_KEY")
    brave_search_api_key: str = Field(default="", alias="BRAVE_SEARCH_API_KEY")

    # Google OAuth (optional)
    google_client_id: str = Field(default="", alias="GOOGLE_CLIENT_ID")
    google_client_secret: str = Field(default="", alias="GOOGLE_CLIENT_SECRET")
    google_redirect_uri: str = Field(
        default="http://localhost:8501", alias="GOOGLE_REDIRECT_URI"
    )

    # Limits & Feature Flags
    max_upload_mb: int = Field(default=20, ge=1, le=100, alias="MAX_UPLOAD_MB")
    max_document_words: int = Field(default=30000, ge=100, alias="MAX_DOCUMENT_WORDS")

    enable_semantic: bool = Field(default=True, alias="ENABLE_SEMANTIC")
    enable_ocr: bool = Field(default=False, alias="ENABLE_OCR")
    enable_ai_explanations: bool = Field(default=False, alias="ENABLE_AI_EXPLANATIONS")

    # Retention & Query Caps
    temp_file_retention_hours: int = Field(
        default=2, ge=1, alias="TEMP_FILE_RETENTION_HOURS"
    )
    default_project_retention_days: int = Field(
        default=30, ge=1, alias="DEFAULT_PROJECT_RETENTION_DAYS"
    )
    max_queries_per_document: int = Field(
        default=100, ge=1, alias="MAX_QUERIES_PER_DOCUMENT"
    )
    max_sources_per_query: int = Field(
        default=5, ge=1, le=25, alias="MAX_SOURCES_PER_QUERY"
    )

    log_level: str = Field(default="INFO", alias="LOG_LEVEL")

    # Storage Paths
    storage_dir: Path = BASE_DIR / "storage"
    temp_storage_dir: Path = BASE_DIR / "storage" / "temporary"
    reports_storage_dir: Path = BASE_DIR / "storage" / "reports"
    assets_dir: Path = BASE_DIR / "assets"

    @property
    def google_oauth_configured(self) -> bool:
        """Return True when Google OAuth client credentials are present."""
        return bool(self.google_client_id.strip() and self.google_client_secret.strip())

    def ensure_directories(self) -> None:
        """Create required local storage directories if missing."""
        self.storage_dir.mkdir(parents=True, exist_ok=True)
        self.temp_storage_dir.mkdir(parents=True, exist_ok=True)
        self.reports_storage_dir.mkdir(parents=True, exist_ok=True)


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Return cached application settings instance, syncing Streamlit secrets if present."""
    try:
        import streamlit as st

        for key in (
            "APP_ENV",
            "APP_SECRET_KEY",
            "DATABASE_URL",
            "OPENALEX_API_KEY",
            "OPENALEX_MAILTO",
            "SEMANTIC_SCHOLAR_API_KEY",
            "BRAVE_SEARCH_API_KEY",
            "GOOGLE_CLIENT_ID",
            "GOOGLE_CLIENT_SECRET",
            "GOOGLE_REDIRECT_URI",
        ):
            if key not in os.environ and key in st.secrets:
                os.environ[key] = str(st.secrets[key])
    except Exception:
        pass

    settings = Settings()
    settings.ensure_directories()
    return settings
