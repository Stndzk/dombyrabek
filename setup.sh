#!/usr/bin/env bash
# setup.sh — One-shot development environment setup
# Run from project root: bash setup.sh

set -e

echo ""
echo "================================================"
echo "  Dombyra Tab Generator — Development Setup"
echo "================================================"
echo ""

# ── Check Python ──────────────────────────────────────────────────────────────
if ! command -v python3 &> /dev/null; then
    echo "❌ Python 3 is required but not found."
    echo "   Install from: https://python.org"
    exit 1
fi

PYTHON_VER=$(python3 -c 'import sys; print(f"{sys.version_info.major}.{sys.version_info.minor}")')
echo "✓ Python $PYTHON_VER detected"

# ── Check Node ────────────────────────────────────────────────────────────────
if ! command -v node &> /dev/null; then
    echo "❌ Node.js is required but not found."
    echo "   Install from: https://nodejs.org"
    exit 1
fi
echo "✓ Node $(node --version) detected"

# ── Check ffmpeg ──────────────────────────────────────────────────────────────
if command -v ffmpeg &> /dev/null; then
    echo "✓ ffmpeg detected"
else
    echo "⚠  ffmpeg not found — audio conversion may fail"
    echo "   macOS:  brew install ffmpeg"
    echo "   Ubuntu: sudo apt install ffmpeg"
fi

echo ""
echo "── Setting up backend ────────────────────────"

cd backend

if [ ! -d "venv" ]; then
    echo "Creating Python virtual environment..."
    python3 -m venv venv
fi

echo "Activating venv..."
source venv/bin/activate

echo "Installing Python dependencies..."
pip install --upgrade pip -q
pip install -r requirements.txt -q

echo "Creating storage directories..."
mkdir -p uploads outputs library

cd ..

echo ""
echo "── Setting up frontend ───────────────────────"

cd frontend
echo "Installing Node dependencies..."
npm install --silent
cd ..

echo ""
echo "================================================"
echo "  Setup complete!"
echo ""
echo "  To run the application:"
echo ""
echo "  Terminal 1 (backend):"
echo "    cd backend"
echo "    source venv/bin/activate"
echo "    uvicorn main:app --reload --port 8000"
echo ""
echo "  Terminal 2 (frontend):"
echo "    cd frontend"
echo "    npm run dev"
echo ""
echo "  Then open: http://localhost:5173"
echo ""
echo "  NOTE: First run will download Demucs models (~1.5GB)"
echo "================================================"
