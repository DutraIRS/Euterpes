"""The metre a page prints, read off its own figures.

homr says where a time signature stands, and what its lower figure is. The upper one it reads
too where it can, and such a sign is kept as it read it. Where it cannot, the bars do not say it:
with every semiquaver of a 3/4 bar taken for a triplet's they come to 2/4. The figures on the
page do. They are compared, the staff lines left out, with those of the app's own music font:
old plates and new fonts draw them much alike. A sign that is plain to read is the metre. Of one
that is not, only metres that the bars come to are asked about, as they were read or as they are
drawn, so that a figure read wrong changes no bar.

A page that begins without a time signature goes on in the metre of the page before, whatever homr
works out from its bars.

homr passes over the time signatures of many studies that begin in the middle of a page. They are
looked for before the first note of each line of music. It also makes some up, at the beginning of
a line that prints none, and works out another metre from there. It says they stand where the
first note does. A real one has a place of its own, with room before the first note.
"""

from __future__ import annotations

import copy
import itertools
from collections import Counter
from collections.abc import Iterable, Iterator, Mapping, Sequence
from dataclasses import dataclass
from fractions import Fraction
from functools import lru_cache
from typing import Any
from xml.etree import ElementTree

from euterpes.omr_guard_law import Metres
from euterpes.omr_made_up import Chord, bars_of, length_of, metres_over
from euterpes.omr_words import Box, Staff
from euterpes.paths import resource_path

ROOM = 1.5
"""How far from a time signature, across, the first note or rest after it stands at least."""
SURE = 0.6
"""How much a page looks like a metre, at least, to be read as it: homr may have seen the time
signature where none stands, and bare lines or notes look a little like every one."""
SURER = 0.04
"""How much more a page looks like one metre than like another, at least, to be read as it."""
PLAIN = 0.8
"""How much a page looks like a metre, at least, to be read as it whatever its bars come to."""

A_METRE = 0.9
"""How much a page looks like some metre, at least, to have one there, whichever it is."""
TOGETHER = 0.65
"""How much all staves of a line do, on the average and at one place, to have one there: it is
printed in every staff, and what else looks like it is not. Only bar lines and stems go through
all of them, and look like a 1, and whole bars' rests stand in all, and look a little like a C."""

HALF = 1.0
"""How far a time signature goes to either side of its middle, in staff spaces."""

CLEF = 2.5
"""How far from the beginning of its staff a time signature stands at least, in staff spaces."""

PIXELS = 16
"""How large a staff space is where the figures are compared."""
MARGIN = 0.3
"""How much of the page over and under the staff is compared too, in staff spaces."""
WIDE = 2.6
"""How wide a piece of the staff the figures are drawn in, in staff spaces."""
WIDTHS = (0.85, 1.0, 1.15)
"""How wide a page's figures may be, as shares of the font's."""
ASIDE = 9
"""How many of these pixels wide the place is where the figures of a line's staves stand, one over
the other: a scan leans a little."""
OFF = 0.6
"""How far off, up or down, the staff's own lines may be from where it was found, in spaces."""
LINE = 0.13
"""How thick a staff line is, in staff spaces."""
FAINT = 40
"""How dark a printed sign is at least, of 255."""

FIGURES = 0xE080
"""The font's 0 for a time signature; the other figures follow it."""


@dataclass(frozen=True, slots=True)
class Metre:
    """A time signature: so many of a note value to a bar."""

    beats: int
    unit: int
    sign: str = ""
    """``common`` for a C and ``cut`` for one with a stroke, as MusicXML says; else figures."""

    @property
    def length(self) -> Fraction:
        """How long its bars are, in semibreves."""
        return Fraction(self.beats, self.unit)


Likeness = Mapping[Metre, float]
"""How much what stands on the page looks like each metre, 1 at most."""

