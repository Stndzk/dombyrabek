from __future__ import annotations
"""
rendering/renderer.py — Generates dombyra tablature in text and PDF format.

Tab format:
  G | 0---7---0---5
  D | 2---5---2---3

Timing grid: each beat = TAB_CHARS_PER_BEAT characters.
"""

import logging
import math
from pathlib import Path
from dataclasses import dataclass, field
from typing import Optional

from config import (
    TAB_CHARS_PER_BEAT, DEFAULT_BPM, HIGH_FRET_WARNING, MAX_FRET,
    STRING_UPPER_MIDI, STRING_LOWER_MIDI,
)
from optimization.optimizer import OptimizedPosition
from mapping.mapper import STRING_UPPER, STRING_LOWER

logger = logging.getLogger(__name__)


@dataclass
class TabLine:
    """One line of the rendered tab (covers a time window)."""
    upper_line: str   # "G | ..."
    lower_line: str   # "D | ..."
    start_time: float
    end_time: float


@dataclass
class RenderedTab:
    """Complete rendered tablature output."""
    title: str
    artist: str = ""
    bpm: float = DEFAULT_BPM
    lines: list[TabLine] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)
    upper_label: str = "G"   # Standard tuning: upper string sounds D but labeled G
    lower_label: str = "D"   # Standard: lower string sounds G but labeled D

    def to_text(self) -> str:
        """Render full tab as plain text."""
        parts = []

        if self.title:
            parts.append(self.title)
            if self.artist:
                parts.append(f"by {self.artist}")
            parts.append(f"BPM: {self.bpm:.0f}")
            parts.append("")

        for warning in self.warnings:
            parts.append(f"⚠  {warning}")

        if self.warnings:
            parts.append("")

        for line in self.lines:
            parts.append(line.upper_line)
            parts.append(line.lower_line)
            parts.append("")

        return "\n".join(parts)


class TabRenderer:
    """
    Renders a sequence of OptimizedPosition into dombyra tablature.
    """

    BEATS_PER_LINE = 8          # Beats shown per tab line
    CHARS_PER_BEAT = TAB_CHARS_PER_BEAT

    def __init__(
        self,
        bpm: float = DEFAULT_BPM,
        upper_label: str = "G",
        lower_label: str = "D",
    ):
        self.bpm = bpm
        self.upper_label = upper_label
        self.lower_label = lower_label
        self.beat_duration = 60.0 / bpm  # seconds per beat

    def render(
        self,
        positions: list[OptimizedPosition],
        title: str = "",
        artist: str = "",
    ) -> RenderedTab:
        """
        Convert OptimizedPosition list to a RenderedTab.

        Strategy:
          1. Build a time grid (each cell = one 16th note).
          2. Place each note in the nearest grid cell.
          3. Render each grid cell to tab characters.
          4. Split into lines of BEATS_PER_LINE beats.
        """
        if not positions:
            return RenderedTab(title=title, artist=artist, bpm=self.bpm)

        # Determine total duration
        total_duration = max(
            p.note.offset for p in positions if p.position is not None
        )
        total_beats = total_duration / self.beat_duration
        # Grid resolution: 16th notes (4 per beat)
        grid_subdivisions = 4
        total_cells = math.ceil(total_beats * grid_subdivisions) + 4

        # Build grid: upper_grid[cell] = fret string or None
        upper_grid: list[Optional[str]] = [None] * total_cells
        lower_grid: list[Optional[str]] = [None] * total_cells

        warnings: list[str] = []
        high_fret_notes = 0

        for op in positions:
            if op.position is None:
                continue

            # Map onset time to grid cell
            beat = op.note.onset / self.beat_duration
            cell = int(round(beat * grid_subdivisions))
            cell = min(cell, total_cells - 1)

            fret_str = str(op.position.fret)
            if op.position.fret >= HIGH_FRET_WARNING:
                high_fret_notes += 1

            if op.position.string == STRING_UPPER:
                upper_grid[cell] = fret_str
            else:
                lower_grid[cell] = fret_str

        if high_fret_notes > 0:
            warnings.append(
                f"{high_fret_notes} note(s) use fret {HIGH_FRET_WARNING}+ — "
                "may be difficult to play. Consider transposing down."
            )

        # Build lines
        cells_per_line = self.BEATS_PER_LINE * grid_subdivisions
        lines: list[TabLine] = []

        for line_start in range(0, total_cells, cells_per_line):
            line_end = min(line_start + cells_per_line, total_cells)
            u_segment = upper_grid[line_start:line_end]
            l_segment = lower_grid[line_start:line_end]

            upper_str = self._render_segment(u_segment)
            lower_str = self._render_segment(l_segment)

            start_time = (line_start / grid_subdivisions) * self.beat_duration
            end_time = (line_end / grid_subdivisions) * self.beat_duration

            prefix_u = f"{self.upper_label} | "
            prefix_l = f"{self.lower_label} | "

            lines.append(TabLine(
                upper_line=prefix_u + upper_str,
                lower_line=prefix_l + lower_str,
                start_time=start_time,
                end_time=end_time,
            ))

        tab = RenderedTab(
            title=title,
            artist=artist,
            bpm=self.bpm,
            lines=lines,
            warnings=warnings,
            upper_label=self.upper_label,
            lower_label=self.lower_label,
        )

        logger.info(
            "Tab rendered: %d lines, %d warnings",
            len(lines), len(warnings)
        )
        return tab

    def _render_segment(self, grid: list[Optional[str]]) -> str:
        """
        Convert a grid segment to a tab string.
        Two-digit frets get one dash less to maintain alignment.
        """
        result = []
        i = 0
        while i < len(grid):
            cell = grid[i]
            if cell is not None:
                result.append(cell)
                # Fill remaining chars with dashes to maintain spacing
                gap = self.CHARS_PER_BEAT - len(cell)
                result.append("-" * max(0, gap))
            else:
                result.append("-" * self.CHARS_PER_BEAT)
            i += 1
        return "".join(result)


