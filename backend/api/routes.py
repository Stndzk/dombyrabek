from __future__ import annotations
"""
api/routes.py — FastAPI route handlers for the Dombyra Tab Generator.

Endpoints:
  POST /upload           Upload MP3 or MIDI file
  POST /youtube          Submit YouTube URL for download + processing
  POST /process          Run full pipeline on uploaded file
  GET  /library          List all saved songs
  GET  /library/{id}     Get full tab data for a song
  DELETE /library/{id}   Delete a song
  GET  /export/pdf/{id}  Download PDF tab
  GET  /export/txt/{id}  Download plain text tab
  GET  /status/{job_id}  Check async job status
"""

import uuid
import asyncio
import logging
import subprocess
from pathlib import Path
from typing import Optional

from fastapi import APIRouter, UploadFile, File, HTTPException, BackgroundTasks
from fastapi.responses import FileResponse, JSONResponse
from pydantic import BaseModel

from config import (
    UPLOAD_DIR, OUTPUT_DIR, LIBRARY_DIR,
    STRING_UPPER_MIDI, STRING_LOWER_MIDI,
    DEFAULT_BPM, MODES,
    BASIC_PITCH_ONSET_THRESHOLD, BASIC_PITCH_FRAME_THRESHOLD,
    BASIC_PITCH_MIN_NOTE_LENGTH, BASIC_PITCH_MIN_FREQUENCY, BASIC_PITCH_MAX_FREQUENCY,
)
from transcription.transcriber import (
    transcribe_audio, transcribe_midi,
    quantize_to_semitones, reduce_polyphony,
)
from separation.separator import separate_audio, is_demucs_available
from mapping.mapper import DombyraMapper, analyze_range_coverage
from optimization.optimizer import optimize_sequence
from rendering.renderer import TabRenderer, export_pdf, tab_to_json
from storage.library import SongLibrary, SongEntry

logger = logging.getLogger(__name__)
router = APIRouter()
library = SongLibrary()

# ── In-memory job status tracker ─────────────────────────────────────────────
# In production this would be Redis/Celery; here we use a simple dict
_jobs: dict[str, dict] = {}

ALLOWED_AUDIO_EXTENSIONS = {".mp3", ".wav", ".flac", ".ogg", ".m4a"}
ALLOWED_MIDI_EXTENSIONS = {".mid", ".midi"}


# ── Request / Response Models ──────────────────────────────────────────────────

class ProcessRequest(BaseModel):
    file_id: str                         # ID from /upload response
    instrument: str = "vocals"
    mode: str = "full"
    transpose: int = 0
    upper_tuning: int = STRING_UPPER_MIDI
    lower_tuning: int = STRING_LOWER_MIDI
    bpm: float = DEFAULT_BPM
    title: str = ""
    artist: str = ""
    save_to_library: bool = True


class YoutubeRequest(BaseModel):
    url: str
    instrument: str = "vocals"
    mode: str = "full"
    transpose: int = 0
    title: str = ""
    artist: str = ""
    save_to_library: bool = True


# ── Helpers ───────────────────────────────────────────────────────────────────

def _set_job_status(job_id: str, status: str, progress: int = 0, error: str = "", result: dict = None):
    _jobs[job_id] = {
        "job_id": job_id,
        "status": status,          # queued | running | done | error
        "progress": progress,      # 0–100
        "error": error,
        "result": result or {},
    }