METRES = tuple(
    Metre(beats, unit)
    for unit, counts in (
        (2, (2, 3, 4)),
        (4, (1, 2, 3, 4, 5, 6, 7, 9)),
        (8, (2, 3, 4, 5, 6, 7, 9, 12)),
    )
    for beats in counts
)
SIGNS = {Metre(4, 4, "common"): 0xE08A, Metre(2, 2, "cut"): 0xE08B}
"""A C, and one with a stroke through it, in the music font."""


def without_made_up_metres(
    voice: Sequence[Any], space: float, *, by_rests: bool = True
) -> list[Any]:
    """A page's symbols of one part without the time signatures seen where a note stands.

    Args:
        voice: The symbols, in homr's order.
        space: The staff space, in the pixels the symbols are placed in.
        by_rests: Whether one that a rest stands on is none either: the rests must have been given
            the places they are printed at, for homr's are often a little off.
    """
    kinds = ("note", "rest") if by_rests else ("note",)
    return [
        symbol
        for index, symbol in enumerate(voice)
        if not (is_metre(symbol) and _is_on_one(symbol, voice[index + 1 :], kinds, space))
    ]


def is_metre(symbol: Any) -> bool:
    """Whether a symbol of homr's is a time signature."""
    return bool(symbol.rhythm.startswith("timeSignature"))


def without_unprinted_metres(score: ElementTree.Element, voices: Sequence[Sequence[Any]]) -> None:
    """Tell the time signatures that homr adds to a page that begins without one.

    homr gives such a page a metre in quarters, worked out from its bars. Music prints its metre
    once: the page goes on in that of the page before. What homr added is left out where another
    part of the page prints one, and elsewhere marked as not printed.

    Args:
        score: What homr wrote of a page.
        voices: The symbols that each of its parts was written from.
    """
    begins = [part.find("measure") for part in score.findall("part")]
    printed = [_begins_with_a_metre(voice) for voice in voices]
    for measure, own in zip(begins, printed, strict=False):
        if own or measure is None:
            continue
        for attributes in measure.findall("attributes"):
            for time in attributes.findall("time"):
                if any(printed):
                    attributes.remove(time)
                else:
                    time.set("print-object", "no")


def without_lone_metres(score: ElementTree.Element, goes_on: bool) -> None:
    """Leave out the time signatures that fewer than half of a page's parts have in their bar.

    One stands on every staff. The figure of a tuplet that is taken for one stands on its own.
    Parts that were not read with as many bars each cannot be told by one another.

    Args:
        score: What homr wrote of a page.
        goes_on: Whether the page goes on in a metre that is known. Where a piece begins, one staff
            on which the metre was seen has it for all.
    """
    parts = [part.findall("measure") for part in score.findall("part")]
    if len({len(measures) for measures in parts}) > 1:
        return
    for together in list(zip(*parts, strict=True))[0 if goes_on else 1 :]:
        printed = [
            [(each, time) for each in bar.findall("attributes") for time in _printed_in(each)]
            for bar in together
        ]
        if 2 * sum(map(bool, printed)) < len(parts):
            for attributes, time in (one for own in printed for one in own):
                attributes.remove(time)


def _printed_in(attributes: ElementTree.Element) -> list[ElementTree.Element]:
    """The time signatures among a bar's attributes that the page prints."""
    return [time for time in attributes.findall("time") if time.get("print-object") != "no"]


def _begins_with_a_metre(voice: Sequence[Any]) -> bool:
    """Whether a time signature stands before the first bar line of a part."""
    for symbol in voice:
        if is_metre(symbol):
            return True
        if "barline" in symbol.rhythm or symbol.rhythm.startswith("repeat"):
            break
    return False


def _is_on_one(sign: Any, after: Sequence[Any], kinds: tuple[str, ...], space: float) -> bool:
    """Whether a sign stands where the first note or rest after it does, if that is of a kind."""
    first = next(
        (s for s in after if s.rhythm.startswith(("note", "rest")) and s.image_coordinates), None
    )
    if first is None or not first.rhythm.startswith(kinds) or not sign.image_coordinates:
        return False
    return bool(abs(first.image_coordinates[0] - sign.image_coordinates[0]) < ROOM * space)


