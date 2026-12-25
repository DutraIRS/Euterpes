"""How high a note stands on its staff, and which note it is: each told from the other.

homr is surer of what a note is than of where it saw it, so a note is first looked for where its
pitch is written. Once it has found its printed head there, the head is surer still: the line or
the space it stands on is the note's, whatever homr took it for. homr is out by a step or two in
a run, and by more far over or under the staff, where there are ledger lines to count.
"""

from __future__ import annotations

import copy
import math
import re
from collections import Counter
from collections.abc import Callable, Collection, Iterator, Mapping, Sequence
from dataclasses import dataclass, field
from typing import Any

from euterpes.omr_accidentals import PLAIN
from euterpes.omr_lines import Lines, nearest_height
from euterpes.omr_made_up import without

Place = tuple[float, float]

ASTRAY = 2.5
"""How far up or down from where its pitch puts it homr may have seen a note, in staff spaces."""
SQUARE = 0.35
"""How far from the middle of its line or space a head may stand, in steps, and tell its step."""
NOT_TOLD = ""
"""The accidental of a note that was not read, until its head's place tells which note it is."""
NO_PITCH = "_", "."
"""How homr spells the pitch of a symbol that has none."""
_LETTERS = "CDEFGAB"
CLEF = re.compile(r"clef_([GFC])([1-5])")
"""A clef as homr writes it: its sign and the line it is on, counted from below."""
_CLEF_NOTE = {"G": 7 * 4 + 4, "F": 7 * 3 + 3, "C": 7 * 4}
"""The note each clef names, on its own line, in steps of the scale from the lowest C."""
KEY = re.compile(r"keySignature_(-?\d)")
"""A key as homr writes it: its sharps, or its flats under 0."""
_SHARPS = (3, 0, 4, 1, 5, 2, 6)
"""The letters that a key's sharps raise, in their order; its flats lower the same from the end."""


@dataclass(slots=True)
class Reading:
    """What was read of a part so far that says what a place on a staff means.

    Attributes:
        middle: The step on the middle line of each hand's staff, by its clef.
        key: The sharps of the key, or its flats under 0.
        said: How the notes of the bar so far are altered, by hand and step.
        before: The same of the bar before it: a tie carries that over the bar line.
    """

    middle: dict[str, int] = field(default_factory=dict)
    key: int = 0
    said: dict[tuple[str, int], str] = field(default_factory=dict)
    before: dict[tuple[str, int], str] = field(default_factory=dict)

    def take(self, symbol: Any) -> None:
        """Take a clef, a key or the end of a bar into account."""
        clef, key = CLEF.match(symbol.rhythm), KEY.match(symbol.rhythm)
        if clef:
            self.middle[hand_of(symbol)] = _CLEF_NOTE[clef[1]] - 2 * (int(clef[2]) - 3)
        elif key:
            self.key = int(key[1])
        elif "barline" in symbol.rhythm or symbol.rhythm.startswith("repeat"):
            self.before, self.said = self.said or self.before, {}

    def lift(self, hand: str, step: int) -> str:
        """The alteration, as homr writes it, of a note with no accidental printed at it."""
        plain = "_"
        if self.key > 0 and step % 7 in _SHARPS[: self.key]:
            plain = "#"
        elif self.key < 0 and step % 7 in _SHARPS[self.key :]:
            plain = "b"
        return self.said.get((hand, step), plain)

    def is_tied_over(self, hand: str, step: int, lift: str) -> bool:
        """Whether a note may be altered so by a tie from the bar before, with no sign printed."""
        return (hand, step) not in self.said and self.before.get((hand, step)) == lift


def with_the_clef_in_force(
    voice: Sequence[Any],
    is_printed: Callable[[Any], bool],
    is_other: Callable[[Any], bool] = lambda _clef: False,
) -> list[Any]:
    """The symbols homr read of a part, no line of it begun with another clef that is not there.

    homr makes a clef up where the edge of the paper has cut it off. The line goes on in the clef
    before it, and each note there is the one that this has on the same line or space. So does it
    after one that was made of another sign.

    Args:
        voice: The symbols, in homr's order.
        is_printed: Whether a clef homr read is printed there.
        is_other: Whether it is another sign that homr took for a clef.
    """
    out: list[Any] = []
    gone: set[int] = set()
    begun: set[str] = set()
    read, true = Reading(), Reading()
    for at, symbol in enumerate(voice):
        hand = hand_of(symbol)
        force = true.middle.get(hand)
        read.take(symbol)
        if symbol.rhythm == "newline":
            begun.clear()
        elif symbol.rhythm.startswith(("note", "rest")):
            begun.add(hand)
        elif symbol.rhythm.startswith("clef") and force is not None:
            made_up = is_other(symbol) or (hand not in begun and not is_printed(symbol))
            if made_up or read.middle.get(hand) == force:
                gone.add(at)
        if at not in gone:
            true.take(symbol)
        out.append(as_in_force(symbol, hand, read, true))
    return without(out, gone)


