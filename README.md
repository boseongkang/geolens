# GeoLens 📷🌍

AI-powered travel photography platform for camera enthusiasts.

Upload photos → Get AI scene analysis, social media captions, and auto-generated YouTube Shorts.

## Architecture

```
Frontend (React)  →  FastAPI Backend  →  PostgreSQL + S3 + Redis
                         │
                    ┌────┼────────────────┐
                    │    │                 │
               EXIF Parser   BLIP-2    Claude API    FFmpeg
              (exifread)   (scene)    (content)    (video)
```

## Quick Start

### 1. Backend

```bash
cd backend

# Create virtual environment
python3 -m venv venv
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt

# Setup environment
cp .env.example .env
# Edit .env with your API keys

# Run development server
uvicorn app.main:app --reload --port 8000
```

### 2. Frontend

```bash
cd frontend

# Using Vite + React
npm create vite@latest . -- --template react
npm install
npm run dev
```

### 3. Services

```bash
# PostgreSQL
brew install postgresql@16
brew services start postgresql@16
createdb geolens

# Redis (for job queue)
brew install redis
brew services start redis

# FFmpeg (for video generation)
brew install ffmpeg
```

## API Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/api/photos/upload` | Upload photo, extract EXIF + geo |
| POST | `/api/photos/upload/batch` | Batch upload (max 50) |
| GET | `/api/photos/` | List photos (paginated) |
| GET | `/api/photos/{id}` | Get photo with AI content |
| GET | `/api/photos/stats` | Dashboard statistics |
| GET | `/api/photos/map` | GeoJSON for map view |
| GET | `/health` | Health check |

## Phase 1 Checklist (Week 1-4)

- [x] Project structure
- [x] FastAPI application setup
- [x] EXIF extraction service (JPEG + RAW)
- [x] Reverse geocoding service (Nominatim + Google)
- [x] Photo upload API endpoint
- [x] Database models (SQLAlchemy)
- [x] Pydantic schemas
- [x] React dashboard UI
- [ ] PostgreSQL + Alembic migrations
- [ ] S3 upload pipeline
- [ ] Thumbnail generation
- [ ] BLIP-2 scene analysis integration
- [ ] Batch upload UI

## Tech Stack

| Layer | Technology |
|-------|-----------|
| Frontend | React, Vite, Mapbox GL JS |
| Backend | FastAPI, Python 3.12 |
| Database | PostgreSQL + SQLAlchemy |
| Storage | S3 / Cloudflare R2 |
| Queue | Celery + Redis |
| AI - Vision | BLIP-2 (Salesforce) |
| AI - Content | Claude API (Anthropic) |
| AI - Search | CLIP embeddings + Pinecone |
| Video | FFmpeg |

## Development

```bash
# Run tests
pytest backend/tests/ -v

# API docs (auto-generated)
open http://localhost:8000/docs

# Format code
ruff format backend/
```

## License

MIT
