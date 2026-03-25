"""Thumbnail generation service.

Creates optimized thumbnails for web display from uploaded photos.
Handles JPEG, PNG, TIFF directly. RAW formats (CR2, NEF, ARW) use
the embedded JPEG preview when available.
"""

import io
import logging
from pathlib import Path

from PIL import Image, ImageOps

logger = logging.getLogger(__name__)

# Thumbnail sizes
THUMB_SIZES = {
    "small": (400, 400),    # Grid view
    "medium": (800, 800),   # Detail view
    "large": (1600, 1600),  # Lightbox
}

JPEG_QUALITY = 82


def generate_thumbnail(
    file_bytes: bytes,
    filename: str,
    size: str = "medium",
) -> bytes | None:
    """Generate a JPEG thumbnail from image bytes.

    Args:
        file_bytes: Original image bytes.
        filename: Original filename (for format detection).
        size: One of "small", "medium", "large".

    Returns:
        JPEG thumbnail bytes, or None on failure.
    """
    max_dim = THUMB_SIZES.get(size, THUMB_SIZES["medium"])
    ext = Path(filename).suffix.lower()

    try:
        # RAW formats — try to extract embedded preview
        if ext in (".cr2", ".cr3", ".nef", ".arw", ".dng"):
            img = _extract_raw_preview(file_bytes)
            if img is None:
                logger.warning(f"No embedded preview in {filename}")
                return None
        else:
            img = Image.open(io.BytesIO(file_bytes))

        # Auto-rotate based on EXIF orientation
        img = ImageOps.exif_transpose(img)

        # Convert to RGB (handles CMYK, RGBA, etc.)
        if img.mode not in ("RGB", "L"):
            img = img.convert("RGB")

        # Resize preserving aspect ratio
        img.thumbnail(max_dim, Image.LANCZOS)

        # Export as JPEG
        buf = io.BytesIO()
        img.save(buf, format="JPEG", quality=JPEG_QUALITY, optimize=True)
        return buf.getvalue()

    except Exception as e:
        logger.error(f"Thumbnail generation failed for {filename}: {e}")
        return None


def generate_all_thumbnails(
    file_bytes: bytes,
    filename: str,
) -> dict[str, bytes]:
    """Generate all thumbnail sizes.

    Returns:
        Dict mapping size name → JPEG bytes. Missing sizes are omitted.
    """
    results = {}
    for size_name in THUMB_SIZES:
        thumb = generate_thumbnail(file_bytes, filename, size_name)
        if thumb:
            results[size_name] = thumb
    return results


def _extract_raw_preview(file_bytes: bytes) -> Image.Image | None:
    """Extract embedded JPEG preview from RAW files.

    Most camera RAW formats (CR2, NEF, ARW) embed a full-size JPEG
    preview that we can use for thumbnails without a full RAW decode.
    """
    try:
        # Method 1: Pillow can sometimes open RAW directly
        img = Image.open(io.BytesIO(file_bytes))
        if img.size[0] > 100:  # Sanity check — not just a tiny icon
            return img
    except Exception:
        pass

    try:
        # Method 2: Search for embedded JPEG (SOI marker 0xFFD8)
        soi = b"\xff\xd8"
        eoi = b"\xff\xd9"

        # Skip past the first few bytes to avoid the file header
        pos = file_bytes.find(soi, 100)
        if pos == -1:
            return None

        # Find the largest embedded JPEG (usually the full preview)
        best_img = None
        best_size = 0

        while pos != -1 and pos < len(file_bytes) - 100:
            end = file_bytes.find(eoi, pos + 2)
            if end == -1:
                break

            jpeg_data = file_bytes[pos : end + 2]
            if len(jpeg_data) > best_size:
                try:
                    candidate = Image.open(io.BytesIO(jpeg_data))
                    if candidate.size[0] * candidate.size[1] > best_size:
                        best_img = candidate
                        best_size = candidate.size[0] * candidate.size[1]
                except Exception:
                    pass

            pos = file_bytes.find(soi, end + 2)

        return best_img

    except Exception as e:
        logger.warning(f"RAW preview extraction failed: {e}")
        return None
