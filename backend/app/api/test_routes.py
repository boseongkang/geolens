"""Test routes - works without Docker (no DB, no S3)."""

import logging
from pathlib import Path
from fastapi import APIRouter, UploadFile, File, HTTPException
from app.core.config import get_settings
from app.services.exif_service import extract_exif
from app.services.geo_service import reverse_geocode

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api/test", tags=["test"])

@router.post("/analyze")
async def analyze_photo(file: UploadFile = File(...)):
    settings = get_settings()
    if not file.filename:
        raise HTTPException(400, "Filename required")
    ext = Path(file.filename).suffix.lower()
    if ext not in settings.ALLOWED_EXTENSIONS:
        raise HTTPException(400, f"Unsupported: {ext}")

    file_bytes = await file.read()
    file_size = len(file_bytes)
    exif = extract_exif(file_bytes, file.filename)

    geo = None
    if exif.latitude is not None and exif.longitude is not None:
        try:
            geo = await reverse_geocode(exif.latitude, exif.longitude)
        except Exception as e:
            logger.warning(f"Geocoding failed: {e}")

    camera = " ".join(filter(None, [exif.camera_make, exif.camera_model]))
    settings_str = " / ".join(filter(None, [
        f"{exif.focal_length_mm}mm" if exif.focal_length_mm else None,
        f"f/{exif.aperture}" if exif.aperture else None,
        exif.shutter_speed,
        f"ISO {exif.iso}" if exif.iso else None,
    ]))

    loc_parts = []
    if geo and geo.location_name: loc_parts.append(geo.location_name)
    if geo and geo.city: loc_parts.append(geo.city)
    if geo and geo.country: loc_parts.append(geo.country)

    return {
        "status": "success",
        "filename": file.filename,
        "file_size_mb": round(file_size / 1024 / 1024, 2),
        "camera": camera or "Unknown",
        "settings": settings_str or "No shooting data",
        "location": ", ".join(loc_parts) if loc_parts else "No GPS data",
        "exif": exif.model_dump(mode="json"),
        "geo": geo.model_dump() if geo else None,
    }
