"""GeoLens — AI-powered travel photography platform.

Main FastAPI application with CORS, routing, and lifecycle management.
"""
import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.core.config import get_settings
from app.api.photos import router as photos_router
from app.api.test_routes import router as test_router

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(name)s | %(levelname)s | %(message)s",
)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifecycle — startup and shutdown hooks."""
    settings = get_settings()
    logger.info(f"Starting {settings.APP_NAME} v{settings.APP_VERSION}")
    logger.info(f"Debug mode: {settings.DEBUG}")

    # TODO Phase 1 Week 2: Initialize database connection pool
    # TODO Phase 2: Initialize Redis connection for Celery
    # TODO Phase 2: Pre-load BLIP-2 model into memory

    yield

    logger.info("Shutting down GeoLens...")
    # Cleanup connections


def create_app() -> FastAPI:
    settings = get_settings()

    app = FastAPI(
        title=settings.APP_NAME,
        version=settings.APP_VERSION,
        description=(
            "AI-powered platform for travel photographers. "
            "Upload photos → get AI scene analysis, social captions, "
            "and auto-generated YouTube Shorts."
        ),
        lifespan=lifespan,
    )

    # CORS — allow React dev server
    app.add_middleware(
        CORSMiddleware,
        allow_origins=[
            "http://localhost:3000",   # React dev
            "http://localhost:5173",   # Vite dev
            "https://geolens.app",     # Production
        ],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    # Routes
    app.include_router(photos_router)
    app.include_router(test_router)


    @app.get("/health")
    async def health_check():
        return {
            "status": "ok",
            "app": settings.APP_NAME,
            "version": settings.APP_VERSION,
        }

    return app


app = create_app()