def metres_at(
    voices: Iterable[Sequence[Any]], page: Any, lines: Sequence[Sequence[Staff]], space: float
) -> list[Box]:
    """Where the time signatures of a page are printed, each on the staves of its line.

    Args:
        voices: The symbols of each part, in homr's order.
        page: The page's picture, in grey.
        lines: The staves of each line of music, in the same pixels.
        space: The staff space.
    """
    boxes = []
    for symbol in itertools.chain(*voices):
        if is_metre(symbol) and symbol.image_coordinates and any(lines):
            for staff, first, looks in _seen_at(page, lines, symbol.image_coordinates, space):
                how, at = max(looks.values())
                size = staff.height / 4 or space
                if how >= SURE:
                    x = first + at * size / PIXELS
                    boxes.append((x - HALF * size, staff.top, x + HALF * size, staff.bottom))
    return boxes


def metres_seen(
    voice: Sequence[Any], page: Any, lines: list[list[Staff]], space: float
) -> dict[int, Likeness]:
    """How much each time signature of a part looks like each metre, by the symbol's ``id``.

    Args:
        voice: The symbols, in homr's order.
        page: The page's picture, in grey.
        lines: The staves of each line of music, in the same pixels.
        space: The staff space.
    """
    lines = [line for line in lines if line]
    return {
        id(symbol): _likeness(page, lines, symbol.image_coordinates, space)
        for symbol in voice
        if is_metre(symbol) and symbol.image_coordinates and lines
    }


def lengths_as_drawn(
    chords: Sequence[Chord], seen: Mapping[int, Likeness]
) -> list[Fraction | None]:
    """How long each bar is by the metre printed over it, where that is longer than it was read.

    None where the page does not tell: most bars under the metre come to one length as they were
    read and to another with their triplets plain, and the page has to look more like the second.
    """
    bars, signs = bars_of(chords), metres_over(chords)
    told: dict[int, Fraction | None] = {}
    for sign in {id(sign): sign for sign in signs if id(sign) in seen}.values():
        own = [bar for bar, over in zip(bars, signs, strict=True) if over is sign]
        read, drawn = _usual(own), _usual(own, plain=True)
        alike = {length: _alike(seen[id(sign)], length) for length in (read, drawn)}
        surely = alike[read] > 0 and alike[drawn] - alike[read] >= SURER
        told[id(sign)] = drawn if surely and alike[drawn] >= SURE else None
    return [told.get(id(sign)) for sign in signs]


def with_units_as_printed(
    voice: Sequence[Any], chords: Sequence[Chord], seen: Mapping[int, Likeness]
) -> list[Any]:
    """A page's symbols of one part, each time signature over the note value the page prints.

    homr says 8 for the 4 of some, and 3/4 comes out as 6/8. The bars have to be mended by then.
    One that is plain to read is spelled with both its figures, which homr then writes as they
    are; one that is not keeps the figures homr read, if it read both. A C is told from the
    figures it stands for (:func:`say_signs`).
    """
    bars, signs = bars_of(chords), metres_over(chords)
    new: dict[int, Any] = {}
    for sign in {id(sign): sign for sign in signs if id(sign) in seen}.values():
        own = [bar for bar, over in zip(bars, signs, strict=True) if over is sign]
        length = _usual(own)
        likeness, unit = seen[id(sign)], int(sign.rhythm.split("/")[1])
        plain = _plain(likeness) or _told_by(own, likeness)
        if plain is None and _has_figures(sign):
            continue  # homr read its figures, and the page says no others plainly
        metre = plain or _of_bars_so_long(likeness, length, unit)
        if metre is not None:
            new[id(sign)] = copy.copy(sign)
            new[id(sign)].rhythm = _spelled(metre, plain is not None)
            new[id(sign)].drawn = metre
            new[id(sign)].printed = plain.length if plain else None
    return [new.get(id(symbol), symbol) for symbol in voice]


