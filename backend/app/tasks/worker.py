"""Celery tasks — async photo processing pipeline.

When a photo is uploaded, the API returns immediately and queues
this pipeline to run in the background:

  1. Generate thumbnails (small, medium, large)
  2. Upload thumbnails to S3
  3. Run BLIP-2 scene analysis
  4. Generate AI content via Claude (captions, hashtags, script)
  5. Update database with results
  6. (Optional) Generate YouTube Shorts video

Usage:
    celery -A app.tasks.worker worker --loglevel=info --concurrency=2
"""

import asyncio
import logging
from datetime import datetime

from celery import Celery
from sqlalchemy import select, update

from app.core.config import get_settings

logger = logging.getLogger(__name__)
settings = get_settings()

celery_app = Celery(
    "geolens",
    broker=settings.REDIS_URL,
    backend=settings.REDIS_URL,
)

celery_app.conf.update(
    task_serializer="json",
    result_serializer="json",
    accept_content=["json"],
    timezone="UTC",
    task_track_started=True,
    task_acks_late=True,
    worker_prefetch_multiplier=1,  # One task at a time per worker (GPU bound)
    task_soft_time_limit=300,      # 5 min soft limit
    task_time_limit=600,           # 10 min hard limit
)


def _run_async(coro):
    """Run async function in sync Celery context."""
    loop = asyncio.new_event_loop()
    try:
        return loop.run_until_complete(coro)
    finally:
        loop.close()


@celery_app.task(bind=True, name="process_photo", max_retries=3)
def process_photo(self, photo_id: str):
    """Full photo processing pipeline.

    This is the main background task queued after photo upload.
    Runs all AI analysis + content generation steps.
    """
    logger.info(f"[{photo_id}] Starting photo processing pipeline")

    try:
        _run_async(_process_photo_async(photo_id))
        logger.info(f"[{photo_id}] Pipeline completed successfully")
    except Exception as exc:
        logger.error(f"[{photo_id}] Pipeline failed: {exc}")
        raise self.retry(exc=exc, countdown=30 * (self.request.retries + 1))


async def _process_photo_async(photo_id: str):
    """Async implementation of the processing pipeline."""
    from app.core.database import async_session
    from app.models.photo import Photo, ContentStatus
    from app.services.thumbnail_service import generate_all_thumbnails
    from app.services.storage_service import upload_file
    from app.services.scene_service import analyze_scene
    from app.services.content_service import generate_content
    from app.services.geo_service import reverse_geocode
    from app.schemas.photo import ExifData, GeoInfo

    async with async_session() as db:
        # Fetch photo record
        result = await db.execute(
            select(Photo).where(Photo.id == photo_id)
        )
        photo = result.scalar_one_or_none()
        if not photo:
            raise ValueError(f"Photo {photo_id} not found")

        # Mark as processing
        photo.content_status = ContentStatus.PROCESSING
        await db.commit()

        try:
            # ── Step 1: Download original from S3 ──
            import boto3
            s3 = boto3.client("s3")
            settings = get_settings()
            obj = s3.get_object(Bucket=settings.S3_BUCKET, Key=photo.s3_key)
            file_bytes = obj["Body"].read()

            # ── Step 2: Generate + upload thumbnails ──
            thumbs = generate_all_thumbnails(file_bytes, photo.original_filename)
            for size_name, thumb_bytes in thumbs.items():
                thumb_key = f"thumbnails/{photo_id}/{size_name}.jpg"
                await upload_file(thumb_bytes, thumb_key, "image/jpeg")
                if size_name == "medium":
                    photo.s3_thumbnail_key = thumb_key

            # ── Step 3: Reverse geocode (if not already done) ──
            geo = None
            if photo.latitude and photo.longitude and not photo.country:
                geo = await reverse_geocode(photo.latitude, photo.longitude)
                photo.country = geo.country
                photo.city = geo.city
                photo.location_name = geo.location_name
                photo.reverse_geocode_data = geo.raw

            # ── Step 4: Scene analysis (BLIP-2) ──
            scene = await analyze_scene(file_bytes)
            photo.scene_caption = scene.caption
            photo.scene_tags = scene.tags
            photo.scene_category = scene.category

            # ── Step 5: AI content generation (Claude) ──
            exif_data = ExifData(
                camera_make=photo.camera_make,
                camera_model=photo.camera_model,
                lens_model=photo.lens_model,
                focal_length_mm=photo.focal_length_mm,
                aperture=photo.aperture,
                shutter_speed=photo.shutter_speed,
                iso=photo.iso,
                taken_at=photo.taken_at,
                latitude=photo.latitude,
                longitude=photo.longitude,
            )
            geo_info = GeoInfo(
                country=photo.country,
                city=photo.city,
                location_name=photo.location_name,
            ) if photo.country else geo

            content = await generate_content(
                exif=exif_data,
                geo=geo_info,
                scene=scene,
            )
            photo.ai_caption = content.caption
            photo.ai_hashtags = content.hashtags
            photo.ai_shorts_script = content.shorts_script

            # ── Done ──
            photo.content_status = ContentStatus.COMPLETED
            photo.processed_at = datetime.utcnow()
            await db.commit()

            logger.info(
                f"[{photo_id}] Processed: "
                f"scene={scene.category}, "
                f"location={photo.city or 'unknown'}, "
                f"caption_len={len(content.caption)}"
            )

        except Exception as e:
            photo.content_status = ContentStatus.FAILED
            await db.commit()
            raise


@celery_app.task(name="generate_video")
def generate_video(photo_id: str):
    """Generate YouTube Shorts video for a processed photo.

    Queued separately from the main pipeline — runs after content
    generation is complete. More resource-intensive (FFmpeg).
    """
    logger.info(f"[{photo_id}] Starting video generation")
    _run_async(_generate_video_async(photo_id))


async def _generate_video_async(photo_id: str):
    """Async video generation."""
    from app.core.database import async_session
    from app.models.photo import Photo, GeneratedVideo, ContentStatus
    from app.services.video_service import generate_shorts_video
    from app.services.storage_service import upload_file

    async with async_session() as db:
        result = await db.execute(
            select(Photo).where(Photo.id == photo_id)
        )
        photo = result.scalar_one_or_none()
        if not photo or not photo.ai_caption:
            return

        # Download original
        import boto3
        s3 = boto3.client("s3")
        settings = get_settings()
        obj = s3.get_object(Bucket=settings.S3_BUCKET, Key=photo.s3_key)
        file_bytes = obj["Body"].read()

        # Location text for overlay
        location = ", ".join(
            filter(None, [photo.city, photo.country])
        ) or None

        # Generate video
        video_bytes = await generate_shorts_video(
            image_bytes=file_bytes,
            caption=photo.ai_caption[:80],
            location_text=location,
            duration=20,
        )

        if not video_bytes:
            logger.error(f"[{photo_id}] Video generation returned None")
            return

        # Upload to S3
        video_key = f"videos/{photo_id}/shorts.mp4"
        await upload_file(video_bytes, video_key, "video/mp4")

        # Save record
        video = GeneratedVideo(
            photo_id=photo.id,
            s3_key=video_key,
            video_type="shorts",
            duration_seconds=20,
            resolution="1080x1920",
            status=ContentStatus.COMPLETED,
        )
        db.add(video)
        await db.commit()

        logger.info(f"[{photo_id}] Shorts video generated: {video_key}")
