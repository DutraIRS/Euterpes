r"""What LilyPond prints for the marks it counts: ``\mark \default`` and ``\mark #5``.

``\set Score.rehearsalMarkFormatter`` (``markFormatter`` before LilyPond 2.23) says how: in
letters or in numbers, plain, in a box or in a circle, always bold.
"""

from __future__ import annotations

import re
from collections.abc import Mapping, Sequence
from dataclasses import replace
from fractions import Fraction

from euterpes.core.model import MARK_STEPS, Bar, Event, OverBar, TextMark

_FORMATTER = re.compile(r"format-mark-(?:(box|circle)-)?(letters|alphabet|numbers|barnumbers)")

DEFAULT_FORMATTER = "format-mark-letters"
r"""Capital letters with no frame: how marks print where the file says nothing."""

_LETTERS = {"letters": "ABCDEFGHJKLMNOPQRSTUVWXYZ", "alphabet": "ABCDEFGHIJKLMNOPQRSTUVWXYZ"}
"""The letters counted with: printers leave the I out, for it looks like a 1."""

_DECIMALS = re.compile(r"-?(?:\d+\.?\d*|\.\d+)")
_SIDES = {"left": "left", "-1": "left", "right": "right", "1": "right"}
_SIDES |= {"center": "centre", "0": "centre"}
r"""The end of the words that ``self-alignment-X`` names."""
_AT_LINE_ENDS = re.compile(
    r"#?#?'?\(?(?:#t #[tf] #f\)|begin-of-line-invisible|end-of-line-visible)"
)
"""What ``break-visibility`` is set to for a mark that stays at the end of its line."""


def is_formatter(name: str) -> bool:
    """Whether a name is one of LilyPond's own ways of printing marks."""
    return _FORMATTER.fullmatch(name) is not None


def names_of(
    numbers: Mapping[Fraction, int],
    counts: Mapping[Fraction, int],
    formatters: Mapping[Fraction, str],
    bars: Sequence[Bar],
) -> dict[Fraction, TextMark]:
    """What the marks that are counted print, by where they stand, in the order of the music.

    Args:
        numbers: The number each is given, or 0 for the one after the last.
        counts: The numbers the file sets the count to, by where it does.
        formatters: How they print from each position on; the first position is 0.
        bars: The bars, for the marks that print the number of their bar.
    """
    names, number = {}, 1
    for at in sorted({*numbers, *counts}):
        number = numbers.get(at, 0) or counts.get(at, number)
        if at in numbers:
            begun = [bar.number for bar in bars if bar.start <= at]
            formatter = formatters[max(place for place in formatters if place <= at)]
            names[at] = _counted(number, formatter, begun[-1] if begun else 1)
            number += 1
    return names


def with_name(event: Event, names: Mapping[Fraction, TextMark]) -> Event:
    """An event whose marks that are counted, still without words, say what they print."""
    if not any(_unnamed(text) for text in event.texts):
        return event
    return replace(event, texts=tuple(_named(text, names) for text in event.texts))


def _unnamed(text: TextMark) -> bool:
    return text.over_bar is not None and not text.text and not text.marks


def _named(text: TextMark, names: Mapping[Fraction, TextMark]) -> TextMark:
    if text.over_bar is None or not _unnamed(text):
        return text
    name = names[text.over_bar.moment]
    return replace(text, text=name.text, bold=name.bold, boxed=name.boxed, circled=name.circled)


def looked(text: TextMark, over: OverBar, looks: Mapping[str, str]) -> TextMark:
    r"""The words of a ``\mark`` placed over a bar line, as overrides of ``RehearsalMark`` ask.

    ``looks`` holds what each property is set to, as written; what would take Scheme to work
    out changes nothing.
    """
    move = _DECIMALS.findall(looks.get("extra-offset", ""))
    if len(move) == 2:  # LilyPond counts upwards, the page down
        text = replace(text, shift=(text.shift[0] + float(move[0]), text.shift[1] - float(move[1])))
    size = _DECIMALS.findall(looks.get("font-size", ""))
    if size:
        text = replace(text, size=text.size + float(size[0]) - MARK_STEPS)
    side = _SIDES.get(looks.get("self-alignment-X", "").strip("#' ").lower())
    if side is not None:
        over = replace(over, align=side)
    if _AT_LINE_ENDS.fullmatch(looks.get("break-visibility", "")):
        over = replace(over, ends=True)
    below = looks.get("direction", "").strip("# ").lower() in ("down", "-1")
    return replace(text, below=below, over_bar=over)


def _counted(number: int, formatter: str, bar_number: int) -> TextMark:
    """The mark LilyPond prints for a number, 1 for the first, over the bar of that number."""
    found = _FORMATTER.fullmatch(formatter) or _FORMATTER.fullmatch(DEFAULT_FORMATTER)
    assert found is not None
    frame, kind = found.groups()
    if kind == "barnumbers":
        text = str(bar_number)
    elif kind == "numbers":
        text = str(number)
    else:
        text = _in_letters(number - 1, _LETTERS[kind])
    return TextMark(text, bold=True, boxed=frame == "box", circled=frame == "circle")


def _in_letters(index: int, letters: str) -> str:
    """The letters of a mark counted from 0: Z is followed by AA and AB."""
    text = ""
    while index >= 0:
        index, letter = divmod(index, len(letters))
        text = letters[letter] + text
        index -= 1
    return text