def _has_figures(sign: Any) -> bool:
    """Whether homr read a time signature's upper figure too, and not its note value alone."""
    return bool(sign.rhythm.removeprefix("timeSignature").split("/")[0])


def _spelled(metre: Metre, whole: bool) -> str:
    """A metre as homr spells a time signature: with both figures, or the note value alone.

    With the note value alone homr works the upper figure out from the bars.
    """
    return f"timeSignature{metre.beats if whole else ''}/{metre.unit}"


def metre_left(voice: Sequence[Any], before: Fraction | None) -> Fraction | None:
    """How long the bars at the end of a page are, to go on so on the next one.

    As the last metre printed on it says; ``before`` where it prints none; None where the last is
    not plain to read.
    """
    signs = [symbol for symbol in voice if is_metre(symbol)]
    return getattr(signs[-1], "printed", None) if signs else before


def _of_bars_so_long(likeness: Likeness, length: Fraction, unit: int) -> Metre | None:
    """The metre of bars so long that the page looks most like; over homr's unit when in doubt."""
    alike = [metre for metre in likeness if metre.length == length]
    best = max(alike, key=lambda metre: likeness[metre], default=None)
    own = max(
        (metre for metre in alike if metre.unit == unit),
        key=lambda metre: likeness[metre],
        default=None,
    )
    if best is None or best.unit == unit:
        return best
    surely = likeness[best] - (likeness[own] if own else 0.0) >= SURER
    return best if surely and likeness[best] >= SURE else own


def say_signs(score: ElementTree.Element, voices: Sequence[Sequence[Chord]]) -> None:
    """Say which of the time signatures homr wrote are drawn as a C, or as one with a stroke.

    homr writes one for each it read, in their order; a page that begins without one is given
    another, which :func:`without_unprinted_metres` has told apart by then. A part with another
    number of them than it has signs is left as it is.

    Args:
        score: What homr wrote of a page.
        voices: The symbols each of its parts was written from, those that begin together in one
            list, as :func:`with_units_as_printed` left them.
    """
    for part, chords in zip(score.findall("part"), voices, strict=False):
        signs = [chord[0] for chord in chords if chord and is_metre(chord[0])]
        times = [time for time in part.iter("time") if time.get("print-object") != "no"]
        if len(signs) != len(times):
            continue
        for sign, time in zip(signs, times, strict=True):
            drawn = getattr(sign, "drawn", None)
            figures = time.findtext("beats"), time.findtext("beat-type")
            if drawn and drawn.sign and figures == (str(drawn.beats), str(drawn.unit)):
                time.set("symbol", drawn.sign)


def metres_at_the_end(
    score: ElementTree.Element, before: Metres | None = None
) -> list[tuple[str, str] | None]:
    """The two figures each part of a page ends in, for the page after it to go on in.

    A part that the page prints no time signature for ends in that of the page ``before``, and in
    None where that is not known: what homr worked out from its bars is none.
    """
    said: list[tuple[str, str] | None] = []
    for at, part in enumerate(score.findall("part")):
        times = part.findall("measure/attributes/time")
        printed = [time for time in times if time.get("print-object") != "no"]
        if printed:
            said.append((printed[-1].findtext("beats", ""), printed[-1].findtext("beat-type", "")))
        else:
            said.append(before[at] if before and at < len(before) else None)
    return said


def _plain(likeness: Likeness) -> Metre | None:
    """The metre that a time signature can only be, None where another looks much like it.

    A 5 is never plain: old plates draw the top of a 3 flat, and it looks like one.
    """
    best = _surely_one(likeness)
    return best if best and best.beats != 5 else None


