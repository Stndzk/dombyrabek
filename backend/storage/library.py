from __future__ import annotations
"""
storage/library.py — Local song library management.

Songs are stored as JSON files in LIBRARY_DIR.
Each entry contains metadata + the rendered tab JSON.
"""

import json
import uuid
import logging
from datetime import datetime
from pathlib import Path
from dataclasses import dataclass, asdict, field
from typing import Optional

from config import LIBRARY_DIR

logger = logging.getLogger(__name__)


@dataclass
class SongEntry:
    """Metadata + tab data for a stored song."""
    id: str
    title: str
    artist: str
    source: str                    # "upload", "midi", "youtube"
    source_url: str = ""           # YouTube URL if applicable
    instrument: str = "vocals"
    mode: str = "full"
    bpm: float = 120.0
    transpose: int = 0
    upper_tuning: int = 50         # MIDI of open upper string
    lower_tuning: int = 55         # MIDI of open lower string
    created_at: str = ""
    duration_seconds: float = 0.0
    note_count: int = 0
    high_fret_count: int = 0
    tab_json: dict = field(default_factory=dict)
    warnings: list[str] = field(default_factory=list)

    def to_list_item(self) -> dict:
        """Return a lightweight summary (no full tab data) for the library list."""
        return {
            "id": self.id,
            "title": self.title,
            "artist": self.artist,
            "source": self.source,
            "source_url": self.source_url,
            "instrument": self.instrument,
            "mode": self.mode,
            "bpm": self.bpm,
            "created_at": self.created_at,
            "duration_seconds": self.duration_seconds,
            "note_count": self.note_count,
            "high_fret_count": self.high_fret_count,
            "warnings": self.warnings,
        }


class SongLibrary:
    """
    File-based song library.
    Each song stored as JSON at LIBRARY_DIR/{id}.json
    """

    def __init__(self, library_dir: Path = LIBRARY_DIR):
        self.library_dir = library_dir
        self.library_dir.mkdir(parents=True, exist_ok=True)

    def save(self, entry: SongEntry) -> SongEntry:
        """Persist a SongEntry to disk."""
        if not entry.id:
            entry.id = str(uuid.uuid4())
        if not entry.created_at:
            entry.created_at = datetime.utcnow().isoformat()

        path = self.library_dir / f"{entry.id}.json"
        with open(path, "w", encoding="utf-8") as f:
            json.dump(asdict(entry), f, ensure_ascii=False, indent=2)

        logger.info("Saved song '%s' (%s) to library", entry.title, entry.id)
        return entry

    def get(self, song_id: str) -> Optional[SongEntry]:
        """Retrieve a SongEntry by ID. Returns None if not found."""
        path = self.library_dir / f"{song_id}.json"
        if not path.exists():
            return None
        try:
            with open(path, "r", encoding="utf-8") as f:
                data = json.load(f)
            return SongEntry(**data)
        except Exception as e:
            logger.error("Failed to load song %s: %s", song_id, e)
            return None

    def list_all(self) -> list[dict]:
        """Return list summaries for all songs in the library."""
        entries = []
        for path in sorted(
            self.library_dir.glob("*.json"),
            key=lambda p: p.stat().st_mtime,
            reverse=True,
        ):
            try:
                with open(path, "r", encoding="utf-8") as f:
                    data = json.load(f)
                entry = SongEntry(**data)
                entries.append(entry.to_list_item())
            except Exception as e:
                logger.warning("Skipping corrupt library entry %s: %s", path.name, e)

        return entries

    def delete(self, song_id: str) -> bool:
        """Delete a song entry. Returns True if deleted, False if not found."""
        path = self.library_dir / f"{song_id}.json"
        if path.exists():
            path.unlink()
            logger.info("Deleted song %s from library", song_id)
            return True
        return False

    def exists(self, song_id: str) -> bool:
        return (self.library_dir / f"{song_id}.json").exists()
