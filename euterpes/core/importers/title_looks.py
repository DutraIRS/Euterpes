r"""How a page prints its titles, said as the markup of the LilyPond file's header fields.

A MusicXML file may say of each line over the music its size, its weight and where it stands
(``credit-words``). LilyPond sets the fields of a header in rows of its own (see
:mod:`~euterpes.core.engraving.title_block`), so a field printed elsewhere is raised or lowered
from its row's line, and the first row begins as far under the top margin as the page's does.
What is set as LilyPond sets it is left alone.
"""

from __future__ import annotations

import math
from collections.abc import Iterator, Mapping
from dataclasses import replace
from difflib import SequenceMatcher
from xml.etree import ElementTree

from euterpes.core.engraving.letters import rise_of
from euterpes.core.engraving.manner import WORDS
from euterpes.core.engraving.primitives import magnified
from euterpes.core.engraving.title_block import (
    BEFORE_PIECE,
    LAST_ROW,
    ROW,
    ROWS,
    UNDER_HEAD,
    UNDER_TOP,
    foot_of,
    head_foot,
    row_lines,
    titles,
)
from euterpes.core.lilypond.header_fields import usual_look
from euterpes.core.model import FieldLook, Score

POINT_MM = 25.4 / 72
"""A point of MusicXML's ``font-size``."""
_A_STEP = 0.15
"""How near a whole step of size words are taken to be of it."""
_LEVEL = 0.2
"""How near its place a line is taken to stand there, in staff spaces."""
_ALIKE = 0.8
"""How alike two readings of the same words are at least."""

type Printed = Mapping[str, tuple[FieldLook, float]]
"""How each field is set, its height left out, and how far under the top margin the line its
letters stand on is, in staff spaces."""

type _Credit = tuple[ElementTree.Element, ...]
"""Words printed as one: those of a line, or of several lines that are set each in its way."""


def with_title_looks(score: Score, root: ElementTree.Element, space: float) -> Score:
    """The score with its header fields set as the file's credits print them.

    ``space`` is a staff space in millimetres. A credit is of the field that has its words,
    which a reader of the page may have read a letter otherwise. One with several words, each
    on a line of its own, says how each of a field's lines is set.
    """
    height = number_in(root.findtext("defaults/page-layout/page-height"))
    margin = number_in(root.findtext("defaults/page-layout/page-margins/top-margin"))
    if height is None or margin is None:
        return score
    printed: dict[str, tuple[FieldLook, float]] = {}
    for name, (words, *more) in _of_fields(score, root):
        size, y = number_in(words.get("font-size")), number_in(words.get("default-y"))
        if not size or size < 0 or y is None:
            continue
        looks = tuple(_look(each, size, space) for each in (words, *more))
        look = replace(
            looks[0],
            lines=_lines_in(_said(words, *more)),
            align=words.get("justify", "left"),
            line_looks=looks if more else (),
        )
        base = (height - margin - y) / 10
        if words.get("valign") == "top":
            base += rise_of(score.header_field(name), WORDS * magnified(look.steps))
        printed[name] = look, base
    return _set_as(score, printed)


def _look(words: ElementTree.Element, usual: float, space: float) -> FieldLook:
    """How large, bold and slanted a credit's words are; ``usual`` points where none are told."""
    size = number_in(words.get("font-size"))
    return FieldLook(
        steps_of((size if size and size > 0 else usual) * POINT_MM / (WORDS * space)),
        words.get("font-weight") == "bold",
        words.get("font-style") == "italic",
    )


def _said(*words: ElementTree.Element) -> str:
    return "".join(each.text or "" for each in words)


def _lines_in(words: str) -> tuple[str, ...]:
    """The lines a credit's words stand on; none for one."""
    lines = tuple(line.strip() for line in words.splitlines() if line.strip())
    return lines if len(lines) > 1 else ()


