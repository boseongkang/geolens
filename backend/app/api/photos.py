"""Photo API routes — upload, process, and retrieve photos.

Full implementation with PostgreSQL, S3, and Celery task queuing.
"""

import logging
import uuid
from pathlib import Path

from fastapi import APIRouter, UploadFile, File, HTTPException, Depends, Query
from sqlalchemy import select, func, distinct
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings, Settings
from app.core.database import get_db
from app.models.photo import Photo, Trip, GeneratedVideo
from app.schemas.photo import (
    PhotoUploadResponse, PhotoResponse, PhotoListResponse,
    ExifData, GeoInfo, DashboardStats,
)
from app.services.exif_service import extract_exif
from app.services.geo_service import reverse_geocode
from app.services.storage_service import upload_file, get_presigned_url, get_content_type
from app.services.thumbnail_service import generate_thumbnail

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api/photos", tags=["photos"])


def _validate_file(file: UploadFile, settings: Settings) -> None:
    if not file.filename:
        raise HTTPException(400, "Filename is required")
    ext = Path(file.filename).suffix.lower()
    if ext not in settings.ALLOWED_EXTENSIONS:
        raise HTTPException(
            400,
            f"Unsupported file type: {ext}. "
            f"Allowed: {', '.join(settings.ALLOWED_EXTENSIONS)}",
        )


@router.post("/upload", response_model=PhotoUploadResponse)
async def upload_photo(
    file: UploadFile = File(...),
    settings: Settings = Depends(get_settings),
    db: AsyncSession = Depends(get_db),
):
    """Upload a photo → extract EXIF → geocode → save → queue AI processing."""
    _validate_file(file, settings)

    file_bytes = await file.read()
    file_size = len(file_bytes)

    if file_size > settings.MAX_UPLOAD_SIZE_MB * 1024 * 1024:
        raise HTTPException(413, f"File too large. Max: {settings.MAX_UPLOAD_SIZE_MB}MB")

    # ── Extract EXIF ──
    exif = extract_exif(file_bytes, file.filename or "")

    # ── Reverse geocode ──
    geo = None
    if exif.latitude is not None and exif.longitude is not None:
        geo = await reverse_geocode(exif.latitude, exif.longitude)

    # ── Upload original to S3 ──
    photo_id = uuid.uuid4()
    ext = Path(file.filename or "photo.jpg").suffix.lower()
    s3_key = f"photos/{photo_id}{ext}"
    content_type = get_content_type(file.filename or "photo.jpg")

    try:
        await upload_file(file_bytes, s3_key, content_type)
    except RuntimeError as e:
        logger.error(f"S3 upload failed: {e}")
        raise HTTPException(502, "Failed to store photo. Try again.")

    # ── Generate + upload medium thumbnail ──
    thumb_key = None
    thumb_bytes = generate_thumbnail(file_bytes, file.filename or "", "medium")
    if thumb_bytes:
        thumb_key = f"thumbnails/{photo_id}/medium.jpg"
        try:
            await upload_file(thumb_bytes, thumb_key, "image/jpeg")
        except RuntimeError:
            thumb_key = None

    # ── Save to database ──
    photo = Photo(
        id=photo_id,
        user_id=uuid.UUID("00000000-0000-0000-0000-000000000001"),  # TODO: auth
        original_filename=file.filename or "photo.jpg",
        s3_key=s3_key,
        s3_thumbnail_key=thumb_key,
        file_size_bytes=file_size,
        mime_type=content_type,
        exif_data=exif.model_dump(mode="json"),
        camera_make=exif.camera_make,
        camera_model=exif.camera_model,
        lens_model=exif.lens_model,
        focal_length_mm=exif.focal_length_mm,
        aperture=exif.aperture,
        shutter_speed=exif.shutter_speed,
        iso=exif.iso,
        taken_at=exif.taken_at,
        latitude=exif.latitude,
        longitude=exif.longitude,
        altitude_m=exif.altitude_m,
        country=geo.country if geo else None,
        city=geo.city if geo else None,
        location_name=geo.location_name if geo else None,
        reverse_geocode_data=geo.raw if geo else None,
        content_status="pending",
    )
    db.add(photo)
    await db.flush()

    # ── Queue AI processing ──
    try:
        from app.tasks.worker import process_photo
        process_photo.delay(str(photo_id))
    except Exception as e:
        logger.warning(f"Failed to queue task (Celery down?): {e}")

    return PhotoUploadResponse(
        photo_id=photo_id,
        exif=exif,
        geo=geo,
        message=(
            f"Photo uploaded. Camera: {exif.camera_model or 'unknown'}. "
            f"Location: {geo.location_name if geo else 'GPS not available'}. "
            f"AI processing queued."
        ),
    )


@router.post("/upload/batch")
async def upload_batch(
    files: list[UploadFile] = File(...),
    settings: Settings = Depends(get_settings),
    db: AsyncSession = Depends(get_db),
):
    """Batch upload up to 50 photos."""
    if len(files) > 50:
        raise HTTPException(400, "Maximum 50 files per batch")

    results, errors = [], []
    for file in files:
        try:
            result = await upload_photo(file=file, settings=settings, db=db)
            results.append(result)
        except HTTPException as e:
            errors.append({"filename": file.filename, "error": e.detail})

    return {"uploaded": len(results), "failed": len(errors), "results": results, "errors": errors}