def as_in_force(symbol: Any, hand: str, read: Reading, true: Reading) -> Any:
    """A note read by one clef, as the clef in force has it on the same line or space."""
    step, middle, force = step_of(symbol.pitch), read.middle.get(hand), true.middle.get(hand)
    if step is None or middle is None or force is None or middle == force:
        return symbol
    plain = read.lift(hand, step)
    read.said[hand, step] = symbol.lift
    step += force - middle
    moved = _named(symbol, step, true.lift(hand, step) if symbol.lift == plain else None)
    true.said[hand, step] = moved.lift
    return moved


def as_high_as_written(voice: Sequence[Any], staves: Sequence[Lines], space: float) -> list[Any]:
    """The symbols homr read of a part, each note as high on the page as its pitch is on its staff.

    Where the heads of a chord touch, homr may see one two spaces off, nearer to the other hand's
    notes. The clef and the pitch say on which line or space the note stands, and where homr saw
    it, on which staff.

    Args:
        voice: The symbols, in homr's order.
        staves: The lines of the page's staves, in the same pixels.
        space: The staff space.
    """
    out: list[Any] = []
    unsure: dict[str, list[tuple[int, int]]] = {}  # each with how far its step is from mid staff
    last: dict[str, Lines] = {}
    for symbol, hand, down, _reading in _on_their_staves(voice):
        if symbol.rhythm == "newline":
            _on_the_staff_of(last, unsure, out)
            last.clear()
        if down is not None:
            height, on = nearest_height(staves, symbol.image_coordinates, down)
            if abs(height - symbol.image_coordinates[1]) <= ASTRAY * space:
                symbol = _seen_at(symbol, height)
                last[hand] = staves[on]
                _on_the_staff_of({hand: staves[on]}, unsure, out)
            else:
                unsure.setdefault(hand, []).append((len(out), down))
        out.append(symbol)
    _on_the_staff_of(last, unsure, out)
    return out


def with_steps_as_printed(
    voice: Sequence[Any],
    staves: Sequence[Lines],
    heads: Mapping[Place, str | None],
    over: Mapping[Place, str] | None = None,
) -> list[Any]:
    """The symbols of a part, each note at a printed head the note that the head's place says.

    It is altered as the sign before the head says; with none there, as the key and the notes
    before it in the bar have that step. Where that is unclear its accidental stays, if one was
    read at it. One whose accidental is ``NOT_TOLD`` was put in at its head, be that a small one.
    So is one that homr gave no pitch, and where no head is, it is none.

    Args:
        voice: The symbols, each note seen at its head.
        staves: The lines of the page's staves, in the same pixels.
        heads: What is printed before each of the page's heads, by the heads' middles
            (:func:`~euterpes.omr_accidentals.signs_at`).
        over: The accidentals set over heads, by the same: each is of that one note.
    """
    voice = _with_a_pitch_each(voice, heads)
    order, out = _from_the_left(voice), list(voice)
    lines = iter(_staves_of_hands(voice, staves))
    own = next(lines)
    read = _on_their_staves([voice[at] for at in order])
    for at, (symbol, hand, down, reading) in zip(order, read, strict=True):
        if symbol.rhythm == "newline":
            own = next(lines)
        if down is not None:
            step = reading.middle[hand] - down
            printed = plain = reading.lift(hand, step)
            at_head = symbol.image_coordinates in heads or symbol.lift == NOT_TOLD
            if at_head and hand in own:
                printed_step = reading.middle[hand] - _down(own[hand], symbol, down)
                if printed_step != step and printed_step >= 0:
                    printed = reading.lift(hand, printed_step)
                    symbol = _named(symbol, printed_step, printed if symbol.lift == plain else None)
                    step = printed_step
                sign = heads.get(symbol.image_coordinates)
                tied = reading.is_tied_over(hand, step, symbol.lift)
                if (sign == PLAIN and not tied) or (sign is None and symbol.lift == NOT_TOLD):
                    sign = reading.lift(hand, step)
                if sign and sign != symbol.lift:
                    symbol = _named(symbol, step, sign)
            reading.said[hand, step] = symbol.lift
            if over and symbol.image_coordinates in over:
                symbol = _named(symbol, step, over[symbol.image_coordinates])
        if symbol.lift == NOT_TOLD:
            symbol = copy.copy(symbol)
            symbol.lift = "_"
        out[at] = symbol
    return out


