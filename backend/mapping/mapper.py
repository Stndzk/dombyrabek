from __future__ import annotations
"""
mapping/mapper.py — Maps MIDI note pitches to dombyra string+fret positions.
Config values are loaded lazily so changes to config.py are always picked up.
"""

import logging
from dataclasses import dataclass
from typing import Optional

logger = logging.getLogger(__name__)

STRING_UPPER = "upper"
STRING_LOWER = "lower"


@dataclass
class FretPosition:
    string: str
    fret: int
    pitch: int
    is_open: bool = False

    @property
    def high_fret_warning(self) -> bool:
        from config import HIGH_FRET_WARNING
        return self.fret >= HIGH_FRET_WARNING


@dataclass
class ChordPosition:
    upper: Optional[FretPosition]
    lower: Optional[FretPosition]
    time: float = 0.0

    @property
    def is_chord(self) -> bool:
        return self.upper is not None and self.lower is not None

    @property
    def has_high_fret(self) -> bool:
        u = self.upper and self.upper.high_fret_warning
        l = self.lower and self.lower.high_fret_warning
        return bool(u or l)


class DombyraMapper:
    def __init__(
        self,
        upper_tuning: int = None,
        lower_tuning: int = None,
        transpose: int = 0,
        mode: str = "full",
    ):
        # Lazy import so config.py changes are always reflected
        from config import STRING_UPPER_MIDI, STRING_LOWER_MIDI
        self.upper_tuning = (upper_tuning if upper_tuning is not None else STRING_UPPER_MIDI) + transpose
        self.lower_tuning = (lower_tuning if lower_tuning is not None else STRING_LOWER_MIDI) + transpose
        self.transpose = transpose
        self.mode = mode
        logger.info("DombyraMapper: upper=%d lower=%d mode=%s", self.upper_tuning, self.lower_tuning, self.mode)

    def get_positions_for_pitch(self, pitch: int) -> list[FretPosition]:
        from config import MAX_FRET
        positions = []
        upper_fret = pitch - self.upper_tuning
        if 0 <= upper_fret <= MAX_FRET:
            positions.append(FretPosition(string=STRING_UPPER, fret=upper_fret, pitch=pitch, is_open=(upper_fret == 0)))
        lower_fret = pitch - self.lower_tuning
        if 0 <= lower_fret <= MAX_FRET:
            positions.append(FretPosition(string=STRING_LOWER, fret=lower_fret, pitch=pitch, is_open=(lower_fret == 0)))
        return positions

    def check_auto_transpose(self, notes: list) -> int:
        from config import AUTO_TRANSPOSE_THRESHOLD
        if not notes:
            return 0
        out_of_range = sum(1 for n in notes if not self.get_positions_for_pitch(n.pitch))
        ratio = out_of_range / len(notes)
        if ratio <= AUTO_TRANSPOSE_THRESHOLD:
            return 0
        best_transpose = 0
        best_coverage = 0.0
        for t in range(-24, 25):
            covered = sum(1 for n in notes if self._has_position(n.pitch + t))
            coverage = covered / len(notes)
            if coverage > best_coverage:
                best_coverage = coverage
                best_transpose = t
        logger.info("Auto-transpose: %+d semitones (%.1f%% coverage)", best_transpose, best_coverage * 100)
        return best_transpose

    def _has_position(self, pitch: int) -> bool:
        from config import MAX_FRET
        return (0 <= pitch - self.upper_tuning <= MAX_FRET) or (0 <= pitch - self.lower_tuning <= MAX_FRET)

    def map_notes(self, notes: list) -> list[list[FretPosition]]:
        result = []
        for note in notes:
            positions = self.get_positions_for_pitch(note.pitch)
            if self.mode == "solo":
                upper_positions = [p for p in positions if p.string == STRING_UPPER]
                if upper_positions:
                    positions = upper_positions
            elif self.mode == "traditional":
                lower_positions = [p for p in positions if p.string == STRING_LOWER]
                if lower_positions:
                    positions = lower_positions
            elif self.mode == "beginner":
                open_positions = [p for p in positions if p.is_open]
                low_positions = [p for p in positions if p.fret <= 5]
                if open_positions:
                    positions = open_positions
                elif low_positions:
                    positions = low_positions
            result.append(positions)
        return result

    def filter_valid_chords(self, upper_pos: FretPosition, lower_pos: FretPosition) -> bool:
        from config import allowed_lower_range
        lo, hi = allowed_lower_range(upper_pos.fret)
        return lo <= lower_pos.fret <= hi


def analyze_range_coverage(notes: list, mapper: DombyraMapper) -> dict:
    total = len(notes)
    if total == 0:
        return {"total": 0, "covered": 0, "ratio": 1.0, "high_fret_count": 0}
    covered = 0
    high_fret_count = 0
    for note in notes:
        positions = mapper.get_positions_for_pitch(note.pitch)
        if positions:
            covered += 1
            if any(p.high_fret_warning for p in positions):
                high_fret_count += 1
    return {"total": total, "covered": covered, "ratio": covered / total, "high_fret_count": high_fret_count}