def _told_by(bars: Sequence[Sequence[Chord]], likeness: Likeness) -> Metre | None:
    """Which of some metres that look alike most bars are as long as; None where as many are not.

    A 3 and a 9 differ by a stroke. The other bars were misread, whatever they come to.
    """
    best = max(likeness.values())
    alike = [each for each, how in likeness.items() if how >= PLAIN and best - how < SURER]
    long = Counter(length_of(bar) for bar in bars)
    alike.sort(key=lambda metre: (long[metre.length], likeness[metre]), reverse=True)
    others = [long[each.length] for each in alike if each.length != alike[0].length]
    return alike[0] if alike and long[alike[0].length] > max(others, default=0) else None


def _surely_one(likeness: Likeness) -> Metre | None:
    """The metre that a piece of the page looks most like, if it is surely a time signature."""
    best = max(likeness, key=lambda metre: likeness[metre])
    others = [how for metre, how in likeness.items() if metre != best]
    sure = likeness[best] >= PLAIN and likeness[best] - max(others, default=0.0) >= SURER
    return best if sure else None


def with_metres_passed_over(
    voice: Sequence[Any], page: Any, lines: Sequence[Sequence[Staff]], space: float
) -> list[Any]:
    """A page's symbols of one part, with the time signatures homr did not see.

    Many a study begins in the middle of a page, and homr passes over its metre. It stands
    before the first note of a line of music, or of a bar where the metre changes.

    Args:
        voice: The symbols, in homr's order.
        page: The page's picture, in grey.
        lines: The staves of each line of music, in the same pixels.
        space: The staff space.
    """
    found: list[Any] = []
    lines = [line for line in lines if line]
    begins, bar_line = True, None
    for symbol in voice:
        if symbol.rhythm == "newline":
            begins, bar_line = True, None
        elif is_metre(symbol):
            begins = False
        elif "barline" in symbol.rhythm or symbol.rhythm.startswith("repeat"):
            begins, bar_line = bool(symbol.image_coordinates), symbol.image_coordinates
        elif begins and symbol.rhythm.startswith(("note", "rest")):
            begins = False
            if symbol.image_coordinates and lines:
                found += _metre_before(symbol, bar_line, page, lines, space)
        found.append(symbol)
    return found


def _metre_before(
    first: Any,
    bar_line: tuple[float, float] | None,
    page: Any,
    lines: Sequence[Sequence[Staff]],
    space: float,
) -> list[Any]:
    """The time signature between a bar line, or the clef of a staff, and the first note after."""
    x, y = first.image_coordinates
    line, staff = min(
        ((line, staff) for line in lines for staff in line),
        key=lambda each: abs((each[1].top + each[1].bottom) / 2 - y),
    )
    space = staff.height / 4 or space
    left = staff.left + CLEF * space if bar_line is None else bar_line[0]
    columns = round(left), round(x - space)
    if columns[1] - columns[0] < (WIDE * WIDTHS[-1] + 0.4) * space:  # no room for one
        return []
    piece = _piece(page, staff, columns, space)
    if piece is None:
        return []
    seen = _looks_like([piece])
    metre = _one_of(seen)
    if metre is None and len(line) > 1:
        pieces = [_piece(page, each, columns, each.height / 4 or space) for each in line]
        if all(each is not None for each in pieces):
            seen = _looks_like(pieces)
            metre = _one_of_all(seen)
    if metre is None:
        return []
    sign = type(first)(_spelled(metre, True), position=first.position)
    along = seen[metre][1] / piece.shape[1]
    place = columns[0] + along * (columns[1] - columns[0]), (staff.top + staff.bottom) / 2
    sign.image_coordinates = place
    return [sign]


def _one_of(seen: Mapping[Metre, tuple[float, float]]) -> Metre | None:
    """The metre in a piece of a staff; its bars say which of those that look alike."""
    likeness = {each: how for each, (how, _at) in seen.items()}
    best = max(likeness, key=likeness.__getitem__)
    return _surely_one(likeness) or (best if likeness[best] >= A_METRE else None)


