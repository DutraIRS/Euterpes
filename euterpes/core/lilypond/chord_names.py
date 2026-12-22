r"""The names of chords, as ``\chordmode`` writes them and LilyPond prints them.

A chord written ``g2:m7/bes`` is printed over the staff as ``Gm7/B♭``: its root, what sort of
chord it is, and the bass under it when that is another note.
"""

from __future__ import annotations

import re

from euterpes.core.pitch import Pitch

NO_CHORD = "N.C."
"""What a rest among chord names prints as: no chord."""

_LETTERS = "CDEFGAB"
_ALTERED = {-2: "𝄫", -1: "♭", 0: "", 1: "♯", 2: "𝄪"}
_SORTS = (
    (r"m7\.5-", "ø"),
    (r"maj7?|7\+", "△"),
    (r"dim", "o"),
    (r"aug", "+"),
    (r"m", "m"),
)
"""The sorts of chord and the sign or letters each is printed with, the longest first."""
_STEP = re.compile(r"\.?(\d+)([+-]?)")


def chord_name(root: Pitch, sort: str, bass: Pitch | None = None) -> str:
    """The name of a chord as it is printed; ``sort`` is what is written after its colon."""
    under = "" if bass is None else f"/{_letter(bass)}"
    return _letter(root) + _sort(sort) + under


def _letter(pitch: Pitch) -> str:
    return _LETTERS[pitch.step] + _ALTERED.get(int(pitch.alter), "")


def _sort(written: str) -> str:
    for pattern, printed in _SORTS:
        found = re.match(pattern, written)
        if found is not None:
            return printed + _steps(written[found.end() :])
    return _steps(written)


def _steps(written: str) -> str:
    """The numbers of a chord, an altered one with its accidental before it: ``7♭9``."""
    signs = {"": "", "+": "♯", "-": "♭"}
    return _STEP.sub(lambda step: signs[step[2]] + step[1], written)
