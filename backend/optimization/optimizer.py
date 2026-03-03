from __future__ import annotations
"""
optimization/optimizer.py — Dynamic programming fingering optimization.

Finds the globally optimal sequence of fret positions across all notes,
balancing melody faithfulness, playability, and hand comfort.

Cost function weights (from spec):
  1. Faithfulness to melody (highest priority)
  2. Playability comfort
  3. Minimal hand movement
  4. Traditional dombyra style bias
  5. Open string preference (small bonus)
"""

import math
import logging
from dataclasses import dataclass
from typing import Optional

from config import (
    MAX_FRET, HIGH_FRET_WARNING,
    COST_FRET_JUMP, COST_HIGH_FRET_BASE, COST_HIGH_FRET_PER_FRET,
    COST_STRETCH, BONUS_OPEN_STRING,
    allowed_lower_range,
)
from mapping.mapper import FretPosition, STRING_UPPER, STRING_LOWER
from transcription.transcriber import NoteEvent

logger = logging.getLogger(__name__)

# Infinity sentinel for DP
INF = float("inf")


@dataclass
class OptimizedPosition:
    """Result of DP optimization for one note in the sequence."""
    note: NoteEvent
    position: Optional[FretPosition]   # None = note is unplayable/skipped
    total_cost: float = 0.0


def position_cost(pos: FretPosition, mode: str = "full") -> float:
    """
    Static cost of a single fret position (independent of neighbors).
    Lower is better.
    """
    cost = 0.0

    # High fret penalty
    if pos.fret >= HIGH_FRET_WARNING:
        excess = pos.fret - HIGH_FRET_WARNING
        cost += COST_HIGH_FRET_BASE + (excess * COST_HIGH_FRET_PER_FRET)

    # Open string bonus
    if pos.is_open:
        cost += BONUS_OPEN_STRING  # negative = reward

    # Traditional mode: reward lower string
    if mode == "traditional" and pos.string == STRING_LOWER:
        cost -= 1.0

    # Beginner mode: reward low frets
    if mode == "beginner":
        cost += pos.fret * 0.3

    return cost


def transition_cost(
    prev: Optional[FretPosition],
    curr: Optional[FretPosition],
    mode: str = "full",
) -> float:
    """
    Cost of moving from prev position to curr position.
    Penalizes large fret jumps and hand stretches.
    """
    if prev is None or curr is None:
        return 0.0

    # Fret jump distance (same string)
    if prev.string == curr.string:
        jump = abs(curr.fret - prev.fret)
        return jump * COST_FRET_JUMP

    # Cross-string: penalize large pitch gaps that require awkward hand position
    fret_diff = abs(curr.fret - prev.fret)
    return fret_diff * COST_FRET_JUMP * 0.5  # Cross-string jumps slightly cheaper


def chord_stretch_cost(
    upper: FretPosition,
    lower: FretPosition,
) -> float:
    """
    Penalty for stretching fingers across strings within a chord.
    Uses the allowed_lower_range spec to determine comfort.
    """
    lo, hi = allowed_lower_range(upper.fret)
    if lo <= lower.fret <= hi:
        return 0.0  # Within comfortable range

    # Stretch penalty proportional to how far outside the range we are
    if lower.fret < lo:
        stretch = lo - lower.fret
    else:
        stretch = lower.fret - hi

    return stretch * COST_STRETCH


def optimize_sequence(
    note_positions: list[list[FretPosition]],
    notes: list[NoteEvent],
    mode: str = "full",
) -> list[OptimizedPosition]:
    """
    Run dynamic programming over the note sequence to find the globally
    optimal fingering with minimum total cost.

    Algorithm:
      dp[i][j] = min total cost to play note i using candidate position j
      Backtrack to recover the optimal sequence.

    Args:
        note_positions:  List of candidate FretPosition lists per note.
        notes:           Original NoteEvent list (parallel to note_positions).
        mode:            Processing mode string.

    Returns:
        List of OptimizedPosition (one per note).
    """
    n = len(notes)
    if n == 0:
        return []

    # Add a "skip" option (None) for each note in case it's unplayable
    # Candidates: list of (FretPosition | None)
    candidates: list[list[Optional[FretPosition]]] = []
    for positions in note_positions:
        if positions:
            candidates.append(positions + [None])
        else:
            candidates.append([None])

    # DP tables
    # dp_cost[i][j] = minimum cost reaching note i at candidate index j
    # dp_prev[i][j] = (prev_note_index, prev_candidate_index) for backtracking
    dp_cost: list[list[float]] = []
    dp_prev: list[list[tuple[int, int]]] = []

    # Initialize first note
    first_cands = candidates[0]
    first_costs = []
    for pos in first_cands:
        if pos is None:
            first_costs.append(10.0)  # Small skip penalty
        else:
            first_costs.append(position_cost(pos, mode))

    dp_cost.append(first_costs)
    dp_prev.append([(-1, -1)] * len(first_cands))

    # Fill DP table
    for i in range(1, n):
        curr_cands = candidates[i]
        prev_cands = candidates[i - 1]
        prev_costs = dp_cost[i - 1]

        curr_costs = []
        curr_prevs = []

        for j, curr_pos in enumerate(curr_cands):
            # Static cost of this position
            static = 0.0 if curr_pos is None else position_cost(curr_pos, mode)
            skip_pen = 10.0 if curr_pos is None else 0.0

            # Find best predecessor
            best_total = INF
            best_k = 0

            for k, prev_pos in enumerate(prev_cands):
                trans = transition_cost(prev_pos, curr_pos, mode)
                total = prev_costs[k] + trans + static + skip_pen
                if total < best_total:
                    best_total = total
                    best_k = k

            curr_costs.append(best_total)
            curr_prevs.append((i - 1, best_k))

        dp_cost.append(curr_costs)
        dp_prev.append(curr_prevs)

    # Find best final state
    final_costs = dp_cost[n - 1]
    best_final_j = min(range(len(final_costs)), key=lambda j: final_costs[j])

    # Backtrack
    sequence: list[Optional[FretPosition]] = [None] * n
    j = best_final_j
    for i in range(n - 1, -1, -1):
        sequence[i] = candidates[i][j]
        if i > 0:
            _, j = dp_prev[i][j]

    # Build result
    result = []
    for i, (note, pos) in enumerate(zip(notes, sequence)):
        result.append(OptimizedPosition(
            note=note,
            position=pos,
            total_cost=dp_cost[n - 1][best_final_j] if i == n - 1 else 0.0,
        ))

    total = dp_cost[n - 1][best_final_j]
    logger.info(
        "DP optimization complete: %d notes, total cost=%.2f, "
        "%d unplayable/skipped",
        n, total,
        sum(1 for op in result if op.position is None),
    )

    return result