def _of_fields(score: Score, root: ElementTree.Element) -> Iterator[tuple[str, _Credit]]:
    """The words of the first page that each field of the header has, or that are as good as its.

    Those most alike go together, each once: *Allegretto* is not the title *3. Allegretto* where
    that is there too.
    """
    pairs = []
    for words in _credits(root):
        said = " ".join(_said(*words).split())
        for name, value in score.header:
            alike = SequenceMatcher(None, value, said).ratio() if value and said else 0.0
            if alike >= _ALIKE:
                pairs.append((alike, name, words))
    taken: list[str | _Credit] = []
    for _alike, name, words in sorted(pairs, key=lambda pair: -pair[0]):
        if name not in taken and words not in taken:
            taken += [name, words]
            yield name, words


def _credits(root: ElementTree.Element) -> Iterator[_Credit]:
    """The words of the first page, those of a credit together where each begins a line."""
    for credit in root.iterfind("credit[@page='1']"):
        first, *more = credit.findall("credit-words") or [credit]
        if more and all((words.text or "").startswith("\n") for words in more):
            lines = [(first, *more)]
        else:
            lines = [(words,) for words in (first, *more)]
        for words in lines:
            if words[0].get("font-size") and words[0].get("default-y"):
                yield words


def _set_as(score: Score, printed: Printed) -> Score:
    """The score whose titles, engraved in LilyPond's rows, look and stand as printed."""
    score = _looking(score, {name: look for name, (look, _base) in printed.items()})
    line: float | None = None
    for names in ROWS:
        here = {name: printed[name][1] for name in names if name in printed}
        if here and line is None:
            score = _hung(score, here)
        elif line is not None:
            score = _lowered(score, here, line + ROW)
        line = next((at for name, at in row_lines(score).items() if name in names), line)
    last = {name: printed[name][1] for name in LAST_ROW if name in printed}
    if last and line is not None and not any(each.before for each in score.paragraphs):
        room = _top(score, last) - foot_of(titles(score, 0.0, 0.0))
        score = replace(score, paragraph_padding=_unless_usual(room, BEFORE_PIECE))
        score = _lowered(score, last, min(last.values()))
    return score


def _hung(score: Score, bases: Mapping[str, float]) -> Score:
    """The score whose first row of titles, which hangs by its letters' tops, is as printed."""
    top = max(0.0, _top(score, bases))
    score = replace(score, title_top=_unless_usual(top, UNDER_TOP))
    head = head_foot(score.head)
    if top < head + UNDER_HEAD:  # nearer to the page's header than LilyPond sets it, or beside
        score = replace(score, title_padding=round(top - head, 1))
    return _lowered(score, bases, min(bases.values()))


def _lowered(score: Score, bases: Mapping[str, float], line: float) -> Score:
    """The score with the fields of a row, whose line is at ``line``, lowered to their own."""
    looks = dict(score.header_looks)
    for name, base in bases.items():
        lower = round(base - line, 1) if abs(base - line) > _LEVEL else 0.0
        looks[name] = replace(score.header_look(name), lower=lower)
    return _looking(score, looks)


def _top(score: Score, bases: Mapping[str, float]) -> float:
    """How far under the top margin the highest letters of a row begin."""
    return min(base - _rise(score, name) for name, base in bases.items())


def _unless_usual(room: float, usual: float) -> float | None:
    """A distance as a file sets it, or None for about LilyPond's own."""
    return None if abs(room - usual) <= _LEVEL else round(room, 1)


def _rise(score: Score, name: str) -> float:
    """How far the letters of a header field reach over their line."""
    return rise_of(score.header_field(name), WORDS * magnified(score.header_look(name).steps))


def _looking(score: Score, looks: Mapping[str, FieldLook]) -> Score:
    """The score with the looks that are not LilyPond's own."""
    kept = ((name, look) for name, look in looks.items() if look != usual_look(name))
    return replace(score, header_looks=tuple(kept))


def steps_of(ratio: float) -> float:
    """LilyPond's steps of size to words so many times as large as plain ones."""
    steps = 6 * math.log2(ratio)
    return float(round(steps)) if abs(steps - round(steps)) <= _A_STEP else round(steps, 1)


def number_in(text: str | None) -> float | None:
    """The number a file wrote; None for none or not a number."""
    try:
        return None if text is None else float(text)
    except ValueError:
        return None