def _one_of_all(seen: Mapping[Metre, tuple[float, float]]) -> Metre | None:
    """The metre in all staves of a line, by what these look like together."""
    best = max(seen, key=lambda metre: seen[metre][0])
    is_figures = best.beats > 1 and not best.sign
    return best if seen[best][0] >= TOGETHER and is_figures else None


def _usual(bars: Sequence[Sequence[Chord]], plain: bool = False) -> Fraction:
    """The length most of these bars have; the first one's where as many have another."""
    return Counter(length_of(bar, plain) for bar in bars).most_common(1)[0][0]


def _alike(likeness: Likeness, length: Fraction) -> float:
    """How much a time signature looks like a metre of bars so long; 0 where there is none."""
    return max((how for metre, how in likeness.items() if metre.length == length), default=0.0)


def _likeness(
    page: Any, lines: Sequence[Sequence[Staff]], place: tuple[float, float], space: float
) -> Likeness:
    """How much what stands at a place looks like each metre: on the nearer staff that has one.

    homr sees the time signature of a pair of staves between them, or on either. That of the next
    line of music may be another.
    """
    seen = dict.fromkeys((*METRES, *SIGNS), 0.0)
    for _staff, _first, looks in _seen_at(page, lines, place, space):
        for metre, (how, _at) in looks.items():
            seen[metre] = max(seen[metre], how)
    return seen


def _seen_at(
    page: Any, lines: Sequence[Sequence[Staff]], place: tuple[float, float], space: float
) -> Iterator[tuple[Staff, int, dict[Metre, tuple[float, float]]]]:
    """The two nearest staves of the line at a place that have anything there, and its looks.

    With them comes the column of the page from where that is looked at.
    """

    def away(staff: Staff) -> float:
        return abs((staff.top + staff.bottom) / 2 - y)

    x, y = place
    line = min((line for line in lines if line), key=lambda line: min(map(away, line)))
    for staff in sorted(line, key=away)[:2]:
        aside = (WIDE / 2 + 1) * (staff.height / 4 or space)
        piece = _piece(page, staff, (round(x - aside), round(x + aside)), space)
        if piece is not None:  # not off the page, and more than the staff
            yield staff, round(x - aside), _looks_like([piece])


def _looks_like(pieces: Sequence[Any]) -> dict[Metre, tuple[float, float]]:
    """How much pieces of staves look like each metre, and how far along they do so most.

    They are one over the other on the page, and the metre is at one place in all of them.
    """
    import cv2
    import numpy

    looks = dict.fromkeys((*METRES, *SIGNS), (0.0, 0.0))
    long = min(piece.shape[1] for piece in pieces)
    pieces = [piece[:, :long] for piece in pieces]
    inked = [numpy.cumsum(numpy.append(0, piece.max(axis=0) >= FAINT)) for piece in pieces]
    for metre, drawn in _drawings():
        wide = drawn.shape[1]
        along = numpy.zeros(long - wide + 1, numpy.float32)
        for piece, ink in zip(pieces, inked, strict=True):
            like = cv2.matchTemplate(piece, drawn, cv2.TM_CCOEFF_NORMED).max(axis=0)
            like[ink[wide:] == ink[:-wide]] = 0.0  # OpenCV finds bare paper to be like anything
            if len(pieces) > 1:
                like = cv2.dilate(like, numpy.ones((ASIDE, 1), numpy.uint8)).ravel()
            along += like / len(pieces)
        at = int(along.argmax())
        looks[metre] = max(looks[metre], (float(along[at]), at + wide / 2))
    return looks


