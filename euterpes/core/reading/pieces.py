r"""The pieces of a printed line of words that are each set in a way of their own.

LilyPond sets words written each for itself (``\line { Sheet music from }``) a fixed room apart
and those of one string a space of the font apart, and a line of small print often mixes sizes:
a small "www." before a larger name. A line keeps its width when all of that is told.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import replace
from itertools import pairwise
from statistics import median

from euterpes.core.engraving.manner import WORDS
from euterpes.core.importers.title_looks import steps_of
from euterpes.core.model import TextRun
from euterpes.core.reading.page import Word
from euterpes.core.reading.phrases import POINT_MM

_BESIDE = 0.02
"""The blank a letter keeps at each side, in times its size."""
_BESIDE_SIGNS = {**dict.fromkeys(".,:;!'\"’“”", 0.07), "•": 0.13}
"""...and the signs that keep more."""
_SPACE = 0.28
"""How wide the space between two words is in a font, in times their size."""
_TOUCHING = 0.12
_ONE_SPACE = 1.0
"""The least room that parts two words and the most that is one space, in times their size."""
_NEAR = 0.15
"""How near two rooms are that are taken for the same, in staff spaces."""
_UNLIKE = 0.12
"""By what part of it the room between words has to differ from the font's space to be told."""
_LILYPOND = 0.6
_SAME = 0.03
"""The room LilyPond leaves between two words, and how near one is that is taken for it."""
_SEVERAL = 3
"""How many rooms a line has at the least that tell how it is spaced."""


def pieces_of(words: Sequence[Word], space: float) -> tuple[TextRun, ...]:
    """The words of a line, from left to right, as pieces; ``space`` is a staff space in mm.

    One piece without a room of its own between its words tells a line that is set all alike.
    """
    rooms = [_room(before, word, space) for before, word in pairwise(words)]
    single = [
        room
        for word, room in zip(words, rooms, strict=False)
        if _TOUCHING < room / _size(word, space) < _ONE_SPACE
    ]
    usual = median(single) if len(single) >= _SEVERAL else None
    found: list[TextRun] = []
    for number, word in enumerate(words):
        run = _run(word, space)
        if number:
            _join(found, run, rooms[number - 1], usual)
        else:
            found.append(run)
    return tuple(run if " " in run.text.strip() else replace(run, word_space=0.0) for run in found)


def _size(word: Word, space: float) -> float:
    return word.size * POINT_MM / space


def _room(before: Word, word: Word, space: float) -> float:
    """The room between two words, in staff spaces."""
    blank = sum(
        _BESIDE_SIGNS.get(letter, _BESIDE) * _size(own, space)
        for own, letter in ((before, before.text[-1:]), (word, word.text[:1]))
    )
    return (word.box.left - before.box.right) / space - blank


def _run(word: Word, space: float) -> TextRun:
    looks = (("bold", word.bold), ("italic", word.italic))
    style = " ".join(name for name, is_so in looks if is_so)
    return TextRun(word.text, steps_of(_size(word, space) / WORDS), style)


def _join(found: list[TextRun], run: TextRun, room: float, usual: float | None) -> None:
    """Add a word to the pieces before it, ``room`` staff spaces after the last."""
    last = found[-1]
    plain = _SPACE * WORDS * last.scale
    own = usual if usual is not None and _is_told(usual, plain) else 0.0
    alike = (last.size, last.style) == (run.size, run.style)
    if room <= _TOUCHING * WORDS * last.scale:
        if alike and not last.word_space:
            found[-1] = replace(last, text=last.text + run.text)
        else:
            found.append(run)
    elif abs(room - (own or plain)) > _NEAR:
        found.append(replace(run, gap=_told(room)))
    elif alike:
        found[-1] = replace(last, text=f"{last.text} {run.text}", word_space=_told(own))
    elif own:
        found.append(replace(run, gap=_told(room)))
    else:
        found[-1] = replace(last, text=f"{last.text} ")
        found.append(run)


def _is_told(usual: float, plain: float) -> bool:
    """Whether the room between the words of a line is one of its own, not the font's space.

    What is near LilyPond's room is told, though hardly wider: over a line of words it adds up.
    """
    if abs(usual - _LILYPOND) <= _SAME:
        return abs(usual - _LILYPOND) < abs(usual - plain)
    return abs(usual - plain) > _UNLIKE * plain


def _told(room: float) -> float:
    return _LILYPOND if abs(room - _LILYPOND) <= _SAME else round(room, 2)