async def _run_pipeline(
    job_id: str,
    audio_path: Path,
    is_midi: bool,
    instrument: str,
    mode: str,
    transpose: int,
    upper_tuning: int,
    lower_tuning: int,
    bpm: float,
    title: str,
    artist: str,
    save_to_library: bool,
):
    """
    Full async pipeline: separate → transcribe → map → optimize → render.
    Updates _jobs[job_id] throughout.
    """
    try:
        _set_job_status(job_id, "running", 5)

        # ── Step 1: Source separation (skip for MIDI) ──────────────────────
        if not is_midi:
            if is_demucs_available():
                _set_job_status(job_id, "running", 10)
                logger.info("[%s] Running Demucs separation (%s)", job_id, instrument)
                sep_dir = OUTPUT_DIR / job_id / "separated"
                # Run in executor to avoid blocking
                loop = asyncio.get_event_loop()
                stem_path = await loop.run_in_executor(
                    None,
                    lambda: separate_audio(audio_path, sep_dir, stem=instrument)
                )
                transcription_input = stem_path
            else:
                logger.warning("[%s] Demucs not available — using raw audio", job_id)
                transcription_input = audio_path
        else:
            transcription_input = audio_path

        _set_job_status(job_id, "running", 35)

        # ── Step 2: Transcription ──────────────────────────────────────────
        logger.info("[%s] Transcribing audio", job_id)
        loop = asyncio.get_event_loop()

        if is_midi:
            notes = await loop.run_in_executor(
                None, lambda: transcribe_midi(transcription_input)
            )
        else:
            notes = await loop.run_in_executor(
                None,
                lambda: transcribe_audio(
                    transcription_input,
                    onset_threshold=BASIC_PITCH_ONSET_THRESHOLD,
                    frame_threshold=BASIC_PITCH_FRAME_THRESHOLD,
                    min_note_length=BASIC_PITCH_MIN_NOTE_LENGTH,
                    min_freq=BASIC_PITCH_MIN_FREQUENCY,
                    max_freq=BASIC_PITCH_MAX_FREQUENCY,
                )
            )

        _set_job_status(job_id, "running", 55)

        # ── Step 3: Quantize and reduce polyphony ──────────────────────────
        notes = quantize_to_semitones(notes)
        notes = reduce_polyphony(notes, max_voices=1 if mode == "solo" else 2)

        # ── Step 4: Auto-transpose check ───────────────────────────────────
        mapper = DombyraMapper(
            upper_tuning=upper_tuning,
            lower_tuning=lower_tuning,
            transpose=transpose,
            mode=mode,
        )
        auto_t = mapper.check_auto_transpose(notes)
        if auto_t != 0 and transpose == 0:
            logger.info("[%s] Applying auto-transpose: %+d", job_id, auto_t)
            transpose += auto_t
            mapper = DombyraMapper(
                upper_tuning=upper_tuning,
                lower_tuning=lower_tuning,
                transpose=transpose,
                mode=mode,
            )

        _set_job_status(job_id, "running", 65)

        # ── Step 5: Map notes to fret positions ────────────────────────────
        note_positions = mapper.map_notes(notes)
        coverage = analyze_range_coverage(notes, mapper)
        logger.info(
            "[%s] Coverage: %.1f%% (%d/%d notes)",
            job_id, coverage["ratio"] * 100, coverage["covered"], coverage["total"]
        )

        _set_job_status(job_id, "running", 75)

        # ── Step 6: DP fingering optimization ──────────────────────────────
        optimized = optimize_sequence(note_positions, notes, mode=mode)

        _set_job_status(job_id, "running", 85)

        # ── Step 7: Render tab ─────────────────────────────────────────────
        renderer = TabRenderer(bpm=bpm)
        tab = renderer.render(optimized, title=title, artist=artist)
        tab_json = tab_to_json(tab, optimized)

        # ── Step 8: Export PDF ──────────────────────────────────────────────
        pdf_path = OUTPUT_DIR / job_id / "tab.pdf"
        pdf_path.parent.mkdir(parents=True, exist_ok=True)
        export_pdf(tab, pdf_path)

        _set_job_status(job_id, "running", 95)

        # ── Step 9: Save to library ────────────────────────────────────────
        song_id = job_id
        if save_to_library:
            entry = SongEntry(
                id=song_id,
                title=title or audio_path.stem,
                artist=artist,
                source="midi" if is_midi else "upload",
                instrument=instrument,
                mode=mode,
                bpm=bpm,
                transpose=transpose,
                upper_tuning=upper_tuning,
                lower_tuning=lower_tuning,
                duration_seconds=notes[-1].offset if notes else 0.0,
                note_count=len(notes),
                high_fret_count=coverage.get("high_fret_count", 0),
                tab_json=tab_json,
                warnings=tab.warnings,
            )
            library.save(entry)

        _set_job_status(job_id, "done", 100, result={
            "song_id": song_id,
            "tab": tab_json,
            "coverage": coverage,
            "transpose_applied": transpose,
            "note_count": len(notes),
        })
        logger.info("[%s] Pipeline complete", job_id)

    except Exception as e:
        logger.exception("[%s] Pipeline failed: %s", job_id, e)
        _set_job_status(job_id, "error", error=str(e))


