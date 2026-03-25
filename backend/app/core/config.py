"""GeoLens configuration — loads from .env file."""

from pydantic_settings import BaseSettings
from functools import lru_cache


class Settings(BaseSettings):
    # App
    APP_NAME: str = "GeoLens"
    APP_VERSION: str = "0.1.0"
    DEBUG: bool = True

    # Database
    DATABASE_URL: str = "postgresql+asyncpg://postgres:postgres@localhost:5432/geolens"

    # Storage (S3-compatible — works with Cloudflare R2 too)
    S3_BUCKET: str = "geolens-photos"
    S3_REGION: str = "us-west-2"
    S3_ACCESS_KEY: str = ""
    S3_SECRET_KEY: str = ""
    S3_ENDPOINT_URL: str | None = None  # Set for R2/MinIO

    # AI Services
    ANTHROPIC_API_KEY: str = ""
    CLAUDE_MODEL: str = "claude-sonnet-4-20250514"

    # Redis (job queue + cache)
    REDIS_URL: str = "redis://localhost:6379/0"

    # Geocoding
    GEOCODING_PROVIDER: str = "nominatim"  # or "google"
    GOOGLE_MAPS_API_KEY: str = ""

    # Pinecone (image embeddings)
    PINECONE_API_KEY: str = ""
    PINECONE_INDEX: str = "geolens-photos"

    # Upload limits
    MAX_UPLOAD_SIZE_MB: int = 100
    ALLOWED_EXTENSIONS: list[str] = [
        ".jpg", ".jpeg", ".png", ".tiff", ".tif",
        ".cr2", ".cr3", ".nef", ".arw", ".dng",  # RAW formats
    ]

    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"


@lru_cache()
def get_settings() -> Settings:
    return Settings()