@router.get("/", response_model=PhotoListResponse)
async def list_photos(
    page: int = Query(1, ge=1),
    per_page: int = Query(20, ge=1, le=100),
    trip_id: str | None = None,
    country: str | None = None,
    category: str | None = None,
    db: AsyncSession = Depends(get_db),
):
    """List photos with pagination and filters."""
    query = select(Photo).order_by(Photo.uploaded_at.desc())

    if trip_id:
        query = query.where(Photo.trip_id == trip_id)
    if country:
        query = query.where(Photo.country == country)
    if category:
        query = query.where(Photo.scene_category == category)

    count_q = select(func.count()).select_from(query.subquery())
    total = (await db.execute(count_q)).scalar() or 0

    query = query.offset((page - 1) * per_page).limit(per_page)
    result = await db.execute(query)
    photos = result.scalars().all()

    photo_responses = []
    for p in photos:
        thumb_url = None
        if p.s3_thumbnail_key:
            thumb_url = await get_presigned_url(p.s3_thumbnail_key)

        photo_responses.append(PhotoResponse(
            id=p.id,
            original_filename=p.original_filename,
            thumbnail_url=thumb_url,
            camera_make=p.camera_make,
            camera_model=p.camera_model,
            lens_model=p.lens_model,
            focal_length_mm=p.focal_length_mm,
            aperture=p.aperture,
            shutter_speed=p.shutter_speed,
            iso=p.iso,
            taken_at=p.taken_at,
            latitude=p.latitude,
            longitude=p.longitude,
            country=p.country,
            city=p.city,
            location_name=p.location_name,
            scene_caption=p.scene_caption,
            scene_tags=p.scene_tags,
            scene_category=p.scene_category,
            ai_caption=p.ai_caption,
            ai_hashtags=p.ai_hashtags,
            ai_shorts_script=p.ai_shorts_script,
            content_status=p.content_status or "pending",
            uploaded_at=p.uploaded_at,
        ))

    return PhotoListResponse(photos=photo_responses, total=total, page=page, per_page=per_page)


@router.get("/stats", response_model=DashboardStats)
async def get_dashboard_stats(db: AsyncSession = Depends(get_db)):
    """Dashboard statistics."""
    total_photos = (await db.execute(select(func.count(Photo.id)))).scalar() or 0
    total_trips = (await db.execute(select(func.count(Trip.id)))).scalar() or 0
    countries = (await db.execute(
        select(func.count(distinct(Photo.country))).where(Photo.country.isnot(None))
    )).scalar() or 0
    videos = (await db.execute(select(func.count(GeneratedVideo.id)))).scalar() or 0

    top_cam_result = (await db.execute(
        select(Photo.camera_model, func.count().label("cnt"))
        .where(Photo.camera_model.isnot(None))
        .group_by(Photo.camera_model)
        .order_by(func.count().desc())
        .limit(1)
    )).first()

    fav_focal_result = (await db.execute(
        select(Photo.focal_length_mm, func.count().label("cnt"))
        .where(Photo.focal_length_mm.isnot(None))
        .group_by(Photo.focal_length_mm)
        .order_by(func.count().desc())
        .limit(1)
    )).first()

    return DashboardStats(
        total_photos=total_photos,
        total_trips=total_trips,
        countries_visited=countries,
        videos_generated=videos,
        top_camera=top_cam_result[0] if top_cam_result else None,
        favorite_focal_length=fav_focal_result[0] if fav_focal_result else None,
    )


@router.get("/map")
async def get_map_data(
    trip_id: str | None = None,
    db: AsyncSession = Depends(get_db),
):
    """GeoJSON for Mapbox GL JS map view."""
    query = (
        select(Photo.id, Photo.latitude, Photo.longitude,
               Photo.location_name, Photo.city, Photo.country,
               Photo.scene_category, Photo.taken_at)
        .where(Photo.latitude.isnot(None), Photo.longitude.isnot(None))
    )
    if trip_id:
        query = query.where(Photo.trip_id == trip_id)

    rows = (await db.execute(query)).all()

    features = [{
        "type": "Feature",
        "geometry": {"type": "Point", "coordinates": [r.longitude, r.latitude]},
        "properties": {
            "id": str(r.id),
            "location_name": r.location_name,
            "city": r.city,
            "country": r.country,
            "category": r.scene_category,
            "taken_at": r.taken_at.isoformat() if r.taken_at else None,
        },
    } for r in rows]

    return {"type": "FeatureCollection", "features": features}


@router.get("/{photo_id}", response_model=PhotoResponse)
async def get_photo(photo_id: str, db: AsyncSession = Depends(get_db)):
    """Get single photo with all metadata and AI content."""
    photo = (await db.execute(select(Photo).where(Photo.id == photo_id))).scalar_one_or_none()
    if not photo:
        raise HTTPException(404, "Photo not found")

    thumb_url = await get_presigned_url(photo.s3_thumbnail_key) if photo.s3_thumbnail_key else None

    return PhotoResponse(
        id=photo.id,
        original_filename=photo.original_filename,
        thumbnail_url=thumb_url,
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
        country=photo.country,
        city=photo.city,
        location_name=photo.location_name,
        scene_caption=photo.scene_caption,
        scene_tags=photo.scene_tags,
        scene_category=photo.scene_category,
        ai_caption=photo.ai_caption,
        ai_hashtags=photo.ai_hashtags,
        ai_shorts_script=photo.ai_shorts_script,
        content_status=photo.content_status or "pending",
        uploaded_at=photo.uploaded_at,
    )