def _from_the_left(voice: Sequence[Any]) -> list[int]:
    """The numbers of the symbols in the order they are read in.

    Of what begins together the left one is first, for a sign holds for what is right of it.
    """
    moment, places = 0, []
    for at, symbol in enumerate(voice):
        moment += symbol.rhythm != "chord" and (at == 0 or voice[at - 1].rhythm != "chord")
        place = symbol.image_coordinates
        places.append((moment, float(place[0]) if place else -math.inf))
    return sorted(range(len(voice)), key=places.__getitem__)


def _with_a_pitch_each(voice: Sequence[Any], heads: Collection[Place]) -> list[Any]:
    """The symbols, the notes without a pitch to be told by their heads, and none at no head.

    One at a head that another note has is that note, read twice.
    """
    out, gone = list(voice), set()
    pitched = {each.image_coordinates for each in voice if step_of(each.pitch) is not None}
    for at, symbol in enumerate(voice):
        if not symbol.rhythm.startswith("note") or symbol.pitch not in NO_PITCH:
            continue
        if symbol.image_coordinates in heads and symbol.image_coordinates not in pitched:
            out[at] = copy.copy(symbol)
            out[at].pitch, out[at].lift = "C4", NOT_TOLD
        else:
            gone.add(at)
    return without(out, gone)


def _on_their_staves(voice: Sequence[Any]) -> Iterator[tuple[Any, str, int | None, Reading]]:
    """Each symbol with its hand, and for a note, how many steps under the middle line it is.

    None is said where it is no note, or was not seen, or has no clef before it.
    """
    reading = Reading()
    for symbol in voice:
        reading.take(symbol)
        hand, step = hand_of(symbol), step_of(symbol.pitch)
        middle = reading.middle.get(hand)
        known = symbol.image_coordinates and step is not None and middle is not None
        yield symbol, hand, middle - step if known else None, reading  # type: ignore[operator]


def _staves_of_hands(voice: Sequence[Any], staves: Sequence[Lines]) -> list[dict[str, Lines]]:
    """The staff of each hand on each line of music: the one most of its notes were seen on.

    A note homr took for quite another may stand where the other hand's staff has that one.
    """
    seen: list[Counter[tuple[str, int]]] = [Counter()]
    for symbol, hand, down, _reading in _on_their_staves(voice):
        if symbol.rhythm == "newline":
            seen.append(Counter())
        if down is not None:
            height, on = nearest_height(staves, symbol.image_coordinates, down)
            if height < math.inf:
                off = abs(height - symbol.image_coordinates[1])
                seen[-1][hand, on] += off <= staves[on].space  # one far off tells only for want
    return [
        {hand: staves[on] for (hand, on), _count in reversed(line.most_common())} for line in seen
    ]


def _down(lines: Lines, note: Any, down: int) -> int:
    """How many steps under the middle line of its staff a head is; ``down`` where it is unclear."""
    found = lines.down(*note.image_coordinates)
    return round(found) if abs(found - round(found)) <= SQUARE else down


def _on_the_staff_of(
    hands: Mapping[str, Lines], unsure: dict[str, list[tuple[int, int]]], voice: list[Any]
) -> None:
    """Put the notes homr saw far from any place of their pitch on the staff of those beside."""
    for hand, staff in hands.items():
        for at, down in unsure.pop(hand, ()):
            voice[at] = _seen_at(voice[at], staff.height(voice[at].image_coordinates[0], down))


def _seen_at(symbol: Any, height: float) -> Any:
    symbol = copy.copy(symbol)
    symbol.image_coordinates = (symbol.image_coordinates[0], height)
    return symbol


def _named(symbol: Any, step: int, lift: str | None) -> Any:
    """A note as another step of the scale, and altered so; as it was where None is given."""
    symbol = copy.copy(symbol)
    symbol.pitch = f"{_LETTERS[step % 7]}{step // 7}"
    symbol.lift = symbol.lift if lift is None else lift
    return symbol


def hand_of(symbol: Any) -> str:
    """Which of a part's staves a symbol is on, ``upper`` or ``lower``."""
    return str(symbol.position).rstrip("0123456789")


def step_of(pitch: str) -> int | None:
    """A pitch as homr writes it, such as C4, in steps of the scale; None for a rest's."""
    if len(pitch) != 2 or pitch[0] not in _LETTERS or not pitch[1].isdigit():
        return None
    return 7 * int(pitch[1]) + _LETTERS.index(pitch[0])
