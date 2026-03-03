from __future__ import annotations
"""
separation/separator.py — Audio source separation using Demucs.

Demucs separates a mixed audio track into stems (vocals, guitar, bass, drums,
piano, other). We run it locally — no API calls required.
"""

import subprocess
import shutil
import logging
from pathlib import Path

logger = logging.getLogger(__name__)


def separate_audio(
    input_path: Path,
    output_dir: Path,
    stem: str = "vocals",
    model: str = "htdemucs_ft",
) -> Path:
    """
    Run Demucs on input_path and return the path to the requested stem.

    Args:
        input_path:  Path to input audio file (mp3/wav/flac).
        output_dir:  Directory where Demucs will write output stems.
        stem:        Which stem to return: vocals, guitar, bass, drums, other.
        model:       Demucs model name. htdemucs_ft supports 6 stems including
                     guitar and piano. htdemucs is the default 4-stem model.

    Returns:
        Path to the separated stem WAV file.

    Raises:
        FileNotFoundError: If Demucs is not installed.
        RuntimeError:      If separation fails.
    """
    # htdemucs_ft supports: vocals, drums, bass, guitar, piano, other
    # htdemucs supports:    vocals, drums, bass, other
    six_stem_models = {"htdemucs_ft", "htdemucs_6s"}
    if stem in ("guitar", "piano") and model not in six_stem_models:
        logger.warning(
            "Model %s does not support '%s' stem. Switching to htdemucs_ft.",
            model, stem
        )
        model = "htdemucs_ft"

    output_dir.mkdir(parents=True, exist_ok=True)

    logger.info("Running Demucs (model=%s, stem=%s) on %s", model, stem, input_path)

    cmd = [
        "python", "-m", "demucs",
        "--name", model,
        "--out", str(output_dir),
        "--two-stems", stem,   # Only separate one stem vs. rest (faster)
        str(input_path),
    ]

    # For 6-stem models we can't use --two-stems for guitar/piano,
    # so fall back to full separation when needed.
    if stem in ("guitar", "piano"):
        cmd = [
            "python", "-m", "demucs",
            "--name", model,
            "--out", str(output_dir),
            str(input_path),
        ]

    try:
        result = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            timeout=600,   # 10-minute hard timeout
        )
    except FileNotFoundError:
        raise FileNotFoundError(
            "Demucs not found. Install with: pip install demucs"
        )
    except subprocess.TimeoutExpired:
        raise RuntimeError("Demucs timed out after 10 minutes.")

    if result.returncode != 0:
        logger.error("Demucs stderr: %s", result.stderr)
        raise RuntimeError(f"Demucs failed (exit {result.returncode}): {result.stderr[-500:]}")

    # Demucs output structure:
    # output_dir / model / track_name / {vocals,drums,bass,...}.wav
    track_name = input_path.stem
    stem_path = output_dir / model / track_name / f"{stem}.wav"

    if not stem_path.exists():
        # Some Demucs versions name the folder differently — search for it
        stem_path = _find_stem_file(output_dir, stem)

    if stem_path is None or not stem_path.exists():
        raise RuntimeError(
            f"Expected stem file not found at {stem_path}. "
            "Check Demucs output directory."
        )

    logger.info("Separation complete: %s", stem_path)
    return stem_path


def _find_stem_file(output_dir: Path, stem: str) -> Path | None:
    """Search recursively for the stem WAV file in output_dir."""
    pattern = f"{stem}.wav"
    matches = list(output_dir.rglob(pattern))
    if matches:
        return matches[0]
    return None


def is_demucs_available() -> bool:
    """Check if Demucs is installed and importable."""
    try:
        result = subprocess.run(
            ["python", "-m", "demucs", "--help"],
            capture_output=True, timeout=10
        )
        return result.returncode == 0
    except Exception:
        return False
