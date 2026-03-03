"""
main.py — FastAPI application entry point.

Run with:
    uvicorn main:app --reload --host 0.0.0.0 --port 8000
"""

import logging
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from api.routes import router

# ── Logging ───────────────────────────────────────────────────────────────────
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
logger = logging.getLogger(__name__)

# ── App ───────────────────────────────────────────────────────────────────────
app = FastAPI(
    title="Dombyra Tablature Generator API",
    description="Converts music (MP3, MIDI, YouTube) into playable dombyra tablature.",
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc",
)

# CORS — allow frontend dev server
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",   # Vite default
        "http://localhost:3000",
        "http://127.0.0.1:5173",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(router, prefix="/api")

@app.get("/")
async def root():
    return {
        "name": "Dombyra Tab Generator",
        "docs": "/docs",
        "health": "/api/health",
    }

# ── Init check ────────────────────────────────────────────────────────────────
@app.on_event("startup")
async def startup_event():
    logger.info("Dombyra Tab Generator API starting up...")
    from separation.separator import is_demucs_available
    if not is_demucs_available():
        logger.warning(
            "⚠  Demucs not found. Source separation will be skipped.\n"
            "   Install with: pip install demucs"
        )
    else:
        logger.info("✓  Demucs available")

    try:
        import basic_pitch
        logger.info("✓  Basic Pitch available")
    except ImportError:
        logger.warning(
            "⚠  Basic Pitch not found. Install with: pip install basic-pitch"
        )

    try:
        import pretty_midi
        logger.info("✓  pretty_midi available")
    except ImportError:
        logger.warning("⚠  pretty_midi not found. MIDI parsing unavailable.")
