"""Da capo and dal segno: the jumps a score's words ask for, added to its play order.

A *D.C.* (da capo) or *D.S.* (dal segno) written at a note sends the player, at the end of
that bar, back to the start or to the segno. In a repeat, as at the end of a trio, it does so
the last time that bar is played. The return is played without its repeats (the usual reading:
each repeat once, with its last ending) and stops where the direction says: *al Fine* at the end
of the bar marked *Fine*; *al Coda* at the end of the bar with the first coda sign, from where
the music goes on at the next coda sign. With neither, it plays to the end.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from fractions import Fraction

from euterpes.core.model import Bar, Event, Section

_JUMP = re.compile(r"\b(?:(D\.\s*C\.|da\s+capo)|(D\.\s*S\.|dal\s+segno))(.*)", re.IGNORECASE)
_FINE = re.compile(r"^\s*fine\s*$", re.IGNORECASE)
_WORDS = re.compile(
    r"(?:(?:d\. ?[cs]\.?|da capo|dal segno|al|to|e poi|segno|coda|fine)[ .]*)+", re.IGNORECASE
)
"""A text that is all jump: ``D.C. al Coda``, ``Fine.``"""


def is_jump(text: str) -> bool:
    """Whether a text is a jump, or the place one goes to or stops at, and nothing more.

    It is said of a bar line, the one at the end of what was just played, and is printed there.
    """
    return _WORDS.fullmatch(text.strip()) is not None


@dataclass(frozen=True, slots=True)
class Jump:
    """A da capo or dal segno, read from the score.

    Attributes:
        at: Where the jump is made: the end of the bar with the direction.
        to: Where the music goes back to: the start or the segno.
        stop: Where the return stops: the end of the Fine's or the first coda sign's bar.
        then: Where the music goes on after ``stop``: the coda, or None to end there.
    """

    at: Fraction
    to: Fraction
    stop: Fraction
    then: Fraction | None


def find_jump(events: list[Event], bars: tuple[Bar, ...], length: Fraction) -> Jump | None:
    """The first D.C. or D.S. written in the score, or None when there is none to follow."""
    if not any(_JUMP.search(text.text) for event in events for text in event.texts):
        return None  # nearly every score: its events need not be put in order to say so
    written = sorted(events, key=lambda event: event.onset)
    event, match = next(
        (event, match) for event in written for t in event.texts if (match := _JUMP.search(t.text))
    )
    at = _bar_end(bars, event.onset, length)
    segnos = [start for start, _end in _signs(written, "segno", bars, length)]
    if match[2] and not segnos:
        return None  # a D.S. with no segno to go back to: played as written
    to = segnos[0] if match[2] else Fraction(0)
    tail = match[3].lower()
    codas = [sign for sign in _signs(written, "coda", bars, length) if sign[0] >= to]
    if "coda" in tail and len(codas) >= 2:  # the sign to leave at, then the coda itself
        return Jump(at, to, codas[0][1], _bar_start(bars, codas[1][0]))
    fines = [
        e.onset for e in written if e.onset >= to and any(_FINE.match(t.text) for t in e.texts)
    ]
    if "fine" in tail and fines:
        return Jump(at, to, _bar_end(bars, fines[0], length), None)
    return Jump(at, to, at, None)


def _signs(
    events: list[Event], name: str, bars: tuple[Bar, ...], length: Fraction
) -> list[tuple[Fraction, Fraction]]:
    r"""The signs of a name: where the music comes back to each, and where it leaves from it.

    One at a note is the note's, and the player leaves at the end of its bar; one written with
    ``\mark`` stands over a bar line, and is both.
    """
    found = [
        (event.onset, _bar_end(bars, event.onset, length))
        for event in events
        if name in event.articulations
    ]
    found += [
        (text.over_bar.moment, text.over_bar.moment)
        for event in events
        for text in event.texts
        if text.over_bar is not None and name in text.marks
    ]
    return sorted(found)


def with_jump(
    order: tuple[Section, ...], straight: tuple[Section, ...], jump: Jump | None
) -> tuple[Section, ...]:
    """The play order with the jump made: ``order`` up to it, then ``straight`` from its target.

    ``straight`` is the play order without repeats, used for the return.
    """
    if jump is None:
        return order
    played = list(_until(order, jump.at))
    played += _between(straight, jump.to, jump.stop)
    if jump.then is not None:
        played += _between(straight, jump.then, straight[-1].end if straight else jump.then)
    return tuple(played)


def _until(order: tuple[Section, ...], end: Fraction) -> list[Section]:
    """The sections played until the last time ``end`` is reached."""
    reached = [n for n, section in enumerate(order) if section.start < end <= section.end]
    if not reached:
        return list(order)
    return [*order[: reached[-1]], Section(order[reached[-1]].start, end)]


def _between(sections: tuple[Section, ...], start: Fraction, end: Fraction) -> list[Section]:
    """The sections clipped to ``start`` and ``end``, from the first that holds ``start``."""
    clipped: list[Section] = []
    for section in sections:
        if not clipped and not section.start <= start < section.end:
            continue
        piece = Section(section.start if clipped else start, min(section.end, end))
        if piece.start < piece.end:
            clipped.append(piece)
        if section.end >= end:
            break
    return clipped


def _bar_end(bars: tuple[Bar, ...], position: Fraction, length: Fraction) -> Fraction:
    return next((bar.end for bar in bars if bar.start <= position < bar.end), length)


def _bar_start(bars: tuple[Bar, ...], position: Fraction) -> Fraction:
    return next((bar.start for bar in bars if bar.start <= position < bar.end), position)