def export_pdf(
    tab: RenderedTab,
    output_path: Path,
    font_size: int = 11,
    title_font_size: int = 16,
) -> Path:
    """
    Export a RenderedTab to PDF using ReportLab.

    Args:
        tab:         RenderedTab object to render.
        output_path: Path where the PDF will be written.
        font_size:   Tab text font size.

    Returns:
        Path to the written PDF.
    """
    try:
        from reportlab.lib.pagesizes import A4
        from reportlab.lib.units import cm
        from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
        from reportlab.lib.colors import HexColor, black, red, orange
        from reportlab.platypus import (
            SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, HRFlowable
        )
        from reportlab.lib.enums import TA_CENTER, TA_LEFT
    except ImportError:
        raise ImportError("ReportLab not installed. Run: pip install reportlab")

    doc = SimpleDocTemplate(
        str(output_path),
        pagesize=A4,
        rightMargin=2 * cm,
        leftMargin=2 * cm,
        topMargin=2 * cm,
        bottomMargin=2 * cm,
    )

    styles = getSampleStyleSheet()

    title_style = ParagraphStyle(
        "TitleStyle",
        parent=styles["Heading1"],
        fontSize=title_font_size,
        textColor=HexColor("#1a1a2e"),
        spaceAfter=6,
    )
    subtitle_style = ParagraphStyle(
        "SubtitleStyle",
        parent=styles["Normal"],
        fontSize=10,
        textColor=HexColor("#555555"),
        spaceAfter=12,
    )
    tab_style = ParagraphStyle(
        "TabStyle",
        parent=styles["Code"],
        fontSize=font_size,
        fontName="Courier",
        leading=font_size * 1.4,
        textColor=HexColor("#1a1a1a"),
        spaceAfter=2,
    )
    warning_style = ParagraphStyle(
        "WarningStyle",
        parent=styles["Normal"],
        fontSize=9,
        textColor=HexColor("#c0392b"),
        spaceAfter=4,
    )

    story = []

    # Title block
    if tab.title:
        story.append(Paragraph(tab.title, title_style))
    if tab.artist:
        story.append(Paragraph(f"by {tab.artist}", subtitle_style))
    story.append(Paragraph(
        f"BPM: {tab.bpm:.0f}  |  Dombyra Tablature",
        subtitle_style
    ))
    story.append(HRFlowable(width="100%", thickness=1, color=HexColor("#cccccc")))
    story.append(Spacer(1, 0.3 * cm))

    # Warnings
    for warning in tab.warnings:
        story.append(Paragraph(f"⚠ {warning}", warning_style))
    if tab.warnings:
        story.append(Spacer(1, 0.2 * cm))

    # Tab lines
    for line in tab.lines:
        story.append(Paragraph(line.upper_line, tab_style))
        story.append(Paragraph(line.lower_line, tab_style))
        story.append(Spacer(1, 0.3 * cm))

    # Footer note
    story.append(HRFlowable(width="100%", thickness=0.5, color=HexColor("#eeeeee")))
    story.append(Spacer(1, 0.2 * cm))
    story.append(Paragraph(
        "Generated by Dombyra Tablature Generator",
        ParagraphStyle("Footer", parent=styles["Normal"],
                       fontSize=8, textColor=HexColor("#aaaaaa"))
    ))

    doc.build(story)
    logger.info("PDF exported to %s", output_path)
    return output_path


def tab_to_json(
    tab: RenderedTab,
    positions: list[OptimizedPosition],
) -> dict:
    """
    Serialize tab and positions to JSON-compatible dict for the frontend.
    Includes per-note timing data for animated playback.
    """
    notes_data = []
    for op in positions:
        if op.position is None:
            continue
        notes_data.append({
            "pitch": op.note.pitch,
            "onset": op.note.onset,
            "offset": op.note.offset,
            "velocity": op.note.velocity,
            "string": op.position.string,
            "fret": op.position.fret,
            "isOpen": op.position.is_open,
            "highFretWarning": op.position.high_fret_warning,
        })

    return {
        "title": tab.title,
        "artist": tab.artist,
        "bpm": tab.bpm,
        "warnings": tab.warnings,
        "upperLabel": tab.upper_label,
        "lowerLabel": tab.lower_label,
        "lines": [
            {
                "upper": line.upper_line,
                "lower": line.lower_line,
                "startTime": line.start_time,
                "endTime": line.end_time,
            }
            for line in tab.lines
        ],
        "notes": notes_data,
    }
