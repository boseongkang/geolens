.PHONY: help setup services api worker migrate test clean

help: ## Show this help
	@grep -E '^[a-zA-Z_-]+:.*?## .*$$' $(MAKEFILE_LIST) | sort | awk 'BEGIN {FS = ":.*?## "}; {printf "\033[36m%-20s\033[0m %s\n", $$1, $$2}'

# ── Setup ──────────────────────────────────────────

setup: ## First-time project setup
	@echo "🔧 Setting up GeoLens..."
	cd backend && python3 -m venv venv && . venv/bin/activate && pip install -r requirements.txt
	cd backend && cp -n .env.example .env || true
	@echo "✅ Backend ready. Edit backend/.env with your API keys."
	@echo "🐳 Run 'make services' to start PostgreSQL + Redis + MinIO"

# ── Infrastructure ─────────────────────────────────

services: ## Start PostgreSQL, Redis, MinIO via Docker
	docker compose up -d
	@echo "⏳ Waiting for services..."
	@sleep 3
	@echo "✅ PostgreSQL: localhost:5432"
	@echo "✅ Redis: localhost:6379"
	@echo "✅ MinIO: localhost:9000 (console: localhost:9001)"

services-down: ## Stop all Docker services
	docker compose down

# ── Database ───────────────────────────────────────

migrate: ## Run database migrations
	cd backend && . venv/bin/activate && alembic upgrade head
	@echo "✅ Database migrated"

migrate-new: ## Create a new migration (usage: make migrate-new msg="add xyz")
	cd backend && . venv/bin/activate && alembic revision --autogenerate -m "$(msg)"

# ── Application ────────────────────────────────────

api: ## Start FastAPI dev server
	cd backend && . venv/bin/activate && uvicorn app.main:app --reload --port 8000
	@echo "🚀 API running at http://localhost:8000"
	@echo "📚 Docs at http://localhost:8000/docs"

worker: ## Start Celery worker
	cd backend && . venv/bin/activate && celery -A app.tasks.worker worker --loglevel=info --concurrency=2

frontend: ## Start React dev server
	cd frontend && npm run dev

# ── Testing ────────────────────────────────────────

test: ## Run backend tests
	cd backend && . venv/bin/activate && pytest tests/ -v

test-exif: ## Quick test: upload a photo and check EXIF extraction
	@echo "📷 Testing EXIF extraction..."
	curl -s -X POST http://localhost:8000/api/photos/upload \
		-F "file=@test_photo.jpg" | python3 -m json.tool

# ── Cleanup ────────────────────────────────────────

clean: ## Remove all generated files and containers
	docker compose down -v
	rm -rf backend/venv backend/__pycache__
	find . -type d -name __pycache__ -exec rm -rf {} + 2>/dev/null || true
	@echo "🧹 Clean"
