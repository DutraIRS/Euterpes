"""Tempo marks as they read, and as LilyPond sets them: ``Allegro (♩ = 120)``."""

from __future__ import annotations

from collections.abc import Callable

from euterpes.core.duration import QUARTER, Duration
from euterpes.core.engraving import metrics
from euterpes.core.engraving.notation import flag_glyph, has_stem, notehead
from euterpes.core.engraving.primitives import Anchor, Glyph, Line, Primitive, Text, text_style
from euterpes.core.model import TempoMark

_NOTE = 2 ** (-1 / 6)
"""How large the note of a beat is beside those of the music: one of LilyPond's steps smaller."""
_STEM = 0.13
"""How thick its stem is, before it is made smaller."""
_DOT = 0.45
"""How wide LilyPond's dots are, and the room before each, before they are made smaller."""
_PAST_A_FLAG = 0.5
"""How much further from the head the dots begin where the stem has a flag."""
_THIN = "\u2009"


def tempo_words(mark: TempoMark) -> str:
    """A tempo mark as it reads: ``Allegro ♩ = 120``, the word or the number alone."""
    return " ".join(filter(None, (mark.text, _beats(mark))))


def _beats(mark: TempoMark) -> str:
    """How fast a tempo mark's beat goes, ``♩ = 120``; empty where it gives only words."""
    if mark.per_minute is None:
        return ""
    last = "" if mark.up_to is None else f"\u2013{mark.up_to:g}"
    return f"{_beat(mark).sign} = {mark.per_minute:g}{last}"


def _beat(mark: TempoMark) -> Duration:
    return Duration.from_length(mark.beat) or QUARTER


def as_lilypond_sets(
    mark: TempoMark, size: float, measure: Callable[[str, float, bool], float]
) -> tuple[list[Primitive], float]:
    """A tempo mark from x = 0, its letters on a line at 0, and how wide it is.

    The words are bold as a rule; the number after them is plain and in brackets, and the beat
    is a small note. ``size`` is that of the marks of the score: this one may be larger.
    """
    larger = 2 ** (mark.size / 6)
    size *= larger
    found: list[Primitive] = []
    x, right = 0.0, 0.0
    if mark.text:
        found.append(
            Text(0.0, 0.0, mark.text, size, Anchor.LEFT, text_style(mark.bold, mark.italic))
        )
        right = measure(mark.text, size, mark.bold)
        x = measure(mark.text + "\u00a0", size, mark.bold)
    if mark.per_minute is None:
        return found, right
    if mark.text:
        found.append(Text(x, 0.0, "(", size))
        x += measure("(", size, False)
    note, x = beat_note(_beat(mark), x, larger)
    found += note
    last = "" if mark.up_to is None else f"{_THIN}\u2013{_THIN}{mark.up_to:g}"
    number = f"\u00a0= {mark.per_minute:g}{last}{')' if mark.text else ''}"
    found.append(Text(x, 0.0, number, size))
    return found, x + measure(number, size, False)


def beat_note(beat: Duration, x: float, scale: float = 1.0) -> tuple[list[Primitive], float]:
    """The small note of a beat, its head standing on a line at 0 from ``x`` on, and its end."""
    small = _NOTE * scale
    name = notehead(beat)
    head = metrics.box(name)
    middle = -head.bottom * small
    found: list[Primitive] = [Glyph(x, middle, name, small)]
    right = end = x + head.right * small
    flag = flag_glyph(beat, True)
    if has_stem(beat):
        stem = right - _STEM * small / 2
        joint, top = metrics.anchor(name, "stemUpSE")[1], max(3, beat.log2 - 1)
        found.append(Line(stem, middle + joint * small, stem, middle - top * small, _STEM * small))
        if flag is not None:
            west, north = metrics.anchor(flag, "stemUpNW")
            left = stem - (_STEM / 2 + west) * small
            found.append(Glyph(left, middle - (top + north) * small, flag, small))
            end = left + metrics.box(flag).right * small
    dot = _DOT * small
    first = right + dot + (_PAST_A_FLAG if flag is not None else 0.0)
    for number in range(beat.dots):
        found.append(Glyph(first + 2 * number * dot, middle, "augmentationDot", small))
        end = first + (2 * number + 1) * dot
    return found, end
