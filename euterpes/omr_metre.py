"""The metre a page prints, read off its own figures.

homr says where a time signature stands, and what its lower figure is. The upper one it works out
from the bars as it timed them: where it takes every semiquaver of a 3/4 bar for a triplet's, the
page comes out in 2/4, and nothing in the bars says otherwise. The figures on the page do. They
are compared, the staff lines left out, with those of the app's own music font: old plates and
new fonts draw them much alike. A sign that is plain to read is the metre. Of one that is
not, only metres that the bars come to are asked about, as they were read or as they are drawn, so
that a figure read wrong changes no bar.

A page that begins without a time signature goes on in the metre of the page before, whatever homr
works out from its bars.

homr also makes time signatures up, at the beginning of a line that prints none, and works out
another metre from there. It says they stand where the first note does. A real one has a place of
its own, with room before the first note.
"""

from __future__ import annotations

import copy
from collections import Counter
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from fractions import Fraction
from functools import lru_cache
from itertools import zip_longest
from typing import Any
from xml.etree import ElementTree

from euterpes.omr_made_up import Chord, bars_of, length_of, metres_over
from euterpes.omr_words import Staff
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

PIXELS = 16
"""How large a staff space is where the figures are compared."""
MARGIN = 0.3
"""How much of the page over and under the staff is compared too, in staff spaces."""
WIDE = 2.6
"""How wide a piece of the staff the figures are drawn in, in staff spaces."""
WIDTHS = (0.85, 1.0, 1.15)
"""How wide a page's figures may be, as shares of the font's."""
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
SIGNS = {Metre(4, 4): 0xE08A, Metre(2, 2): 0xE08B}
"""The metres that a C, or one with a stroke through it, may stand for."""


def without_made_up_metres(voice: Sequence[Any], space: float) -> list[Any]:
    """A page's symbols of one part without the time signatures seen where a note stands.

    Args:
        voice: The symbols, in homr's order.
        space: The staff space, in the pixels the symbols are placed in.
    """
    return [
        symbol
        for index, symbol in enumerate(voice)
        if not (is_metre(symbol) and _on_a_note(symbol, voice[index + 1 :], space))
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


def _begins_with_a_metre(voice: Sequence[Any]) -> bool:
    """Whether a time signature stands before the first bar line of a part."""
    for symbol in voice:
        if is_metre(symbol):
            return True
        if "barline" in symbol.rhythm or symbol.rhythm.startswith("repeat"):
            break
    return False


def _on_a_note(sign: Any, after: Sequence[Any], space: float) -> bool:
    for symbol in after:
        if symbol.rhythm.startswith(("note", "rest")) and symbol.image_coordinates:
            place = sign.image_coordinates
            return bool(place) and abs(symbol.image_coordinates[0] - place[0]) < ROOM * space
    return False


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
    staves = [staff for line in lines for staff in line]
    return {
        id(symbol): _likeness(page, staves, symbol.image_coordinates, space)
        for symbol in voice
        if is_metre(symbol) and symbol.image_coordinates and staves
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
    One that is plain to read is given the length it prints too (:func:`lengths_printed`).
    """
    bars, signs = bars_of(chords), metres_over(chords)
    new: dict[int, Any] = {}
    for sign in {id(sign): sign for sign in signs if id(sign) in seen}.values():
        length = _usual([bar for bar, over in zip(bars, signs, strict=True) if over is sign])
        likeness, unit = seen[id(sign)], int(sign.rhythm.split("/")[1])
        plain = _plain(likeness)
        if plain:
            new[id(sign)] = copy.copy(sign)
            new[id(sign)].rhythm = f"timeSignature/{plain.unit}"
            new[id(sign)].printed = plain.length
            continue
        alike = {metre.unit: how for metre, how in likeness.items() if metre.length == length}
        best = max(alike, key=lambda each: alike[each], default=unit)
        surely = best != unit and alike[best] - alike.get(unit, 0.0) >= SURER
        if surely and alike[best] >= SURE:
            new[id(sign)] = copy.copy(sign)
            new[id(sign)].rhythm = f"timeSignature/{best}"
    return [new.get(id(symbol), symbol) for symbol in voice]


def _plain(likeness: Likeness) -> Metre | None:
    """The metre that a time signature can only be, None where another looks much like it."""
    best = max(likeness, key=lambda metre: likeness[metre])
    others = [how for metre, how in likeness.items() if metre != best]
    sure = likeness[best] >= PLAIN and likeness[best] - max(others, default=0.0) >= SURER
    return best if sure else None


def lengths_printed(lengths: Sequence[Fraction], chords: Sequence[Any]) -> list[Fraction]:
    """How long the bars are under each time signature of a part: as it says where it is plain.

    Args:
        lengths: What homr works out from the bars, one for each time signature.
        chords: homr's symbols, those that begin together in one ``SymbolChord``.
    """
    first = [chord.symbols[0] for chord in chords if chord.symbols]
    signs = [symbol for symbol in first if is_metre(symbol)]
    said = [getattr(sign, "printed", None) for sign in signs]
    return [own or length for length, own in zip_longest(lengths, said[: len(lengths)])]


def _usual(bars: Sequence[Sequence[Chord]], plain: bool = False) -> Fraction:
    """The length most of these bars have; the first one's where as many have another."""
    return Counter(length_of(bar, plain) for bar in bars).most_common(1)[0][0]


def _alike(likeness: Likeness, length: Fraction) -> float:
    """How much a time signature looks like a metre of bars so long; 0 where there is none."""
    return max((how for metre, how in likeness.items() if metre.length == length), default=0.0)


def _likeness(
    page: Any, staves: Sequence[Staff], place: tuple[float, float], space: float
) -> Likeness:
    """How much what stands at a place looks like each metre: on the nearer staff that has one.

    homr sees the time signature of a pair of staves between them, or on either.
    """
    import cv2

    x, y = place
    near = sorted(staves, key=lambda staff: abs((staff.top + staff.bottom) / 2 - y))[:2]
    seen = dict.fromkeys(METRES, 0.0)
    for staff in near:
        piece = _piece(page, staff, x, space)
        if piece is None:  # off the page, or nothing but the staff
            continue
        for metre, drawn in _drawings():
            how = float(cv2.matchTemplate(piece, drawn, cv2.TM_CCOEFF_NORMED).max())
            seen[metre] = max(seen[metre], how)
    return seen


def _piece(page: Any, staff: Staff, x: float, space: float) -> Any:
    """The staff around a place, its ink light, as large as the drawings, without its lines.

    None where it would run off the page, or where nothing stands on the lines.
    """
    import cv2
    import numpy

    top, size = _lines_at(page, staff, x, staff.height / 4 or space)
    aside, over = (WIDE / 2 + 1) * size, (MARGIN + 0.35) * size
    rows = round(top - over), round(top + 4 * size + over)
    columns = round(x - aside), round(x + aside)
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