# ── Routes ─────────────────────────────────────────────────────────────────────

@router.post("/upload")
async def upload_file(file: UploadFile = File(...)):
    """
    Upload an MP3 or MIDI file. Returns a file_id for use with /process.
    """
    suffix = Path(file.filename).suffix.lower()
    if suffix not in ALLOWED_AUDIO_EXTENSIONS | ALLOWED_MIDI_EXTENSIONS:
        raise HTTPException(
            status_code=400,
            detail=f"Unsupported file type: {suffix}. "
                   f"Allowed: {ALLOWED_AUDIO_EXTENSIONS | ALLOWED_MIDI_EXTENSIONS}"
        )

    file_id = str(uuid.uuid4())
    save_path = UPLOAD_DIR / f"{file_id}{suffix}"

    with open(save_path, "wb") as f:
        content = await file.read()
        f.write(content)

    logger.info("Uploaded file: %s → %s", file.filename, save_path)
    return {
        "file_id": file_id,
        "filename": file.filename,
        "size_bytes": len(content),
        "is_midi": suffix in ALLOWED_MIDI_EXTENSIONS,
    }


@router.post("/process")
async def process_file(request: ProcessRequest, background_tasks: BackgroundTasks):
    """
    Start the full pipeline on an uploaded file.
    Returns a job_id immediately; poll /status/{job_id} for progress.
    """
    # Find uploaded file
    audio_path = None
    is_midi = False
    for ext in ALLOWED_AUDIO_EXTENSIONS | ALLOWED_MIDI_EXTENSIONS:
        candidate = UPLOAD_DIR / f"{request.file_id}{ext}"
        if candidate.exists():
            audio_path = candidate
            is_midi = ext in ALLOWED_MIDI_EXTENSIONS
            break

    if audio_path is None:
        raise HTTPException(status_code=404, detail=f"File not found for ID: {request.file_id}")

    if request.mode not in MODES:
        raise HTTPException(status_code=400, detail=f"Invalid mode. Choose from: {list(MODES.keys())}")

    job_id = request.file_id  # Reuse file_id as job_id for simplicity
    _set_job_status(job_id, "queued", 0)

    background_tasks.add_task(
        _run_pipeline,
        job_id=job_id,
        audio_path=audio_path,
        is_midi=is_midi,
        instrument=request.instrument,
        mode=request.mode,
        transpose=request.transpose,
        upper_tuning=request.upper_tuning,
        lower_tuning=request.lower_tuning,
        bpm=request.bpm,
        title=request.title,
        artist=request.artist,
        save_to_library=request.save_to_library,
    )

    return {"job_id": job_id, "status": "queued"}


@router.post("/youtube")
async def process_youtube(request: YoutubeRequest, background_tasks: BackgroundTasks):
    """
    Download audio from a YouTube URL using yt-dlp, then run the pipeline.
    """
    job_id = str(uuid.uuid4())
    _set_job_status(job_id, "queued", 0)

    async def _download_and_process():
        try:
            _set_job_status(job_id, "running", 5)
            logger.info("[%s] Downloading YouTube: %s", job_id, request.url)

            output_template = str(UPLOAD_DIR / f"{job_id}.%(ext)s")
            cmd = [
                "yt-dlp",
                "--extract-audio",
                "--audio-format", "mp3",
                "--audio-quality", "0",
                "--output", output_template,
                request.url,
            ]

            result = subprocess.run(cmd, capture_output=True, text=True, timeout=300)
            if result.returncode != 0:
                raise RuntimeError(f"yt-dlp failed: {result.stderr[-300:]}")

            audio_path = UPLOAD_DIR / f"{job_id}.mp3"
            if not audio_path.exists():
                raise FileNotFoundError("yt-dlp download produced no output file")

            _set_job_status(job_id, "running", 15)

            await _run_pipeline(
                job_id=job_id,
                audio_path=audio_path,
                is_midi=False,
                instrument=request.instrument,
                mode=request.mode,
                transpose=0,
                upper_tuning=STRING_UPPER_MIDI,
                lower_tuning=STRING_LOWER_MIDI,
                bpm=DEFAULT_BPM,
                title=request.title,
                artist=request.artist,
                save_to_library=request.save_to_library,
            )
        except Exception as e:
            logger.exception("[%s] YouTube pipeline failed: %s", job_id, e)
            _set_job_status(job_id, "error", error=str(e))

    background_tasks.add_task(_download_and_process)
    return {"job_id": job_id, "status": "queued"}


