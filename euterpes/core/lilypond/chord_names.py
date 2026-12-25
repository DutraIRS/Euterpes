r"""The names of chords, as ``\chordmode`` writes them, and what LilyPond makes of them.

A chord written ``g2:m7/bes`` is printed over the staff as ``Gm7/B♭``: its root, what sort of
chord it is, and the bass under it when that is another note. On a staff it is its notes.
"""

from __future__ import annotations

import re
from dataclasses import replace

from euterpes.core.pitch import SEMITONES_PER_OCTAVE, STEPS_PER_OCTAVE, Pitch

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
_WORD = re.compile(r"maj|dim|aug|sus|m")
_SEMITONES = (0, 2, 4, 5, 7, 9, 10)
"""How far each step of a chord is above its root. The seventh is the minor one."""
_CHANGED = {"m": {3: 3}, "dim": {3: 3, 5: 6, 7: 9}, "aug": {5: 8}, "maj": {7: 11}}
"""The steps a word changes among those a chord is built of."""
_TOP_THIRD = 13
"""The highest of the thirds a chord is built of."""
_HIGHEST = 24
"""The highest step a chord is read with: a file could ask for one a million up."""


def chord_name(root: Pitch, sort: str, bass: Pitch | None = None) -> str:
    """The name of a chord as it is printed; ``sort`` is what is written after its colon."""
    under = "" if bass is None else f"/{_letter(bass)}"
    return _letter(root) + _sort(sort) + under


def chord_pitches(
    root: Pitch, sort: str, bass: Pitch | None = None, *, added: bool = False
) -> tuple[Pitch, ...]:
    """The notes of a chord on a staff, from the lowest.

    Its bass is set under the root. When that is a note of the chord it is taken from there,
    and those above it within the octave go down with it: ``c/e`` is e g c. One that is
    ``added`` (written ``/+``) sounds under the whole chord.
    """
    notes = [_above(root, step, semitones) for step, semitones in _steps_of(sort).items()]
    if bass is not None:
        same = [each for each in notes if (each.step, each.alter) == (bass.step, bass.alter)]
        if same and not added:
            notes = [each for each in notes if each not in same]
            if root not in same:
                below = range(same[0].midi, root.midi + SEMITONES_PER_OCTAVE)
                notes = [_lower(each) if each.midi in below else each for each in notes]
        low = replace(bass, octave=root.octave)
        notes.append(low if low.midi < root.midi else _lower(low))
    return tuple(sorted(notes, key=lambda note: note.midi))


def _lower(pitch: Pitch) -> Pitch:
    return replace(pitch, octave=pitch.octave - 1)


def _steps_of(sort: str) -> dict[int, int]:
    """The steps of a chord, each with its semitones above the root.

    The first number is how high the thirds go; ``5`` is a fifth without a third. The others
    are added, and those after ``^`` taken out. ``sus`` puts a second or a fourth in the place
    of the third. An eleventh does not sound between a major third and a thirteenth.
    """
    written, _caret, removed = sort.partition("^")
    words = _WORD.findall(written)
    changed = {step: far for word in words for step, far in _CHANGED.get(word, {}).items()}
    asked = {step: _natural(step) + by for step, by in _numbers(written)}
    first = _numbers(written.partition("sus")[0])[:1]
    top, by = first[0] if first else (5, 0)
    if by == 0 and (top % 2 or top > _TOP_THIRD):
        asked.pop(top, None)  # one of the thirds, or as many of them as there are
    thirds = [*range(1, min(top, _TOP_THIRD) + 1, 2), *([7] if "maj" in words else [])]
    steps = {step: changed.get(step, _natural(step)) for step in thirds} | asked
    if 3 not in asked and ("sus" in words or first == [(5, 0)]):
        steps.pop(3, None)
    if "sus" in words and not {2, 4} & set(asked):
        steps[4] = _natural(4)
    for step, _by in _numbers(removed):
        steps.pop(step, None)
    if top >= 12 and 11 not in asked and steps.get(3) == _natural(3):
        steps.pop(11, None)
    return steps


def _numbers(written: str) -> list[tuple[int, int]]:
    """The steps written in the sort of a chord, each with what its sign adds to it."""
    by = {"": 0, "+": 1, "-": -1}
    steps = [(int(step[:3]), by[sign]) for step, sign in _STEP.findall(written)]
    return [each for each in steps if 0 < each[0] <= _HIGHEST]


def _natural(step: int) -> int:
    """The semitones of a step with no sign above the root."""
    octaves, within = divmod(step - 1, STEPS_PER_OCTAVE)
    return octaves * SEMITONES_PER_OCTAVE + _SEMITONES[within]


def _above(root: Pitch, step: int, semitones: int) -> Pitch:
    """A note of a chord. One with three flats or sharps is written on the line beside."""
    midi = root.midi + semitones
    lines = (Pitch.from_diatonic(root.diatonic + step - 1 + by) for by in (0, -1, 1, -2))
    line = next(each for each in lines if abs(midi - each.midi) <= 2)
    return replace(line, alter=midi - line.midi)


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
