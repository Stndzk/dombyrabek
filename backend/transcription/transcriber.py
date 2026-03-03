from __future__ import annotations
"""
transcription/transcriber.py — Pitch transcription using Spotify's Basic Pitch.

Converts audio (WAV/MP3) to a sequence of MIDI-note events with onset/offset
times and pitches. Also handles MIDI files directly via pretty_midi.
"""

import logging
from pathlib import Path
from dataclasses import dataclass, field

import numpy as np
import pretty_midi

logger = logging.getLogger(__name__)


@dataclass
class NoteEvent:
    """A single note event in the transcription."""
    pitch: int          # MIDI note number (0–127)
    onset: float        # Start time in seconds
    offset: float       # End time in seconds
    velocity: int = 64  # MIDI velocity (0–127)
    confidence: float = 1.0

    @property
    def duration(self) -> float:
        return self.offset - self.onset

    @property
    def frequency(self) -> float:
        return 440.0 * (2 ** ((self.pitch - 69) / 12))


def transcribe_audio(
    audio_path: Path,
    onset_threshold: float = 0.5,
    frame_threshold: float = 0.3,
    min_note_length: float = 0.05,
    min_freq: float = 65.0,
    max_freq: float = 2093.0,
) -> list[NoteEvent]:
    """
    Transcribe an audio file to note events using Basic Pitch.

    Args:
        audio_path:       Path to WAV/MP3 audio file.
        onset_threshold:  Onset detection sensitivity (0–1).
        frame_threshold:  Frame-level pitch sensitivity (0–1).
        min_note_length:  Minimum note duration in seconds.
        min_freq:         Minimum pitch frequency to detect.
        max_freq:         Maximum pitch frequency to detect.

    Returns:
        List of NoteEvent sorted by onset time.
    """
    try:
        from basic_pitch.inference import predict
        from basic_pitch import ICASSP_2022_MODEL_PATH
    except ImportError:
        raise ImportError(
            "Basic Pitch not installed. Run: pip install basic-pitch"
        )

    logger.info("Transcribing audio with Basic Pitch: %s", audio_path)

    model_output, midi_data, note_events = predict(
        str(audio_path),
        onset_threshold=onset_threshold,
        frame_threshold=frame_threshold,
        minimum_note_length=min_note_length,
        minimum_frequency=min_freq,
        maximum_frequency=max_freq,
        melodia_trick=True,
    )

    notes: list[NoteEvent] = []
    for note in note_events:
        # note_events format: (onset_s, offset_s, pitch_midi, amplitude, pitch_bends)
        onset_s, offset_s, pitch, amplitude, *_ = note
        notes.append(NoteEvent(
            pitch=int(pitch),
            onset=float(onset_s),
            offset=float(offset_s),
            velocity=int(min(127, amplitude * 127)),
            confidence=float(amplitude),
        ))

    notes.sort(key=lambda n: n.onset)
    logger.info("Transcription complete: %d notes detected", len(notes))
    return notes


def transcribe_midi(midi_path: Path) -> list[NoteEvent]:
    """
    Parse a MIDI file using pretty_midi and return NoteEvent list.
    Merges all instruments (except drums) into a single sequence.

    Args:
        midi_path: Path to .mid or .midi file.

    Returns:
        List of NoteEvent sorted by onset time.
    """
    logger.info("Parsing MIDI file: %s", midi_path)
    pm = pretty_midi.PrettyMIDI(str(midi_path))

    notes: list[NoteEvent] = []
    for instrument in pm.instruments:
        if instrument.is_drum:
            continue
        for note in instrument.notes:
            notes.append(NoteEvent(
                pitch=note.pitch,
                onset=note.start,
                offset=note.end,
                velocity=note.velocity,
                confidence=1.0,
            ))

    notes.sort(key=lambda n: n.onset)
    logger.info("MIDI parsed: %d notes from %d instruments", len(notes), len(pm.instruments))
    return notes


def quantize_to_semitones(notes: list[NoteEvent]) -> list[NoteEvent]:
    """
    Ensure all notes have integer MIDI pitch values (no microtonal drift).
    Basic Pitch can return fractional pitches if pitch bends are detected.
    """
    for note in notes:
        note.pitch = int(round(note.pitch))
    return notes


def reduce_polyphony(notes: list[NoteEvent], max_voices: int = 2) -> list[NoteEvent]:
    """
    Reduce simultaneous notes to at most max_voices (default 2 for dombyra).
    Strategy:
      - Keep highest pitch as melody note.
      - Keep one harmony note closest to the melody.
      - Discard all others.

    Args:
        notes:       Time-sorted NoteEvent list.
        max_voices:  Maximum simultaneous notes allowed.

    Returns:
        Filtered NoteEvent list.
    """
    if not notes:
        return []

    # Group overlapping notes by time slices using a sweep
    # Build time-indexed groups using onset/offset overlap
    result: list[NoteEvent] = []
    active: list[NoteEvent] = []

    # Sort by onset
    sorted_notes = sorted(notes, key=lambda n: n.onset)

    # Use a simple greedy grouping: collect notes within 50ms onset window
    ONSET_WINDOW = 0.05

    i = 0
    while i < len(sorted_notes):
        group = [sorted_notes[i]]
        j = i + 1
        while j < len(sorted_notes) and sorted_notes[j].onset - sorted_notes[i].onset < ONSET_WINDOW:
            group.append(sorted_notes[j])
            j += 1

        if len(group) <= max_voices:
            result.extend(group)
        else:
            # Keep melody (highest pitch)
            group.sort(key=lambda n: n.pitch, reverse=True)
            melody = group[0]
            result.append(melody)

            if max_voices >= 2:
                # Find harmony closest to melody in pitch
                harmony = min(group[1:], key=lambda n: abs(n.pitch - melody.pitch))
                result.append(harmony)

        i = j

    result.sort(key=lambda n: n.onset)
    return result