def _piece(page: Any, staff: Staff, columns: tuple[int, int], space: float) -> Any:
    """The staff between two columns, its ink light, as large as the drawings, without its lines.

    None where it would run off the page, or where nothing stands on the lines.
    """
    import cv2
    import numpy

    top, size = _lines_at(page, staff, sum(columns) / 2, staff.height / 4 or space)
    over = (MARGIN + 0.35) * size
    rows = round(top - over), round(top + 4 * size + over)
    if rows[0] < 0 or columns[0] < 0 or rows[1] > page.shape[0] or columns[1] > page.shape[1]:
        return None
    piece = 255 - page[slice(*rows), slice(*columns)]
    scale = PIXELS / size
    how = cv2.INTER_AREA if scale < 1 else cv2.INTER_LINEAR
    piece = cv2.resize(piece, None, fx=scale, fy=scale, interpolation=how)
    lines = numpy.median(piece, axis=1, keepdims=True)  # a staff line runs all along its row
    piece = numpy.clip(piece - lines, 0, 255).astype(numpy.float32)
    return cv2.GaussianBlur(piece, (0, 0), 1.2) if piece.max() >= FAINT else None


def _lines_at(page: Any, staff: Staff, x: float, space: float) -> tuple[float, float]:
    """Where a staff's top line is at a place across the page, and its staff space there."""
    import numpy

    first = max(0, round(staff.top - 2 * space))
    beside = slice(max(0, round(x - 5 * space)), max(0, round(x + 5 * space)))
    strip = page[first : round(staff.bottom + 2 * space), beside]
    if not strip.size:
        return staff.top, space
    dark = numpy.convolve(255 - strip.astype(float).mean(1), numpy.ones(3) / 3, "same")
    rows = numpy.arange(len(dark))
    found = []
    for size in numpy.linspace(0.96 * space, 1.04 * space, 9):
        for top in numpy.arange(staff.top - OFF * space, staff.top + OFF * space, 1.0) - first:
            on = numpy.interp(top + size * numpy.arange(5), rows, dark).mean()
            between = numpy.interp(top + size * (numpy.arange(6) - 0.5), rows, dark).mean()
            found.append((on - between, top + first, size))
    _darker, top, size = max(found)
    return float(top), float(size)


@lru_cache(maxsize=1)
def _drawings() -> list[tuple[Metre, Any]]:
    """Each metre as the app's font draws it on a staff, light on dark, in each width."""
    import cv2

    looks = [
        (metre, [(_figures(metre.beats), 1.0), (_figures(metre.unit), 3.0)]) for metre in METRES
    ]
    looks += [(metre, [(chr(sign), 2.0)]) for metre, sign in SIGNS.items()]
    drawings = []
    for metre, rows in looks:
        drawn = cv2.GaussianBlur(_on_a_staff(rows), (0, 0), 1.6)
        drawings += [(metre, cv2.resize(drawn, None, fx=wide, fy=1)) for wide in WIDTHS]
    return drawings


def _figures(number: int) -> str:
    return "".join(chr(FIGURES + int(figure)) for figure in str(number))


def _on_a_staff(rows: list[tuple[str, float]]) -> Any:
    """Signs of the font on a piece of staff, each row centred so far under the top line.

    Where the staff lines run nothing is drawn: they are taken out of the page, sign and all.
    """
    import numpy
    from PIL import Image, ImageDraw, ImageFont

    font = ImageFont.truetype(str(resource_path("fonts", "Bravura.otf")), 4 * PIXELS)
    size = round(WIDE * PIXELS), round((4 + 2 * MARGIN) * PIXELS)
    picture = Image.new("L", size, 0)
    draw = ImageDraw.Draw(picture)
    for text, down in rows:
        left, _top, right, _bottom = draw.textbbox((0, 0), text, font=font, anchor="ls")
        across = (size[0] - left - right) / 2
        draw.text((across, (MARGIN + down) * PIXELS), text, font=font, fill=255, anchor="ls")
    drawn = numpy.array(picture, numpy.float32)
    for line in range(5):
        middle, half = (MARGIN + line) * PIXELS, LINE * PIXELS / 2
        drawn[round(middle - half) : round(middle + half) + 1] = 0
    return drawn
