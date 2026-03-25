# GeoLens — macOS 초기 설정 가이드
# MacBook Pro M3 / Mac Mini M2 Pro 공통
# ==========================================

echo ""
echo "========================================="
echo "  GeoLens 환경설정 시작"
echo "  MacBook Pro M3 / Mac Mini M2 Pro"
echo "========================================="
echo ""

# ─────────────────────────────────────────
# STEP 1: Homebrew (이미 있으면 건너뜀)
# ─────────────────────────────────────────
echo "▶ Step 1: Homebrew 확인..."

if ! command -v brew &> /dev/null; then
    echo "  Homebrew 설치 중..."
    /bin/bash -c "$(curl -fsSL https://raw.githubusercontent.com/Homebrew/install/HEAD/install.sh)"
    
    # M1/M2/M3 맥은 /opt/homebrew에 설치됨 — PATH 추가
    echo 'eval "$(/opt/homebrew/bin/brew shellenv)"' >> ~/.zprofile
    eval "$(/opt/homebrew/bin/brew shellenv)"
else
    echo "  ✅ Homebrew 이미 설치됨: $(brew --version | head -1)"
fi

# ─────────────────────────────────────────
# STEP 2: 필수 도구 설치
# ─────────────────────────────────────────
echo ""
echo "▶ Step 2: 필수 도구 설치..."

# Python 3.12
if ! command -v python3.12 &> /dev/null; then
    echo "  Python 3.12 설치 중..."
    brew install python@3.12
else
    echo "  ✅ Python: $(python3 --version)"
fi

# Node.js (프론트엔드용)
if ! command -v node &> /dev/null; then
    echo "  Node.js 설치 중..."
    brew install node
else
    echo "  ✅ Node.js: $(node --version)"
fi

# FFmpeg (영상 생성용)
if ! command -v ffmpeg &> /dev/null; then
    echo "  FFmpeg 설치 중..."
    brew install ffmpeg
else
    echo "  ✅ FFmpeg: $(ffmpeg -version 2>&1 | head -1)"
fi

# Git
if ! command -v git &> /dev/null; then
    brew install git
else
    echo "  ✅ Git: $(git --version)"
fi

echo ""
echo "========================================="
echo "  Step 1-2 완료! 기본 도구 설치 끝"
echo "========================================="
echo ""

# ─────────────────────────────────────────
# STEP 3: Docker Desktop 설치
# ─────────────────────────────────────────
echo "▶ Step 3: Docker Desktop 확인..."

if ! command -v docker &> /dev/null; then
    echo ""
    echo "  ⚠️  Docker Desktop이 필요합니다!"
    echo ""
    echo "  아래 중 하나 선택:"
    echo ""
    echo "  방법 A) Homebrew로 설치 (추천):"
    echo "    brew install --cask docker"
    echo ""
    echo "  방법 B) 공식 사이트 다운로드:"
    echo "    https://www.docker.com/products/docker-desktop/"
    echo "    → 'Download for Mac — Apple Silicon' 클릭"
    echo ""
    echo "  설치 후 Docker Desktop 앱을 실행하세요."
    echo "  (메뉴바에 고래 아이콘 나오면 준비 완료)"
    echo ""
    echo "  ────────────────────────────────────"
    echo "  Docker 설치/실행 후 이 스크립트를 다시 실행하세요:"
    echo "    bash setup.sh"
    echo "  ────────────────────────────────────"
    exit 1
else
    # Docker 있지만 실행 안 됨?
    if ! docker info &> /dev/null; then
        echo ""
        echo "  ⚠️  Docker가 설치되었지만 실행 중이 아닙니다!"
        echo ""
        echo "  해결법:"
        echo "    1. Spotlight (Cmd+Space) → 'Docker' 검색 → 실행"
        echo "    2. 메뉴바에 고래 아이콘이 나올 때까지 기다림 (30초~1분)"
        echo "    3. 다시 실행: bash setup.sh"
        echo ""
        exit 1
    fi
    echo "  ✅ Docker 실행 중: $(docker --version)"
fi

# ─────────────────────────────────────────
# STEP 4: Docker 서비스 시작 (PostgreSQL + Redis + MinIO)
# ─────────────────────────────────────────
echo ""
echo "▶ Step 4: Docker 서비스 시작..."

cd "$(dirname "$0")"  # geolens 폴더로 이동

docker compose up -d

echo "  ⏳ 서비스 시작 대기 중..."
sleep 5

# 확인
echo ""
echo "  서비스 상태:"
docker compose ps --format "table {{.Name}}\t{{.Status}}\t{{.Ports}}"

echo ""
echo "  ✅ PostgreSQL: localhost:5432"
echo "  ✅ Redis:      localhost:6379"
echo "  ✅ MinIO:      localhost:9000 (콘솔: localhost:9001)"
echo "     MinIO 콘솔 로그인: minioadmin / minioadmin"

# ─────────────────────────────────────────
# STEP 5: Python 가상환경 + 의존성 설치
# ─────────────────────────────────────────
echo ""
echo "▶ Step 5: Python 백엔드 설정..."

cd backend

# 가상환경 생성
if [ ! -d "venv" ]; then
    echo "  가상환경 생성 중..."
    python3 -m venv venv
fi

# 활성화
source venv/bin/activate

# 의존성 설치
echo "  의존성 설치 중... (1~2분 소요)"
pip install --upgrade pip > /dev/null 2>&1
pip install -r requirements.txt 2>&1 | tail -5

# .env 파일 생성
if [ ! -f ".env" ]; then
    echo "  .env 파일 생성 중..."
    cp .env.example .env
    echo ""
    echo "  ⚠️  중요: backend/.env 파일을 열어서 API 키를 입력하세요!"
    echo "     필수: ANTHROPIC_API_KEY=sk-ant-..."
    echo "     (나머지는 기본값으로 로컬 개발 가능)"
fi

echo "  ✅ Python 백엔드 준비 완료"

# ─────────────────────────────────────────
# STEP 6: 데이터베이스 마이그레이션
# ─────────────────────────────────────────
echo ""
echo "▶ Step 6: DB 마이그레이션..."

alembic upgrade head 2>&1

echo "  ✅ 데이터베이스 테이블 생성 완료"

cd ..

# ─────────────────────────────────────────
# STEP 7: 프론트엔드 설정
# ─────────────────────────────────────────
echo ""
echo "▶ Step 7: 프론트엔드 설정..."

cd frontend
npm install 2>&1 | tail -3
cd ..

echo "  ✅ 프론트엔드 의존성 설치 완료"

# ─────────────────────────────────────────
# 완료!
# ─────────────────────────────────────────
echo ""
echo "========================================="
echo "  🎉 GeoLens 설정 완료!"
echo "========================================="
echo ""
echo "  실행 방법 (터미널 3개 필요):"
echo ""
echo "  터미널 1 — API 서버:"
echo "    cd backend && source venv/bin/activate"
echo "    uvicorn app.main:app --reload --port 8000"
echo ""
echo "  터미널 2 — Celery 워커 (AI 처리):"
echo "    cd backend && source venv/bin/activate"
echo "    celery -A app.tasks.worker worker --loglevel=info"
echo ""
echo "  터미널 3 — 프론트엔드:"
echo "    cd frontend && npm run dev"
echo ""
echo "  접속:"
echo "    프론트엔드: http://localhost:3000"
echo "    API 문서:   http://localhost:8000/docs"
echo "    MinIO 콘솔: http://localhost:9001"
echo ""
echo "  ⚠️  잊지 마세요:"
echo "    backend/.env 파일에서 ANTHROPIC_API_KEY 설정!"
echo ""
echo "========================================="
