"""GeoLens API schemas."""

from datetime import datetime
from uuid import UUID
from pydantic import BaseModel, Field


# ── Photo schemas ──────────────────────────────────────────────

class ExifData(BaseModel):
    camera_make: str | None = None
    camera_model: str | None = None
    lens_model: str | None = None
    focal_length_mm: float | None = None
    aperture: float | None = None
    shutter_speed: str | None = None
    iso: int | None = None
    taken_at: datetime | None = None
    latitude: float | None = None
    longitude: float | None = None
    altitude_m: float | None = None


class GeoInfo(BaseModel):
    country: str | None = None
    city: str | None = None
    location_name: str | None = None
    raw: dict | None = None


class SceneAnalysis(BaseModel):
    caption: str
    tags: list[str]
    category: str  # landscape | portrait | street | architecture | food | wildlife


class GeneratedContent(BaseModel):
    caption: str
    hashtags: list[str]
    shorts_script: str | None = None


class PhotoResponse(BaseModel):
    id: UUID
    original_filename: str
    thumbnail_url: str | None = None

    # EXIF
    camera_make: str | None = None
    camera_model: str | None = None
    lens_model: str | None = None
    focal_length_mm: float | None = None
    aperture: float | None = None
    shutter_speed: str | None = None
    iso: int | None = None
    taken_at: datetime | None = None

    # Geo
    latitude: float | None = None
    longitude: float | None = None
    country: str | None = None
    city: str | None = None
    location_name: str | None = None

    # AI
    scene_caption: str | None = None
    scene_tags: list[str] | None = None
    scene_category: str | None = None
    ai_caption: str | None = None
    ai_hashtags: list[str] | None = None
    ai_shorts_script: str | None = None
    content_status: str = "pending"

    uploaded_at: datetime

    class Config:
        from_attributes = True


class PhotoUploadResponse(BaseModel):
    photo_id: UUID
    exif: ExifData
    geo: GeoInfo | None = None
    message: str = "Photo uploaded. AI processing queued."


class PhotoListResponse(BaseModel):
    photos: list[PhotoResponse]
    total: int
    page: int
    per_page: int


# ── Trip schemas ───────────────────────────────────────────────

class TripCreate(BaseModel):
    title: str = Field(..., max_length=200)
    description: str | None = None
    start_date: datetime | None = None
    end_date: datetime | None = None


class TripResponse(BaseModel):
    id: UUID
    title: str
    description: str | None = None
    photo_count: int = 0
    countries: list[str] = []
    cover_thumbnail_url: str | None = None
    start_date: datetime | None = None
    end_date: datetime | None = None
    created_at: datetime

    class Config:
        from_attributes = True


# ── Dashboard stats ────────────────────────────────────────────

class DashboardStats(BaseModel):
    total_photos: int = 0
    total_trips: int = 0
    countries_visited: int = 0
    videos_generated: int = 0
    top_camera: str | None = None
    favorite_focal_length: float | None = None
