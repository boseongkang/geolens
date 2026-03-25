"""EXIF extraction with exiftool support (handles CR3, CR2, NEF, ARW)."""

import io
import json
import logging
import subprocess
import tempfile
from datetime import datetime
from pathlib import Path

from app.schemas.photo import ExifData

logger = logging.getLogger(__name__)


def _parse_dt(s):
    if not s: return None
    for fmt in ["%Y:%m:%d %H:%M:%S", "%Y-%m-%dT%H:%M:%S"]:
        try: return datetime.strptime(s.strip()[:19], fmt)
        except: continue
    return None


def extract_exif(file_bytes: bytes, filename: str = "") -> ExifData:
    # Try exiftool first (best RAW support)
    try:
        result = _extract_with_exiftool(file_bytes, filename)
        if result.camera_make or result.camera_model:
            return result
    except Exception as e:
        logger.warning(f"exiftool failed: {e}")

    # Fallback to exifread
    try:
        import exifread
        tags = exifread.process_file(io.BytesIO(file_bytes), details=False)
        if tags:
            return _parse_exifread(tags)
    except Exception as e:
        logger.warning(f"exifread failed: {e}")

    return ExifData()


def _extract_with_exiftool(file_bytes: bytes, filename: str) -> ExifData:
    ext = Path(filename).suffix.lower() if filename else ".jpg"
    with tempfile.NamedTemporaryFile(suffix=ext, delete=True) as tmp:
        tmp.write(file_bytes)
        tmp.flush()

        proc = subprocess.run(
            ["exiftool", "-json", "-n", tmp.name],
            capture_output=True, text=True, timeout=30
        )

        if proc.returncode != 0:
            raise RuntimeError(f"exiftool error: {proc.stderr[:200]}")

        data = json.loads(proc.stdout)
        if not data:
            return ExifData()
        d = data[0]

    lat = d.get("GPSLatitude")
    lon = d.get("GPSLongitude")

    # Shutter speed formatting
    ss = d.get("ExposureTime") or d.get("ShutterSpeedValue")
    shutter = None
    if ss:
        if isinstance(ss, (int, float)):
            if ss >= 1:
                shutter = f"{ss}s"
            else:
                denom = round(1 / ss)
                shutter = f"1/{denom}"
        else:
            shutter = str(ss)

    return ExifData(
        camera_make=d.get("Make"),
        camera_model=d.get("Model"),
        lens_model=d.get("LensModel") or d.get("LensID") or d.get("Lens"),
        focal_length_mm=d.get("FocalLength"),
        aperture=d.get("FNumber") or d.get("Aperture"),
        shutter_speed=shutter,
        iso=d.get("ISO"),
        taken_at=_parse_dt(d.get("DateTimeOriginal") or d.get("CreateDate")),
        latitude=float(lat) if lat else None,
        longitude=float(lon) if lon else None,
        altitude_m=d.get("GPSAltitude"),
    )


def _parse_exifread(tags):
    def tag_str(k):
        v = tags.get(k)
        return str(v).strip() if v else None

    def tag_ratio(k):
        v = tags.get(k)
        if v and v.values:
            r = v.values[0]
            if hasattr(r, "num") and hasattr(r, "den") and r.den:
                return r.num / r.den
        return None

    return ExifData(
        camera_make=tag_str("Image Make"),
        camera_model=tag_str("Image Model"),
        lens_model=tag_str("EXIF LensModel"),
        focal_length_mm=tag_ratio("EXIF FocalLength"),
        aperture=tag_ratio("EXIF FNumber"),
        iso=int(tags["EXIF ISOSpeedRatings"].values[0]) if tags.get("EXIF ISOSpeedRatings") else None,
        taken_at=_parse_dt(tag_str("EXIF DateTimeOriginal")),
    )
