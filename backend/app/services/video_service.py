"""YouTube Shorts video generation service.

Creates vertical (1080x1920) short-form videos from a single photo:
- Ken Burns pan/zoom effect on the photo
- Text overlay with location + caption
- Optional background music
- 15-30 second duration

Requires: ffmpeg installed on the system.
"""

import asyncio
import logging
import tempfile
from pathlib import Path

from app.schemas.photo import ExifData, GeoInfo

logger = logging.getLogger(__name__)

# Shorts format
WIDTH = 1080
HEIGHT = 1920
FPS = 30
DEFAULT_DURATION = 20  # seconds


async def generate_shorts_video(
    image_bytes: bytes,
    caption: str,
    location_text: str | None = None,
    duration: int = DEFAULT_DURATION,
    bgm_path: str | None = None,
) -> bytes | None:
    """Generate a YouTube Shorts video from a single photo.

    Args:
        image_bytes: Source photo.
        caption: Text overlay (short, 1-2 lines).
        location_text: Location badge text (e.g. "Tokyo, Japan").
        duration: Video duration in seconds.
        bgm_path: Optional background music file path.

    Returns:
        MP4 video bytes, or None on failure.
    """
    with tempfile.TemporaryDirectory() as tmpdir:
        tmp = Path(tmpdir)
        input_img = tmp / "input.jpg"
        output_mp4 = tmp / "output.mp4"

        input_img.write_bytes(image_bytes)

        # Build FFmpeg filter chain
        filters = _build_filter_chain(
            caption=caption,
            location=location_text,
            duration=duration,
        )

        cmd = [
            "ffmpeg", "-y",
            "-loop", "1",
            "-i", str(input_img),
            "-t", str(duration),
            "-vf", filters,
            "-c:v", "libx264",
            "-pix_fmt", "yuv420p",
            "-r", str(FPS),
            "-preset", "medium",
            "-crf", "23",
            "-movflags", "+faststart",
        ]

        # Add background music if provided
        if bgm_path and Path(bgm_path).exists():
            cmd.extend([
                "-i", bgm_path,
                "-c:a", "aac",
                "-b:a", "128k",
                "-shortest",
            ])
        else:
            cmd.extend(["-an"])  # No audio

        cmd.append(str(output_mp4))

        try:
            proc = await asyncio.create_subprocess_exec(
                *cmd,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE,
            )
            stdout, stderr = await asyncio.wait_for(
                proc.communicate(), timeout=120
            )

            if proc.returncode != 0:
                logger.error(f"FFmpeg failed: {stderr.decode()[-500:]}")
                return None

            return output_mp4.read_bytes()

        except asyncio.TimeoutError:
            logger.error("FFmpeg timed out after 120s")
            proc.kill()
            return None
        except FileNotFoundError:
            logger.error("ffmpeg not found — install it: brew install ffmpeg")
            return None


def _build_filter_chain(
    caption: str,
    location: str | None,
    duration: int,
) -> str:
    """Build FFmpeg filtergraph for Ken Burns + text overlay.

    The effect slowly zooms in from 1.0x to 1.15x while panning slightly,
    creating cinematic movement from a static photo.
    """
    # Escape special chars for FFmpeg text filter
    caption_escaped = _escape_ffmpeg_text(caption)
    location_escaped = _escape_ffmpeg_text(location or "")

    filters = []

    # 1. Scale photo to fill vertical frame (cover crop)
    filters.append(
        f"scale={WIDTH * 2}:{HEIGHT * 2}:force_original_aspect_ratio=increase"
    )
    filters.append(f"crop={WIDTH * 2}:{HEIGHT * 2}")

    # 2. Ken Burns zoom effect (1.0x → 1.15x over duration)
    zoom_expr = f"1+0.15*t/{duration}"
    pan_x = f"(iw-iw/zoom)/2 + 20*sin(2*PI*t/{duration})"
    pan_y = f"(ih-ih/zoom)/2"
    filters.append(
        f"zoompan=z='{zoom_expr}':x='{pan_x}':y='{pan_y}'"
        f":d={duration * FPS}:s={WIDTH}x{HEIGHT}:fps={FPS}"
    )

    # 3. Location badge (top, semi-transparent background)
    if location:
        filters.append(
            f"drawtext=text='{location_escaped}'"
            f":fontsize=36:fontcolor=white"
            f":x=(w-text_w)/2:y=120"
            f":fontfile=/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
            f":box=1:boxcolor=black@0.4:boxborderw=16"
            f":enable='between(t,0,{duration})'"
        )

    # 4. Caption text (bottom third, larger)
    if caption:
        # Truncate for overlay (full caption in description)
        short_caption = caption[:80] + "..." if len(caption) > 80 else caption
        caption_escaped = _escape_ffmpeg_text(short_caption)
        filters.append(
            f"drawtext=text='{caption_escaped}'"
            f":fontsize=42:fontcolor=white"
            f":x=(w-text_w)/2:y=h-300"
            f":fontfile=/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
            f":box=1:boxcolor=black@0.5:boxborderw=20"
            f":enable='between(t,1,{duration})'"
        )

    # 5. Fade in/out
    filters.append(f"fade=t=in:st=0:d=1,fade=t=out:st={duration - 1}:d=1")

    return ",".join(filters)


def _escape_ffmpeg_text(text: str) -> str:
    """Escape special characters for FFmpeg drawtext filter."""
    return (
        text.replace("\\", "\\\\")
        .replace("'", "'\\\\\\''")
        .replace("%", "%%")
        .replace(":", "\\:")
        .replace("[", "\\[")
        .replace("]", "\\]")
    )
