"""GeoLens database models."""

import uuid
from datetime import datetime

from sqlalchemy import (
    Column, String, Float, Integer, DateTime, Text, Boolean,
    ForeignKey, JSON,
)
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import DeclarativeBase, relationship


class Base(DeclarativeBase):
    pass


class User(Base):
    __tablename__ = "users"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    email = Column(String(255), unique=True, nullable=False, index=True)
    display_name = Column(String(100))
    avatar_url = Column(String(500))
    portfolio_slug = Column(String(50), unique=True, index=True)
    tier = Column(String(20), default="free")
    created_at = Column(DateTime, default=datetime.utcnow)

    photos = relationship("Photo", back_populates="user", cascade="all, delete-orphan")
    trips = relationship("Trip", back_populates="user", cascade="all, delete-orphan")


class Trip(Base):
    __tablename__ = "trips"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False)
    title = Column(String(200), nullable=False)
    description = Column(Text)
    cover_photo_id = Column(UUID(as_uuid=True), ForeignKey("photos.id"), nullable=True)
    start_date = Column(DateTime)
    end_date = Column(DateTime)
    created_at = Column(DateTime, default=datetime.utcnow)

    user = relationship("User", back_populates="trips")
    photos = relationship("Photo", back_populates="trip", foreign_keys="Photo.trip_id")


class Photo(Base):
    __tablename__ = "photos"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False)
    trip_id = Column(UUID(as_uuid=True), ForeignKey("trips.id"), nullable=True)

    original_filename = Column(String(500), nullable=False)
    s3_key = Column(String(500), nullable=False, unique=True)
    s3_thumbnail_key = Column(String(500))
    file_size_bytes = Column(Integer)
    mime_type = Column(String(50))

    exif_data = Column(JSON)
    camera_make = Column(String(100))
    camera_model = Column(String(100))
    lens_model = Column(String(200))
    focal_length_mm = Column(Float)
    aperture = Column(Float)
    shutter_speed = Column(String(30))
    iso = Column(Integer)
    taken_at = Column(DateTime)

    latitude = Column(Float, index=True)
    longitude = Column(Float, index=True)
    altitude_m = Column(Float)
    country = Column(String(100))
    city = Column(String(200))
    location_name = Column(String(500))
    reverse_geocode_data = Column(JSON)

    scene_caption = Column(Text)
    scene_tags = Column(JSON)
    scene_category = Column(String(50))
    embedding_id = Column(String(100))

    ai_caption = Column(Text)
    ai_hashtags = Column(JSON)
    ai_shorts_script = Column(Text)
    content_status = Column(String(20), default="pending")

    uploaded_at = Column(DateTime, default=datetime.utcnow)
    processed_at = Column(DateTime)

    user = relationship("User", back_populates="photos")
    trip = relationship("Trip", back_populates="photos", foreign_keys=[trip_id])
    generated_videos = relationship(
        "GeneratedVideo", back_populates="photo", cascade="all, delete-orphan"
    )


class GeneratedVideo(Base):
    __tablename__ = "generated_videos"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    photo_id = Column(UUID(as_uuid=True), ForeignKey("photos.id"), nullable=False)
    s3_key = Column(String(500), nullable=False)
    video_type = Column(String(30))
    duration_seconds = Column(Float)
    resolution = Column(String(20))
    status = Column(String(20), default="pending")
    created_at = Column(DateTime, default=datetime.utcnow)

    photo = relationship("Photo", back_populates="generated_videos")
