"""EXIF metadata extraction service.

Extracts camera settings, GPS coordinates, and timestamps from photos.
Supports JPEG, TIFF, and Canon RAW (.CR2, .CR3) via exifread + Pillow fallback.
"""

import io
import logging
from datetime import datetime
from pathlib import Path

import exifread
from PIL import Image, ExifTags
from PIL.ExifTags import TAGS, GPSTAGS

from app.schemas.photo import ExifData

logger = logging.getLogger(__name__)


def _dms_to_decimal(dms_values: list, ref: str) -> float | None:
    """Convert GPS DMS (degrees/minutes/seconds) to decimal degrees."""
    try:
        d = float(dms_values[0])
        m = float(dms_values[1])
        s = float(dms_values[2])
        decimal = d + m / 60.0 + s / 3600.0
        if ref in ("S", "W"):
            decimal = -decimal
        return round(decimal, 7)
    except (ValueError, IndexError, TypeError):
        return None


def _ratio_to_float(value) -> float | None:
    """Convert exifread Ratio to float."""
    try:
        if hasattr(value, "num") and hasattr(value, "den"):
            return value.num / value.den if value.den != 0 else None
        return float(value)
    except (ValueError, TypeError, ZeroDivisionError):
        return None


def _parse_datetime(dt_str: str) -> datetime | None:
    """Parse EXIF datetime string (multiple formats)."""
    formats = [
        "%Y:%m:%d %H:%M:%S",
        "%Y-%m-%d %H:%M:%S",
        "%Y:%m:%d %H:%M:%S%z",
    ]
    if not dt_str or not isinstance(dt_str, str):
        return None
    dt_str = dt_str.strip().replace("\x00", "")
    for fmt in formats:
        try:
            return datetime.strptime(dt_str, fmt)
        except ValueError:
            continue
    return None


def extract_exif(file_bytes: bytes, filename: str = "") -> ExifData:
    """Extract EXIF data from image bytes.

    Uses exifread as primary parser (best RAW support), falls back to
    Pillow for edge cases.

    Args:
        file_bytes: Raw image file content.
        filename: Original filename (for extension-based hints).

    Returns:
        ExifData with all available metadata populated.
    """
    result = ExifData()

    # ── Primary: exifread (handles CR2, NEF, ARW, DNG, TIFF, JPEG) ──
    try:
        tags = exifread.process_file(
            io.BytesIO(file_bytes),
            details=False,
            stop_tag=None,
        )
        if tags:
            result = _parse_exifread_tags(tags)
            if result.camera_make:  # Got meaningful data
                return result
    except Exception as e:
        logger.warning(f"exifread failed for {filename}: {e}")

    # ── Fallback: Pillow (JPEG/PNG/TIFF with limited RAW) ──
    try:
        result = _parse_pillow_exif(file_bytes)
    except Exception as e:
        logger.warning(f"Pillow EXIF fallback failed for {filename}: {e}")

    return result


