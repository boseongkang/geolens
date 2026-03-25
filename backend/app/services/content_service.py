"""AI content generation service — Claude API integration.

Generates photographer-oriented social media captions, hashtags,
and YouTube Shorts scripts from photo metadata + scene analysis.
"""

import logging

import anthropic

from app.core.config import get_settings
from app.schemas.photo import ExifData, GeoInfo, SceneAnalysis, GeneratedContent

logger = logging.getLogger(__name__)


def _build_photo_context(
    exif: ExifData,
    geo: GeoInfo | None,
    scene: SceneAnalysis | None,
) -> str:
    """Build a rich context string from all available photo metadata."""
    parts = []

    # Camera info — photographers care about this
    if exif.camera_model:
        cam = f"{exif.camera_make or ''} {exif.camera_model}".strip()
        parts.append(f"Camera: {cam}")
    if exif.lens_model:
        parts.append(f"Lens: {exif.lens_model}")

    # Shooting settings
    settings_parts = []
    if exif.focal_length_mm:
        settings_parts.append(f"{exif.focal_length_mm}mm")
    if exif.aperture:
        settings_parts.append(f"f/{exif.aperture}")
    if exif.shutter_speed:
        settings_parts.append(exif.shutter_speed)
    if exif.iso:
        settings_parts.append(f"ISO {exif.iso}")
    if settings_parts:
        parts.append(f"Settings: {', '.join(settings_parts)}")

    # Time
    if exif.taken_at:
        parts.append(f"Taken: {exif.taken_at.strftime('%B %d, %Y at %I:%M %p')}")

    # Location
    if geo:
        loc_parts = [p for p in [geo.location_name, geo.city, geo.country] if p]
        if loc_parts:
            parts.append(f"Location: {', '.join(loc_parts)}")

    # Scene analysis
    if scene:
        parts.append(f"Scene description: {scene.caption}")
        if scene.tags:
            parts.append(f"Scene elements: {', '.join(scene.tags)}")
        parts.append(f"Photo category: {scene.category}")

    return "\n".join(parts)


async def generate_content(
    exif: ExifData,
    geo: GeoInfo | None = None,
    scene: SceneAnalysis | None = None,
) -> GeneratedContent:
    """Generate social media content using Claude API.

    Produces:
    - An Instagram/social caption that speaks to photographers
    - Relevant hashtags (mix of location + photography + genre)
    - A YouTube Shorts narration script (~30-45 seconds)
    """
    settings = get_settings()

    if not settings.ANTHROPIC_API_KEY:
        logger.warning("No Anthropic API key — returning placeholder content")
        return GeneratedContent(
            caption="Beautiful capture! [AI caption pending — set ANTHROPIC_API_KEY]",
            hashtags=["#photography", "#travel"],
            shorts_script=None,
        )

    photo_context = _build_photo_context(exif, geo, scene)

    client = anthropic.AsyncAnthropic(api_key=settings.ANTHROPIC_API_KEY)

    prompt = f"""You are a content assistant for travel photographers.
Given the following photo metadata, generate engaging social media content.

PHOTO METADATA:
{photo_context}

Generate the following in JSON format:
{{
  "caption": "An Instagram caption (2-4 sentences). Speak to fellow photographers — mention the gear/settings naturally if interesting. Include the location story. Conversational, authentic tone — NOT generic AI voice.",
  "hashtags": ["list", "of", "15-20", "relevant", "hashtags"],
  "shorts_script": "A 30-45 second YouTube Shorts narration script. Start with a hook about the location/moment. Mention what made this shot special (light, composition, timing). End with a call to action. Write it as spoken word, not essay."
}}

IMPORTANT:
- Captions should feel like a real photographer wrote them
- Include camera/lens mentions only if they add to the story
- Hashtags: mix of location (#tokyo #japan), photography (#goldenhour #35mm), and genre (#streetphotography #landscape)
- Shorts script: casual, enthusiastic, like talking to a friend about the shot
- Return ONLY valid JSON, no markdown or extra text."""

    try:
        response = await client.messages.create(
            model=settings.CLAUDE_MODEL,
            max_tokens=1000,
            messages=[{"role": "user", "content": prompt}],
        )

        # Parse response
        text = response.content[0].text.strip()
        # Strip markdown fences if present
        if text.startswith("```"):
            text = text.split("\n", 1)[1]
            if text.endswith("```"):
                text = text[:-3]
            text = text.strip()

        import json
        data = json.loads(text)

        return GeneratedContent(
            caption=data.get("caption", ""),
            hashtags=data.get("hashtags", []),
            shorts_script=data.get("shorts_script"),
        )

    except Exception as e:
        logger.error(f"Claude content generation failed: {e}")
        return GeneratedContent(
            caption="[Content generation failed — will retry]",
            hashtags=["#photography", "#travel"],
            shorts_script=None,
        )
