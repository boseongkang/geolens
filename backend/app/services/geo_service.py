"""Reverse geocoding service.

Converts GPS coordinates → human-readable location names.
Uses Nominatim (free, OSM-based) by default, Google Maps as premium option.
"""

import logging
from dataclasses import dataclass

import httpx

from app.core.config import get_settings
from app.schemas.photo import GeoInfo

logger = logging.getLogger(__name__)

NOMINATIM_URL = "https://nominatim.openstreetmap.org/reverse"
GOOGLE_GEOCODE_URL = "https://maps.googleapis.com/maps/api/geocode/json"


async def reverse_geocode(lat: float, lon: float) -> GeoInfo:
    """Look up location info for a coordinate pair.

    Returns country, city, and a descriptive location name (POI, neighborhood,
    or formatted address). Tries Nominatim first, falls back gracefully.
    """
    settings = get_settings()

    if settings.GEOCODING_PROVIDER == "google" and settings.GOOGLE_MAPS_API_KEY:
        return await _geocode_google(lat, lon, settings.GOOGLE_MAPS_API_KEY)
    return await _geocode_nominatim(lat, lon)


async def _geocode_nominatim(lat: float, lon: float) -> GeoInfo:
    """Free reverse geocoding via OpenStreetMap Nominatim."""
    try:
        async with httpx.AsyncClient(timeout=10.0) as client:
            resp = await client.get(
                NOMINATIM_URL,
                params={
                    "lat": lat,
                    "lon": lon,
                    "format": "jsonv2",
                    "addressdetails": 1,
                    "zoom": 16,
                    "accept-language": "en",
                },
                headers={"User-Agent": "GeoLens/0.1 (travel-photo-app)"},
            )
            resp.raise_for_status()
            data = resp.json()

        address = data.get("address", {})

        # Build location name — prefer specific → general
        location_name = (
            data.get("name")
            or address.get("tourism")
            or address.get("amenity")
            or address.get("neighbourhood")
            or address.get("suburb")
            or data.get("display_name", "").split(",")[0]
        )

        city = (
            address.get("city")
            or address.get("town")
            or address.get("village")
            or address.get("municipality")
        )

        country = address.get("country")

        return GeoInfo(
            country=country,
            city=city,
            location_name=location_name,
            raw=data,
        )
    except Exception as e:
        logger.error(f"Nominatim geocode failed for ({lat}, {lon}): {e}")
        return GeoInfo()


async def _geocode_google(lat: float, lon: float, api_key: str) -> GeoInfo:
    """Premium reverse geocoding via Google Maps Geocoding API."""
    try:
        async with httpx.AsyncClient(timeout=10.0) as client:
            resp = await client.get(
                GOOGLE_GEOCODE_URL,
                params={
                    "latlng": f"{lat},{lon}",
                    "key": api_key,
                    "language": "en",
                    "result_type": "point_of_interest|neighborhood|locality",
                },
            )
            resp.raise_for_status()
            data = resp.json()

        if data.get("status") != "OK" or not data.get("results"):
            return await _geocode_nominatim(lat, lon)  # fallback

        result = data["results"][0]
        components = {
            c["types"][0]: c["long_name"]
            for c in result.get("address_components", [])
            if c.get("types")
        }

        return GeoInfo(
            country=components.get("country"),
            city=(
                components.get("locality")
                or components.get("administrative_area_level_2")
            ),
            location_name=(
                components.get("point_of_interest")
                or components.get("neighborhood")
                or result.get("formatted_address", "").split(",")[0]
            ),
            raw=data,
        )
    except Exception as e:
        logger.error(f"Google geocode failed for ({lat}, {lon}): {e}")
        return await _geocode_nominatim(lat, lon)
