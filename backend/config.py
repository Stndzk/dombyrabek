"""
config.py — Global configuration and dombyra constants.
All instrument-specific tuning, fret limits, and pipeline defaults live here.
"""

import os
from pathlib import Path

# ── Directory layout ────────────────────────────────────────────────────────
BASE_DIR = Path(__file__).parent
UPLOAD_DIR = BASE_DIR / "uploads"
OUTPUT_DIR = BASE_DIR / "outputs"
LIBRARY_DIR = BASE_DIR / "library"

for d in (UPLOAD_DIR, OUTPUT_DIR, LIBRARY_DIR):
    d.mkdir(parents=True, exist_ok=True)

# ── Dombyra string tuning (MIDI note numbers) ────────────────────────────────
# Standard tuning
STRING_UPPER_MIDI = 50  # D3  (string 1, higher pitch)
STRING_LOWER_MIDI = 55   # G4  (string 2, lower pitch — confusingly named but standard dombyra)

# Tuning limits
TUNING_MIN_UPPER = 60    # C5
TUNING_MAX_UPPER = 69    # A4
TUNING_MIN_LOWER = 55    # G3
TUNING_MAX_LOWER = 64    # E5

# ── Fret constraints ─────────────────────────────────────────────────────────
MAX_FRET = 19
HIGH_FRET_WARNING = 15   # Show warning if any note uses fret >= this

# Auto-transpose threshold: if >30% of notes are out of range, transpose
AUTO_TRANSPOSE_THRESHOLD = 0.30

# ── DP optimization cost weights ─────────────────────────────────────────────
COST_FRET_JUMP = 1.0          # Per semitone of position change
COST_HIGH_FRET_BASE = 15      # Starts at fret 15
COST_HIGH_FRET_PER_FRET = 3   # Additional cost per fret above 15
COST_STRETCH = 5.0            # Per semitone over comfortable span
BONUS_OPEN_STRING = -2.0      # Negative = reward

# ── Dynamic span rule (from spec) ────────────────────────────────────────────
def allowed_lower_range(upper_fret: int) -> tuple[int, int]:
    """Return (min, max) allowed lower fret given upper fret position."""
    span = max(3, int(upper_fret * 0.25))
    lo = max(0, upper_fret - span)
    hi = min(MAX_FRET, upper_fret + span)
    return lo, hi

# ── Playback / rhythm ─────────────────────────────────────────────────────────
DEFAULT_BPM = 120
GRID_RESOLUTION = 16          # Subdivisions per beat (16th notes)
TAB_CHARS_PER_BEAT = 4        # Characters in tab per beat

# ── Processing modes ─────────────────────────────────────────────────────────
MODES = {
    "solo":        "Solo Melody Mode",
    "beginner":    "Beginner Mode",
    "traditional": "Traditional Mode",
    "full":        "Full Transcription Mode",
}

# ── Supported instruments (for Demucs stem selection) ────────────────────────
INSTRUMENTS = {
    "vocals": "vocals",
    "guitar": "guitar",
    "piano":  "piano",
    "bass":   "bass",
    "drums":  "drums",
    "other":  "other",
}

# ── Basic Pitch settings ──────────────────────────────────────────────────────
BASIC_PITCH_ONSET_THRESHOLD = 0.5
BASIC_PITCH_FRAME_THRESHOLD = 0.3
BASIC_PITCH_MIN_NOTE_LENGTH = 0.05   # seconds
BASIC_PITCH_MIN_FREQUENCY = 65.0     # Hz (~C2)
BASIC_PITCH_MAX_FREQUENCY = 2093.0   # Hz (~C7)