def _parse_exifread_tags(tags: dict) -> ExifData:
    """Parse exifread tag dictionary into ExifData."""

    def tag_str(key: str) -> str | None:
        val = tags.get(key)
        if val is None:
            return None
        s = str(val).strip()
        return s if s and s != "0" else None

    def tag_ratio(key: str) -> float | None:
        val = tags.get(key)
        if val is None:
            return None
        values = val.values
        if values and len(values) > 0:
            return _ratio_to_float(values[0])
        return None

    # Camera info
    camera_make = tag_str("Image Make")
    camera_model = tag_str("Image Model")
    lens_model = (
        tag_str("EXIF LensModel")
        or tag_str("MakerNote LensModel")
        or tag_str("EXIF LensInfo")
    )

    # Shooting settings
    focal_length = tag_ratio("EXIF FocalLength")
    aperture = tag_ratio("EXIF FNumber")
    iso_tag = tags.get("EXIF ISOSpeedRatings")
    iso = int(iso_tag.values[0]) if iso_tag and iso_tag.values else None

    # Shutter speed — format as fraction
    exposure = tags.get("EXIF ExposureTime")
    shutter_speed = None
    if exposure and exposure.values:
        ratio = exposure.values[0]
        num = getattr(ratio, "num", None)
        den = getattr(ratio, "den", None)
        if num is not None and den is not None:
            if den == 1:
                shutter_speed = f"{num}s"
            elif num == 1:
                shutter_speed = f"1/{den}"
            else:
                shutter_speed = f"{num}/{den}"

    # Timestamp
    taken_at = _parse_datetime(tag_str("EXIF DateTimeOriginal"))
    if not taken_at:
        taken_at = _parse_datetime(tag_str("Image DateTime"))

    # GPS coordinates
    latitude = None
    longitude = None
    altitude_m = None

    gps_lat = tags.get("GPS GPSLatitude")
    gps_lat_ref = tag_str("GPS GPSLatitudeRef")
    gps_lon = tags.get("GPS GPSLongitude")
    gps_lon_ref = tag_str("GPS GPSLongitudeRef")
    gps_alt = tags.get("GPS GPSAltitude")

    if gps_lat and gps_lat_ref:
        lat_values = [_ratio_to_float(v) for v in gps_lat.values]
        if all(v is not None for v in lat_values):
            latitude = _dms_to_decimal(lat_values, gps_lat_ref)

    if gps_lon and gps_lon_ref:
        lon_values = [_ratio_to_float(v) for v in gps_lon.values]
        if all(v is not None for v in lon_values):
            longitude = _dms_to_decimal(lon_values, gps_lon_ref)

    if gps_alt and gps_alt.values:
        altitude_m = _ratio_to_float(gps_alt.values[0])

    return ExifData(
        camera_make=camera_make,
        camera_model=camera_model,
        lens_model=lens_model,
        focal_length_mm=focal_length,
        aperture=aperture,
        shutter_speed=shutter_speed,
        iso=iso,
        taken_at=taken_at,
        latitude=latitude,
        longitude=longitude,
        altitude_m=altitude_m,
    )


def _parse_pillow_exif(file_bytes: bytes) -> ExifData:
    """Fallback EXIF extraction using Pillow."""
    img = Image.open(io.BytesIO(file_bytes))
    exif_raw = img._getexif()
    if not exif_raw:
        return ExifData()

    exif = {}
    for tag_id, value in exif_raw.items():
        tag = TAGS.get(tag_id, tag_id)
        exif[tag] = value

    # GPS
    gps_info = exif.get("GPSInfo", {})
    gps_decoded = {}
    for key, val in gps_info.items():
        decoded = GPSTAGS.get(key, key)
        gps_decoded[decoded] = val

    latitude = None
    longitude = None
    if "GPSLatitude" in gps_decoded and "GPSLatitudeRef" in gps_decoded:
        lat_dms = [float(x) for x in gps_decoded["GPSLatitude"]]
        latitude = _dms_to_decimal(lat_dms, gps_decoded["GPSLatitudeRef"])
    if "GPSLongitude" in gps_decoded and "GPSLongitudeRef" in gps_decoded:
        lon_dms = [float(x) for x in gps_decoded["GPSLongitude"]]
        longitude = _dms_to_decimal(lon_dms, gps_decoded["GPSLongitudeRef"])

    altitude_m = None
    if "GPSAltitude" in gps_decoded:
        alt = gps_decoded["GPSAltitude"]
        altitude_m = float(alt) if alt else None

    # Shutter speed
    exposure = exif.get("ExposureTime")
    shutter_speed = None
    if exposure:
        if hasattr(exposure, "numerator"):
            n, d = exposure.numerator, exposure.denominator
            shutter_speed = f"{n}/{d}" if d != 1 else f"{n}s"
        else:
            shutter_speed = str(exposure)

    taken_at = _parse_datetime(exif.get("DateTimeOriginal"))

    return ExifData(
        camera_make=exif.get("Make"),
        camera_model=exif.get("Model"),
        lens_model=exif.get("LensModel"),
        focal_length_mm=float(exif["FocalLength"]) if "FocalLength" in exif else None,
        aperture=float(exif["FNumber"]) if "FNumber" in exif else None,
        shutter_speed=shutter_speed,
        iso=exif.get("ISOSpeedRatings"),
        taken_at=taken_at,
        latitude=latitude,
        longitude=longitude,
        altitude_m=altitude_m,
    )
