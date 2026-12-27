"""What the engraver draws: glyphs, lines, beams, ties and text, in staff spaces, y downwards.

Every primitive may name the event it belongs to, so the painter can colour a selected note or
a practice mark, and a note head names which note of the event it is.
"""

from __future__ import annotations

import unicodedata
from dataclasses import dataclass, replace
from enum import Enum

from euterpes.core.engraving import metrics


class Anchor(Enum):
    """Which part of a text sits at its x."""

    LEFT = "left"
    CENTRE = "centre"
    RIGHT = "right"


class TextStyle(Enum):
    """How a text is set."""

    REGULAR = "regular"
    BOLD = "bold"
    ITALIC = "italic"
    BOLD_ITALIC = "bold italic"

    @property
    def bold(self) -> bool:
        """Whether the letters are bold."""
        return self in (TextStyle.BOLD, TextStyle.BOLD_ITALIC)

    @property
    def italic(self) -> bool:
        """Whether the letters lean."""
        return self in (TextStyle.ITALIC, TextStyle.BOLD_ITALIC)


def text_style(bold: bool, italic: bool) -> TextStyle:
    """The style of words set in bold, in italics, in both or in neither."""
    if bold:
        return TextStyle.BOLD_ITALIC if italic else TextStyle.BOLD
    return TextStyle.ITALIC if italic else TextStyle.REGULAR


BOLD_WIDTH = 1.15
"""How much wider bold words are than the plain ones a measure of the font tells of."""


def magnified(steps: float) -> float:
    r"""How much larger words are set some of LilyPond's size steps up: 6 steps double them."""
    return float(2 ** (steps / 6))


@dataclass(frozen=True, slots=True)
class Glyph:
    """A glyph of the music font, by its SMuFL name, with its origin at (x, y)."""

    x: float
    y: float
    name: str
    scale: float = 1.0
    event_id: int | None = None
    note: int | None = None

    def moved(self, dx: float, dy: float) -> Glyph:
        """The same glyph, moved."""
        at = self.x + dx, self.y + dy
        return Glyph(*at, self.name, self.scale, self.event_id, self.note)


@dataclass(frozen=True, slots=True)
class Line:
    """A straight line of a given thickness."""

    x1: float
    y1: float
    x2: float
    y2: float
    width: float
    event_id: int | None = None

    def moved(self, dx: float, dy: float) -> Line:
        """The same line, moved."""
        ends = self.x1 + dx, self.y1 + dy, self.x2 + dx, self.y2 + dy
        return Line(*ends, self.width, self.event_id)


@dataclass(frozen=True, slots=True)
class Polygon:
    """A filled polygon: a beam."""

    points: tuple[tuple[float, float], ...]
    event_id: int | None = None

    def moved(self, dx: float, dy: float) -> Polygon:
        """The same polygon, moved."""
        return Polygon(tuple([(x + dx, y + dy) for x, y in self.points]), self.event_id)


CURVE_ENDS = metrics.default("tieEndpointThickness")
"""How thick a tie or a slur is at its ends, which are round, in staff spaces."""


@dataclass(frozen=True, slots=True)
class Curve:
    """A tie or a slur, from ``start`` to ``end`` through two controls.

    ``thickness`` is how thick it is in the middle; its ends are :data:`CURVE_ENDS` thick.
    """

    start: tuple[float, float]
    control1: tuple[float, float]
    control2: tuple[float, float]
    end: tuple[float, float]
    thickness: float
    event_id: int | None = None

    @property
    def swell(self) -> float:
        """How far each edge stands off the curve at its controls, drawn with a pen of its ends.

        A curve comes three quarters of the way to its controls.
        """
        return max(self.thickness - CURVE_ENDS, 0.0) / 0.75 / 2

    def moved(self, dx: float, dy: float) -> Curve:
        """The same curve, moved."""

        def shift(point: tuple[float, float]) -> tuple[float, float]:
            return point[0] + dx, point[1] + dy

        return replace(
            self,
            start=shift(self.start),
            control1=shift(self.control1),
            control2=shift(self.control2),
            end=shift(self.end),
        )


@dataclass(frozen=True, slots=True)
class Piece:
    """A part of a line of words that is set in its own way; its measures are in staff spaces.

    Attributes:
        text: Its words.
        size: How large they are.
        style: How they are set.
        gap: How far after the part before it stands.
        apart: The room between its words; 0 for a space of the font.
    """

    text: str
    size: float
    style: TextStyle = TextStyle.REGULAR
    gap: float = 0.0
    apart: float = 0.0


@dataclass(frozen=True, slots=True)
class Text:
    """Words: a title, a bar number, a volta label. ``size`` is in staff spaces."""

    x: float
    y: float
    text: str
    size: float
    anchor: Anchor = Anchor.LEFT
    style: TextStyle = TextStyle.REGULAR
    event_id: int | None = None
    url: str = ""
    """The address the words link to, or empty."""
    justify: float = 0.0
    """The width to spread the words over, a justified line; 0 to set them as they come."""
    colour: str = ""
    r"""The colour the score asks for (``\with-color``), as ``#rrggbb`` or a CSS name; empty
    for the ink of the theme."""
    angle: float = 0.0
    r"""How far the words are turned about their middle, in degrees anticlockwise
    (``\rotate``)."""

    def moved(self, dx: float, dy: float) -> Text:
        """The same text, moved."""
        return replace(self, x=self.x + dx, y=self.y + dy)


@dataclass(frozen=True, slots=True)
class MixedText(Text):
    """Words that are not all set alike."""

    pieces: tuple[Piece, ...] = ()
    """The parts of the words, one after another."""


UNDERLINE = "̲"
r"""The combining low line ``\underline`` puts after each letter it underlines in a word."""


def underlined_runs(text: str) -> tuple[str, list[tuple[int, int]]]:
    r"""Words without their underline marks, and the stretches of letters marked, start to end.

    The painters draw a rule under each stretch: the mark itself does not keep under a raised
    letter (``\super``), standing apart from it as a glyph of its own.
    """
    plain: list[str] = []
    runs: list[tuple[int, int]] = []
    for char in text:
        if char != UNDERLINE:
            plain.append(char)
        elif plain:
            at = len(plain) - 1
            if runs and runs[-1][1] == at:
                runs[-1] = (runs[-1][0], at + 1)
            else:
                runs.append((at, at + 1))
    return "".join(plain), runs


RAISED_LIFT = 0.5
"""How far a rule under raised letters goes up with them, in the font's x-height."""


def raised(letters: str) -> bool:
    r"""Whether letters are all raised ones (``ᵗʰ``, as ``\super`` sets them)."""
    return bool(letters) and all(
        unicodedata.decomposition(letter).startswith("<super>") for letter in letters
    )


@dataclass(frozen=True, slots=True)
class Picture:
    r"""An image file, as ``\image`` puts one in a markup: set on ``x`` by its anchor, top at ``y``.

    ``height`` is in staff spaces; the width follows the image's own proportions. ``path`` is
    as written: the painter finds it beside the score, or among the bundled scores.
    """

    x: float
    y: float
    height: float
    path: str
    anchor: Anchor = Anchor.CENTRE
    event_id: int | None = None

    def moved(self, dx: float, dy: float) -> Picture:
        """The same picture, moved."""
        return replace(self, x=self.x + dx, y=self.y + dy)


type Primitive = Glyph | Line | Polygon | Curve | Text | Picture
"""Anything the engraver draws."""