@router.get("/status/{job_id}")
async def get_job_status(job_id: str):
    """Poll processing status."""
    if job_id not in _jobs:
        raise HTTPException(status_code=404, detail="Job not found")
    return _jobs[job_id]


@router.get("/library")
async def list_library():
    """List all songs in the local library."""
    return {"songs": library.list_all()}


@router.get("/library/{song_id}")
async def get_song(song_id: str):
    """Get full tab data for a library song."""
    entry = library.get(song_id)
    if not entry:
        raise HTTPException(status_code=404, detail="Song not found")
    return {
        "metadata": entry.to_list_item(),
        "tab": entry.tab_json,
    }


@router.delete("/library/{song_id}")
async def delete_song(song_id: str):
    """Delete a song from the library."""
    deleted = library.delete(song_id)
    if not deleted:
        raise HTTPException(status_code=404, detail="Song not found")
    return {"deleted": True, "song_id": song_id}


@router.get("/export/pdf/{song_id}")
async def export_pdf_endpoint(song_id: str):
    """Download the PDF tab for a song."""
    # Check if PDF already generated
    pdf_path = OUTPUT_DIR / song_id / "tab.pdf"
    if not pdf_path.exists():
        # Regenerate from library entry
        entry = library.get(song_id)
        if not entry:
            raise HTTPException(status_code=404, detail="Song not found")

        # Rebuild RenderedTab from stored JSON to regenerate PDF
        from rendering.renderer import RenderedTab, TabLine
        tab = RenderedTab(
            title=entry.title,
            artist=entry.artist,
            bpm=entry.bpm,
            warnings=entry.tab_json.get("warnings", []),
        )
        for line_data in entry.tab_json.get("lines", []):
            tab.lines.append(TabLine(
                upper_line=line_data["upper"],
                lower_line=line_data["lower"],
                start_time=line_data["startTime"],
                end_time=line_data["endTime"],
            ))

        pdf_path.parent.mkdir(parents=True, exist_ok=True)
        export_pdf(tab, pdf_path)

    filename = f"{song_id}_dombyra_tab.pdf"
    return FileResponse(str(pdf_path), media_type="application/pdf", filename=filename)


@router.get("/export/txt/{song_id}")
async def export_txt_endpoint(song_id: str):
    """Download plain text tab for a song."""
    entry = library.get(song_id)
    if not entry:
        raise HTTPException(status_code=404, detail="Song not found")

    from rendering.renderer import RenderedTab, TabLine
    tab = RenderedTab(
        title=entry.title,
        artist=entry.artist,
        bpm=entry.bpm,
        warnings=entry.tab_json.get("warnings", []),
    )
    for line_data in entry.tab_json.get("lines", []):
        tab.lines.append(TabLine(
            upper_line=line_data["upper"],
            lower_line=line_data["lower"],
            start_time=line_data["startTime"],
            end_time=line_data["endTime"],
        ))

    txt_path = OUTPUT_DIR / song_id / "tab.txt"
    txt_path.parent.mkdir(parents=True, exist_ok=True)
    txt_path.write_text(tab.to_text(), encoding="utf-8")

    filename = f"{song_id}_dombyra_tab.txt"
    return FileResponse(str(txt_path), media_type="text/plain", filename=filename)


@router.get("/health")
async def health_check():
    """System health check."""
    return {
        "status": "ok",
        "demucs_available": is_demucs_available(),
        "library_count": len(library.list_all()),
    }