def optimize_chord_sequence(
    chord_groups: list[list[NoteEvent]],
    note_positions: list[list[list[FretPosition]]],
    mode: str = "full",
) -> list[list[OptimizedPosition]]:
    """
    Extended optimizer for chord mode — handles up to 2 simultaneous notes.

    Each chord group is a list of 1–2 simultaneous NoteEvents.
    Returns a list of lists of OptimizedPosition per chord group.

    For solo mode, delegates to optimize_sequence after extracting melody.
    """
    if mode == "solo":
        # Extract only the melody note (highest pitch) from each group
        melody_notes = [
            max(group, key=lambda n: n.pitch) for group in chord_groups
        ]
        melody_positions = [
            pos[0] for pos, group in zip(note_positions, chord_groups)
            if group
        ]
        solo_result = optimize_sequence(
            [note_positions[i][0] for i in range(len(chord_groups))],
            melody_notes,
            mode,
        )
        return [[op] for op in solo_result]

    # Full chord optimization: treat chord as atomic state
    # Build compound candidate list: pairs (upper_pos, lower_pos)
    # Upper pos may be None (note not assigned to upper)
    compound_candidates: list[list[tuple]] = []

    for group in chord_groups:
        if len(group) == 0:
            compound_candidates.append([(None, None)])
        elif len(group) == 1:
            # Single note — can go on either string
            positions = _get_all_positions_for_note(group[0], note_positions, chord_groups)
            pairs = [(p, None) for p in positions] + [(None, None)]
            compound_candidates.append(pairs)
        else:
            # Two notes: melody = highest, harmony = second
            melody = max(group, key=lambda n: n.pitch)
            harmony = min(group, key=lambda n: n.pitch)
            m_positions = _get_all_positions_for_note(melody, note_positions, chord_groups)
            h_positions = _get_all_positions_for_note(harmony, note_positions, chord_groups)

            pairs = []
            for mp in m_positions:
                for hp in h_positions:
                    if mp.string == hp.string:
                        continue  # Can't play two notes on same string
                    # Ensure upper/lower assignment is correct
                    if mp.string == STRING_UPPER and hp.string == STRING_LOWER:
                        upper, lower = mp, hp
                    elif mp.string == STRING_LOWER and hp.string == STRING_UPPER:
                        upper, lower = hp, mp
                    else:
                        continue

                    # Apply span constraint
                    stretch = chord_stretch_cost(upper, lower)
                    if stretch <= 10:  # Allow up to stretch penalty 10
                        pairs.append((upper, lower))

            if not pairs:
                # No valid chords — use best single note
                pairs = [(p, None) for p in m_positions] + [(None, None)]

            compound_candidates.append(pairs)

    # TODO: full DP on compound states (expensive but correct)
    # For now, flatten to single best position per group using greedy approach
    # This is a reasonable approximation for the chord case
    result_groups = []
    prev_upper = None
    prev_lower = None

    for i, (group, pairs) in enumerate(zip(chord_groups, compound_candidates)):
        if not pairs or pairs[0] == (None, None):
            result_groups.append([])
            continue

        # Score each pair by transition cost from previous position
        def score_pair(pair):
            upper, lower = pair
            s = 0.0
            if upper:
                s += position_cost(upper, mode)
                s += transition_cost(prev_upper, upper, mode)
            if lower:
                s += position_cost(lower, mode)
                s += transition_cost(prev_lower, lower, mode)
            if upper and lower:
                s += chord_stretch_cost(upper, lower)
            return s

        best_pair = min(pairs, key=score_pair)
        upper, lower = best_pair

        prev_upper = upper
        prev_lower = lower

        group_result = []
        if upper and len(group) > 0:
            melody = max(group, key=lambda n: n.pitch)
            group_result.append(OptimizedPosition(note=melody, position=upper))
        if lower and len(group) > 1:
            harmony = min(group, key=lambda n: n.pitch)
            group_result.append(OptimizedPosition(note=harmony, position=lower))

        result_groups.append(group_result)

    return result_groups


def _get_all_positions_for_note(
    note: NoteEvent,
    note_positions: list[list[list[FretPosition]]],
    chord_groups: list[list[NoteEvent]],
) -> list[FretPosition]:
    """Helper to retrieve positions for a specific note from the nested lists."""
    for i, group in enumerate(chord_groups):
        for j, n in enumerate(group):
            if n is note and j < len(note_positions[i]):
                return note_positions[i][j]
    return []
