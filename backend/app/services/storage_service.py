"""S3 storage service — upload, download, and presigned URL generation.

Works with AWS S3, Cloudflare R2, and MinIO (any S3-compatible store).
Cloudflare R2 recommended for GeoLens — no egress fees on image serving.
"""

import io
import logging
from pathlib import Path

import boto3
from botocore.config import Config as BotoConfig
from botocore.exceptions import ClientError

from app.core.config import get_settings

logger = logging.getLogger(__name__)

_client = None


def _get_s3_client():
    """Lazy-init S3 client (singleton)."""
    global _client
    if _client is not None:
        return _client

    settings = get_settings()
    kwargs = {
        "service_name": "s3",
        "region_name": settings.S3_REGION,
        "aws_access_key_id": settings.S3_ACCESS_KEY,
        "aws_secret_access_key": settings.S3_SECRET_KEY,
        "config": BotoConfig(
            signature_version="s3v4",
            retries={"max_attempts": 3, "mode": "adaptive"},
        ),
    }
    if settings.S3_ENDPOINT_URL:
        kwargs["endpoint_url"] = settings.S3_ENDPOINT_URL

    _client = boto3.client(**kwargs)
    return _client


async def upload_file(
    file_bytes: bytes,
    s3_key: str,
    content_type: str = "image/jpeg",
) -> str:
    """Upload file bytes to S3.

    Args:
        file_bytes: Raw file content.
        s3_key: S3 object key (e.g. "photos/uuid.jpg").
        content_type: MIME type for the object.

    Returns:
        The S3 key on success.

    Raises:
        RuntimeError on upload failure.
    """
    settings = get_settings()
    client = _get_s3_client()

    try:
        client.upload_fileobj(
            io.BytesIO(file_bytes),
            settings.S3_BUCKET,
            s3_key,
            ExtraArgs={
                "ContentType": content_type,
                "CacheControl": "public, max-age=31536000",  # 1 year cache
            },
        )
        logger.info(f"Uploaded {s3_key} ({len(file_bytes)} bytes)")
        return s3_key
    except ClientError as e:
        logger.error(f"S3 upload failed for {s3_key}: {e}")
        raise RuntimeError(f"Failed to upload to S3: {e}")


async def get_presigned_url(
    s3_key: str,
    expires_in: int = 3600,
) -> str:
    """Generate a presigned URL for viewing a photo.

    Args:
        s3_key: S3 object key.
        expires_in: URL expiration in seconds (default 1 hour).

    Returns:
        Presigned URL string.
    """
    settings = get_settings()
    client = _get_s3_client()

    try:
        url = client.generate_presigned_url(
            "get_object",
            Params={"Bucket": settings.S3_BUCKET, "Key": s3_key},
            ExpiresIn=expires_in,
        )
        return url
    except ClientError as e:
        logger.error(f"Failed to generate presigned URL for {s3_key}: {e}")
        return ""


async def delete_file(s3_key: str) -> bool:
    """Delete a file from S3."""
    settings = get_settings()
    client = _get_s3_client()

    try:
        client.delete_object(Bucket=settings.S3_BUCKET, Key=s3_key)
        logger.info(f"Deleted {s3_key}")
        return True
    except ClientError as e:
        logger.error(f"Failed to delete {s3_key}: {e}")
        return False


def get_content_type(filename: str) -> str:
    """Map file extension to MIME type."""
    ext = Path(filename).suffix.lower()
    return {
        ".jpg": "image/jpeg",
        ".jpeg": "image/jpeg",
        ".png": "image/png",
        ".tiff": "image/tiff",
        ".tif": "image/tiff",
        ".cr2": "image/x-canon-cr2",
        ".cr3": "image/x-canon-cr3",
        ".nef": "image/x-nikon-nef",
        ".arw": "image/x-sony-arw",
        ".dng": "image/x-adobe-dng",
    }.get(ext, "application/octet-stream")
