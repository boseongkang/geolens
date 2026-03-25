"""Initial schema — users, trips, photos, videos.

Revision ID: 001
Revises: None
Create Date: 2026-03-24
"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision = "001"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "users",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("email", sa.String(255), unique=True, nullable=False, index=True),
        sa.Column("display_name", sa.String(100)),
        sa.Column("avatar_url", sa.String(500)),
        sa.Column("portfolio_slug", sa.String(50), unique=True, index=True),
        sa.Column("tier", sa.String(20), server_default="free"),
        sa.Column("created_at", sa.DateTime, server_default=sa.func.now()),
    )

    op.create_table(
        "photos",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("user_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("users.id"), nullable=False),
        sa.Column("trip_id", postgresql.UUID(as_uuid=True), nullable=True),
        # File info
        sa.Column("original_filename", sa.String(500), nullable=False),
        sa.Column("s3_key", sa.String(500), nullable=False, unique=True),
        sa.Column("s3_thumbnail_key", sa.String(500)),
        sa.Column("file_size_bytes", sa.Integer),
        sa.Column("mime_type", sa.String(50)),
        # EXIF
        sa.Column("exif_data", postgresql.JSON),
        sa.Column("camera_make", sa.String(100)),
        sa.Column("camera_model", sa.String(100)),
        sa.Column("lens_model", sa.String(200)),
        sa.Column("focal_length_mm", sa.Float),
        sa.Column("aperture", sa.Float),
        sa.Column("shutter_speed", sa.String(30)),
        sa.Column("iso", sa.Integer),
        sa.Column("taken_at", sa.DateTime),
        # Geo
        sa.Column("latitude", sa.Float, index=True),
        sa.Column("longitude", sa.Float, index=True),
        sa.Column("altitude_m", sa.Float),
        sa.Column("country", sa.String(100)),
        sa.Column("city", sa.String(200)),
        sa.Column("location_name", sa.String(500)),
        sa.Column("reverse_geocode_data", postgresql.JSON),
        # AI
        sa.Column("scene_caption", sa.Text),
        sa.Column("scene_tags", postgresql.JSON),
        sa.Column("scene_category", sa.String(50)),
        sa.Column("embedding_id", sa.String(100)),
        sa.Column("ai_caption", sa.Text),
        sa.Column("ai_hashtags", postgresql.JSON),
        sa.Column("ai_shorts_script", sa.Text),
        sa.Column("content_status", sa.String(20), server_default="pending"),
        # Timestamps
        sa.Column("uploaded_at", sa.DateTime, server_default=sa.func.now()),
        sa.Column("processed_at", sa.DateTime),
    )

    op.create_table(
        "trips",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("user_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("users.id"), nullable=False),
        sa.Column("title", sa.String(200), nullable=False),
        sa.Column("description", sa.Text),
        sa.Column("cover_photo_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("photos.id")),
        sa.Column("start_date", sa.DateTime),
        sa.Column("end_date", sa.DateTime),
        sa.Column("created_at", sa.DateTime, server_default=sa.func.now()),
    )

    # Add trip FK to photos (deferred because trips references photos)
    op.create_foreign_key("fk_photos_trip_id", "photos", "trips", ["trip_id"], ["id"])

    op.create_table(
        "generated_videos",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("photo_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("photos.id"), nullable=False),
        sa.Column("s3_key", sa.String(500), nullable=False),
        sa.Column("video_type", sa.String(30)),
        sa.Column("duration_seconds", sa.Float),
        sa.Column("resolution", sa.String(20)),
        sa.Column("status", sa.String(20), server_default="pending"),
        sa.Column("created_at", sa.DateTime, server_default=sa.func.now()),
    )

    # Seed a default dev user
    op.execute(
        "INSERT INTO users (id, email, display_name, portfolio_slug) "
        "VALUES ('00000000-0000-0000-0000-000000000001', "
        "'dev@geolens.app', 'Dev User', 'dev')"
    )


def downgrade() -> None:
    op.drop_table("generated_videos")
    op.drop_constraint("fk_photos_trip_id", "photos", type_="foreignkey")
    op.drop_table("trips")
    op.drop_table("photos")
    op.drop_table("users")
