"""Writing simple notes as partwise MusicXML, for formats read through the MusicXML reader.

ABC and MEI are read into the few plain records below, bar by bar, and written out as the
MusicXML the program already reads (:mod:`euterpes.core.importers.musicxml`). That reader
then does what every import needs: bar lines, repeats and their endings, voices, spacer rests
for marks no note takes, and the score model itself.
"""

from __future__ import annotations

import math
from collections.abc import Iterable, Iterator, Mapping, Sequence
from dataclasses import dataclass, field, replace
from fractions import Fraction
from itertools import chain, repeat
from xml.etree import ElementTree

from euterpes.core.duration import Duration
from euterpes.core.importers.key_rooms import say_key_left
from euterpes.core.importers.musicxml import PIECE
from euterpes.core.importers.placing import half_width
from euterpes.core.model import Clef, TextRun
from euterpes.core.musicxml_names import (
    BEAMS_MARKED,
    CREATORS,
    GRACE_SLURS,
    MARGIN_CREDITS,
    NOTE_TYPES,
    OPEN_TIES,
    PAGE_NUMBER,
    SIDELESS,
    STAFF_NAMES,
    TEXT_CREDIT,
    TEXT_UNDER_CREDIT,
    stand_at,
    stand_on_side,
    tell_arpeggio,
)
from euterpes.core.pitch import Key, Pitch

_STEPS = "CDEFGAB"
_CLEFS = {
    Clef.TREBLE: ("G", "2"),
    Clef.BASS: ("F", "4"),
    Clef.ALTO: ("C", "3"),
    Clef.TENOR: ("C", "4"),
    Clef.TREBLE_8VB: ("G", "2"),
    Clef.SOPRANO: ("C", "1"),
    Clef.MEZZOSOPRANO: ("C", "2"),
    Clef.BARITONE: ("C", "5"),
}

MARKS = {
    "glissando": "glissando",
    "staccato": "articulations/staccato",
    "staccatissimo": "articulations/staccatissimo",
    "accent": "articulations/accent",
    "tenuto": "articulations/tenuto",
    "marcato": "articulations/strong-accent",
    "portato": "articulations/detached-legato",
    "breathe": "articulations/breath-mark",
    "caesura": "articulations/caesura",
    "trill": "ornaments/trill-mark",
    "mordent": "ornaments/mordent",
    "prall": "ornaments/inverted-mordent",
    "turn": "ornaments/turn",
    "reverseturn": "ornaments/inverted-turn",
    "upbow": "technical/up-bow",
    "downbow": "technical/down-bow",
    "flageolet": "technical/harmonic",
    "open": "technical/open-string",
    "snappizzicato": "technical/snap-pizzicato",
    "fermata": "fermata",
    "arpeggio": "arpeggiate",
    **{
        name: f"ornaments/other-ornament={name}"
        for name in (
            "prallprall",
            "prallmordent",
            "upprall",
            "downprall",
            "upmordent",
            "downmordent",
            "pralldown",
            "prallup",
            "shortfermata",
            "longfermata",
            "verylongfermata",
            "veryshortfermata",
            "henzeshortfermata",
            "henzelongfermata",
            "stopped",
            "halfopen",
            "thumb",
            "lineprall",
            "slashturn",
            "haydnturn",
            "signumcongruentiae",
            "accentus",
            "ictus",
            "segno",
            "coda",
            "espressivo",
            "lheel",
            "rheel",
            "ltoe",
            "rtoe",
        )
    },
}
"""Where MusicXML writes each mark, by the name the program gives it. A mark with no element of
its own is an ``other-ornament`` whose text is its name, after the ``=``."""


class Unprinted(tuple[int, int]):
    """A tuplet's ratio, (notes, in the time of), whose figure and bracket the page does not show.

    A group of beamed notes that the bar's sum makes a tuplet carries no figure when the
    printed one stands over its first group only (or over another staff's). It is written with
    neither figure nor bracket, so that the page is reproduced as printed. Equal to the plain
    pair, so the notes' lengths are read the same.
    """

    __slots__ = ()


class Over(tuple[int, int]):
    """A tuplet's ratio whose figure the page has over its notes. Equal to the plain pair."""

    __slots__ = ()


class Under(tuple[int, int]):
    """A tuplet's ratio whose figure the page has under its notes. Equal to the plain pair."""

    __slots__ = ()


ACCIDENTALS = {2: "double-sharp", 1: "sharp", 0: "natural", -1: "flat", -2: "flat-flat"}
"""The MusicXML name of the sign for each alteration."""

TREMOLO_TYPES = ("single", "start", "stop")
"""The MusicXML ``tremolo`` type, by ``Sounding.tremolo_pair``."""

NO_FIGURE = {"show-number": "none", "bracket": "no"}
"""The attributes of a MusicXML ``tuplet`` that shows neither its figure nor its bracket."""


@dataclass(frozen=True, slots=True)
class WordLook:
    """How words at a note are printed, and where.

    Attributes:
        bold: Whether they are bold.
        italic: Whether they are italic.
        size: Their size in points; 0 where it is not known.
        beside: How far right of the left of the note they begin, in staff spaces.
        across: How far right of the middle of the note their own middle is.
        under: How far under the staff's top line the line their letters stand on is; None if
            not known.
    """

    bold: bool = False
    italic: bool = False
    size: float = 0.0
    beside: float = 0.0
    across: float = 0.0
    under: float | None = None


@dataclass
class Sounding:
    """A note, a chord or a rest.

    Attributes:
        length: How long it lasts, a whole note being 1; nothing for a grace note.
        pitches: What sounds; none for a rest.
        shown: The note value it is drawn as, before any tuplet; None to work it out.
        ties: For each pitch, whether it is tied to the next note.
        tie_sides: For each pitch, which side of it that tie is on: 1 over it, -1 under it, 0
            where that is not known; empty for none known.
        reminders: For each pitch, whether an accidental is printed that the key and the bar
            already say; empty for none.
        tuplet: The tuplet it sits in, as (notes, in the time of), or None.
        around: The tuplet that ``tuplet`` is a part of, or None.
        marks: Names of :data:`MARKS`, and the ties with one end, of ``OPEN_TIES``.
        slur_side: Which side of the notes the slurs that begin at it are on: 1 over them, -1
            under them, 0 where that is not known.
        marks_below: Those of ``marks`` that are printed under it, the others standing over it;
            None where nothing says it.
        mark_spots: Where its marks and its fingers are printed: (the mark, or the finger, how
            far the middle of its ink is right of the middle of the nearest head and how far
            under the staff's top line, in staff spaces), the fingers from the top.
        arpeggio: The arrow of its arpeggio's line, ``up``, ``down`` or none, and whether the line
            goes on through another staff.
        dynamic_above: Whether its dynamic stands over the staff.
        words: Words at the note, each with whether they stand below the staff.
        hairpin: ``crescendo``, ``diminuendo`` or ``stop``, beginning at the note; a hairpin set
            as words and dashes (``cresc.``) is ``crescendo text`` or ``diminuendo text``.
        hairpin_above: Whether the hairpin stands over the staff.
        dynamic_at: How far the middle of its dynamic is printed right of its own, and the line
            the letters stand on under the staff's top line, in staff spaces; None if not known.
        hairpin_at: How far the hairpin's middle is printed under the staff's top line.
        lyrics: The syllables sung on it: (verse from 1, text, syllabic, extender).
        sung_under: How far under the top line of its staff the first verse of its line of music
            stands, in staff spaces; None where that is not known.
        hidden: It takes its time but is not printed: a rest, for a voice that enters later, or
            what a note has left when it goes on over a bar line.
        word_looks: For each of ``words``, how it is printed and where.
        fingers: For each pitch, its finger and whether it is set below the notes; None for none.
        more_fingers: Fingerings beyond one for each pitch, each with whether it is set below: a
            digit, or a change of finger on one key (``3-5``).
        pedal: ``start``, ``stop`` or ``change``: the sustain pedal at the note; or
            ``sostenuto down`` or ``sostenuto up``.
        trill_line: ``start`` or ``stop``, or both: the line after a ``tr`` that begins at the
            note, sign and all, or ends before it.
        line_words: Words over the staff that a dashed line carries on from the note: ``rit. - -``.
        line_ends: Whether such a line, begun at an earlier note, ends at this one.
        octave: The octave sign from this note on: 1 for 8va, 2 for 15ma, -1 and -2 for those
            below, 0 where one ends; None where nothing changes. The pitches are the ones that
            sound.
    """

    length: Fraction
    pitches: tuple[Pitch, ...] = ()
    shown: Duration | None = None
    ties: tuple[bool, ...] = ()
    tie_sides: tuple[int, ...] = ()
    reminders: tuple[bool, ...] = ()
    tuplet: tuple[int, int] | None = None
    tuplet_start: bool = False
    tuplet_stop: bool = False
    around: tuple[int, int] | None = None
    around_start: bool = False
    around_stop: bool = False
    slur_starts: int = 0
    slur_stops: int = 0
    slur_side: int = 0
    marks: tuple[str, ...] = ()
    marks_below: tuple[str, ...] | None = None
    mark_spots: tuple[tuple[str, float, float], ...] = ()
    arpeggio: tuple[str, bool] = ("", False)
    dynamic: str = ""
    dynamic_above: bool = False
    words: tuple[tuple[str, bool], ...] = ()
    hairpin: str = ""
    hairpin_above: bool = False
    dynamic_at: tuple[float, float] | None = None
    hairpin_at: float | None = None
    grace: bool = False
    grace_slash: bool = False
    whole_bar: bool = False
    staff: int = 1
    lyrics: tuple[tuple[int, str, str, bool], ...] = ()
    sung_under: float | None = None
    hidden: bool = False
    word_looks: tuple[WordLook, ...] = ()
    fingers: tuple[tuple[int, bool] | None, ...] = ()
    more_fingers: tuple[tuple[str, bool], ...] = ()
    pedal: str = ""
    trill_line: str = ""
    line_words: str = ""
    line_ends: bool = False
    octave: int | None = None
    strokes: int = 0
    tremolo_pair: int = 0
    """1 for the first and 2 for the second of two notes joined by tremolo beams (``strokes``
    of them), each of which lasts as long as ``length`` says; 0 for neither."""
    beam: str = ""
    """``begin`` or ``end`` on the first and the last note of a beam."""
    group: int = -1
    """The beam it is on, by its number in its line of music; -1 for none."""
    clef: Clef | None = None
    """The clef that changes on its staff just before it, inside a bar; None for no change."""
    over: Fraction = Fraction(0)
    """How much of ``length`` is after the end of the bar: a page with bar lines between its staves
    only has notes ring on over them. The next bar's voice begins with the rest of the note, a
    ``hidden`` one with the same pitches. MusicXML ties the two with a tie it does not print; a
    rest is written as short as its bar leaves it, with the value it shows."""
    chord: int = 0
    """Which chord of the pages it was read from, from 1; 0 for a rest that is not printed."""
    stem: int = 0
    """Which way its stem goes: 1 up, -1 down; 0 when that is not known, or it has none."""
    height: Pitch | None = None
    """For a rest, the note at whose height it stands, as ``\\rest`` after it sets one there."""
    at: float | None = None
    """How far the middle of its heads, or of the rest, is from where the ``width`` of its bar is
    measured from, in millimetres; None where nothing says it."""

    @property
    def in_time_of(self) -> tuple[int, int] | None:
        """So many notes in the time of so many: its tuplet's, times that of the one around it."""
        if self.tuplet is None or self.around is None:
            return self.tuplet
        return self.tuplet[0] * self.around[0], self.tuplet[1] * self.around[1]


@dataclass
class Tempo:
    """A tempo mark: so many beats of ``beat`` a minute (0 for none), and words.

    With a ``size``, in points, it is known where it stands: ``along`` is how far right of its
    bar's start it begins and ``over`` how far over the line's first staff its letters stand, in
    staff spaces.
    """

    beat: Fraction
    per_minute: float
    words: str = ""
    up_to: float = 0
    """The other end of a range of beats a minute; 0 for none."""
    size: float = 0.0
    along: float = 0.0
    over: float = 0.0


@dataclass
class Sheet:
    """The sheet a file was set on. Millimetres, of a sheet ``enlarged`` as many times.

    Attributes:
        width: The page's width.
        height: The page's height.
        space: The distance between two lines of a staff.
        margins: The margins: top, bottom, left, right.
        enlarged: How many times larger everything is given than it is on the paper, the texts'
            letters too: a miniature score is read as if through a glass.
    """

    width: float
    height: float
    space: float
    margins: tuple[float, float, float, float]
    enlarged: float = 1.0


@dataclass
class LinePlace:
    """Where a line of the page stands. Millimetres.

    Attributes:
        left: From the left margin to the left end of its staves (the indent).
        top: From the top margin to the top line of its first staff: for a page's first line.
        gap: From the bottom line of the line before to its top line: for a page's other lines.
        staff_gaps: From each staff's bottom line to the top line of the staff under it.
    """

    left: float = 0.0
    top: float | None = None
    gap: float | None = None
    staff_gaps: tuple[float, ...] = ()


@dataclass(frozen=True, slots=True)
class BarMark:
    """A mark over the bar line that a bar begins at.

    Attributes:
        text: The letter or the figure of a rehearsal mark; empty for a sign.
        sign: ``segno`` or ``coda``; empty for a rehearsal mark.
        frame: What is drawn around the letter: ``square``, ``circle`` or ``none``.
        bold: Whether the letter is bold.
        italic: Whether it is in italics.
    """

    text: str = ""
    sign: str = ""
    frame: str = "none"
    bold: bool = False
    italic: bool = False


@dataclass
class Bar:
    """One measure of a part.

    Attributes:
        voices: The notes of each voice, by its name, in the order they sound.
        time: A new time signature, as (beats, beat value, symbol); the symbol is ``common``,
            ``cut`` or empty.
        ending: The numbers of a volta ending that begins here, such as ``1`` or ``1,2``.
        ending_stop: Whether the ending running ends with this bar.
        style: How its right bar line is drawn: ``light-light``, ``light-heavy`` or
            ``heavy-heavy`` (the two thick lines between two repeats), or plain.
        continues: Whether it is the rest of the bar before, which a repeat sign or a double
            bar cuts in two.
        number: The number printed over the beginning of the line that starts with it; 0 for none.
        new_line: Whether a line of the page begins with this bar.
        new_page: Whether a page begins with this bar.
        place: Where the line that begins with this bar stands.
        width: From the bar line before it (for a line's first bar: from the staves' left end)
            to its own bar line, in millimetres.
        piece: Whether another score of a file that holds several begins with this bar.
        headings: The lines of that score's heading, from the top.
        staves: The staves of the score this bar begins, when it begins one (0 for none).
        groups: How the staves of that score are joined at the left, as (``brace`` or
            ``bracket``, the first staff, the last), from 1; None where nothing tells.
        names: Those of its staves with a name: (staff, the name, the short name).
    """

    voices: dict[str, list[Sounding]] = field(default_factory=dict)
    key: Key | None = None
    staff_keys: dict[int, Key] = field(default_factory=dict)
    """A key that begins here on one staff only (a part in another key), by staff from 1."""
    time: tuple[int, int, str] | None = None
    time_hidden: bool = False
    """Whether its time signature is not printed."""
    clefs: dict[int, Clef] = field(default_factory=dict)
    transposes: dict[int, int] = field(default_factory=dict)
    """For a staff, semitones from a written note to the note that sounds from here on."""
    rhythms: set[int] = field(default_factory=set)
    """The staves of one line, whose notes have no pitch, by staff from 1."""
    full: set[int] = field(default_factory=set)
    """The staves of five lines again, that had one in the piece before."""
    tempo: Tempo | None = None
    pickup: bool = False
    repeat_start: bool = False
    repeat_end: bool = False
    ending: str = ""
    ending_stop: bool = False
    style: str = ""
    continues: bool = False
    number: int = 0
    new_line: bool = False
    new_page: bool = False
    place: LinePlace | None = None
    width: float | None = None
    piece: bool = False
    headings: tuple[Heading, ...] = ()
    staves: int = 0
    groups: tuple[tuple[str, int, int], ...] | None = None
    names: tuple[tuple[int, str, str], ...] = ()
    marks: tuple[BarMark, ...] = ()
    """What stands over the bar line it begins at."""
    rested: tuple[int, bool] | None = None
    """How many bars of rest from this one on print as one, and whether with the old signs of a
    few bars instead of a thick bar; None where they do not."""


@dataclass
class Part:
    """A part: its name, its staves and its bars."""

    name: str = ""
    staves: int = 1
    bars: list[Bar] = field(default_factory=list)


@dataclass(frozen=True, slots=True)
class Text:
    """A text printed over the music, its lines one under the other as they are on the page.

    Attributes:
        lines: Its lines.
        bold: Whether it is bold.
        italic: Whether it is italic.
        centred: Whether its lines are set around one middle.
        page: The page it stands on under the music, from 1; 0 for one over the music.
        left: How far from the left margin it begins, in millimetres, under the music.
    """

    lines: tuple[str, ...]
    bold: bool = False
    italic: bool = False
    centred: bool = False
    page: int = 0
    left: float = 0.0


@dataclass(frozen=True, slots=True)
class Heading:
    """A line of the heading of a piece after the first: what it is called, who made it.

    Attributes:
        text: The words.
        size: Their size in points.
        bold: Whether they are bold.
        italic: Whether they are italic.
        side: Where the line stands: ``left``, ``center`` or ``right``.
        over: How far over the music its letters stand, in millimetres.
    """

    text: str
    size: float
    bold: bool = False
    italic: bool = False
    side: str = "left"
    over: float = 0.0


type Face = tuple[float, bool, bool]
"""How words are set: their size, whether they are bold and whether they are italic."""


@dataclass(frozen=True, slots=True)
class TitleLine:
    """How a line of the titles is printed.

    Attributes:
        size: Its size in points.
        base: How far under the top of the page the line its letters stand on is, in millimetres.
        bold: Whether it is bold.
        italic: Whether it is italic.
        lines: The words line by line, where they stand on several; empty for one.
        align: How those lines stand on one another: ``left``, ``center`` or ``right``.
        faces: The size of each of those lines, whether it is bold and whether italic, where
            they are not all as the first.
    """

    size: float
    base: float
    bold: bool = False
    italic: bool = False
    lines: tuple[str, ...] = ()
    align: str = "left"
    faces: tuple[Face, ...] = ()


@dataclass(frozen=True, slots=True)
class MarginLine:
    """A line printed in the margin of the pages.

    Attributes:
        edge: ``head`` or ``foot``.
        text: Its words.
        side: ``left``, ``center`` or ``right``.
        pages: Which pages print it: ``all``, the ``first``, the ``later`` ones or the ``last``.
        bold: Whether it is bold.
        italic: Whether it is italic.
        size: How much larger than LilyPond's text it is, in its steps.
        base: How far under the top of its page the line its letters stand on is, in
            millimetres; None when that is not known.
        left: How far from the left of the page it begins, in millimetres, where it stands at
            neither edge of the music nor in the middle; None for one that does.
        runs: Its pieces, where they are not all set alike; ``text`` is then all their words.
    """

    edge: str
    text: str
    side: str
    pages: str = "all"
    bold: bool = False
    italic: bool = False
    size: float = 0
    base: float | None = None
    left: float | None = None
    runs: tuple[TextRun, ...] = ()


@dataclass(frozen=True, slots=True)
class Margins:
    """What the pages print in their margins.

    Attributes:
        lines: Their running heads and feet, each from the top, then from the left.
        first: The number of the first page; None when the pages have none.
        place: Where the number stands: ``bottom-right``.
        on_first: Whether the first page prints its number.
    """

    lines: tuple[MarginLine, ...]
    first: int | None = None
    place: str = ""
    on_first: bool = True


@dataclass(frozen=True, slots=True)
class BarNumbers:
    """How the lines of the pages are numbered.

    Attributes:
        shown: Whether a line begins with the number of its first bar.
        size: The size of the numbers, in points.
        bold: Whether they are bold.
        italic: Whether they are in italics.
        side: The side of them that is at the staff's left end: ``left``, ``center``, ``right``.
        over: How far over the staff they stand, in staff spaces.
    """

    shown: bool
    size: float = 0.0
    bold: bool = False
    italic: bool = False
    side: str = "right"
    over: float = 0.0


@dataclass(frozen=True, slots=True)
class LyricLines:
    """How the syllables sung are set.

    Attributes:
        size: Their size, in points.
        bold: Whether they are bold.
        italic: Whether they are in italics.
        under: How far below the top line of their staff each verse stands, in staff spaces.
    """

    size: float
    bold: bool = False
    italic: bool = False
    under: tuple[float, ...] = ()


@dataclass(frozen=True, slots=True)
class Dress:
    """What a score's pages say around the music.

    Attributes:
        texts: The texts printed over it, and under it.
        margins: What stands in the pages' margins.
        titles: How the fields of the header are printed, by name.
        numbers: How its lines are numbered; None when that is not known.
        lyrics: How what is sung is set; None when that is not known.
        key_lefts: How far from the left end of its staff the key signature of each line begins,
            in staff spaces.
    """

    texts: tuple[Text, ...] = ()
    margins: Margins | None = None
    titles: Mapping[str, TitleLine] = field(default_factory=dict)
    numbers: BarNumbers | None = None
    lyrics: LyricLines | None = None
    key_lefts: Sequence[float] = ()


def to_musicxml(
    parts: list[Part],
    header: dict[str, str],
    sheet: Sheet | None = None,
    dress: Dress = Dress(),
) -> bytes:
    """The parts as a partwise MusicXML file, with the header's title, composer and the rest.

    With a ``sheet`` the layout is written too: the page, the lines and pages the bars begin,
    where each line stands and how wide each bar is. The texts between the titles and the music
    are credits of the type ``TEXT_CREDIT``, those under it of ``TEXT_UNDER_CREDIT``, the lines
    of the margins of ``MARGIN_CREDITS``.
    """
    root = ElementTree.Element("score-partwise", version="4.0")
    notes = (n for part in parts for bar in part.bars for v in bar.voices.values() for n in v)
    beamed = any(note.beam for note in notes)
    _header(root, header, sheet, beamed)
    if sheet is not None:
        for name, line in dress.titles.items():
            _title_credit(root, name, header[name], line, sheet)
    _texts(root, dress.texts, sheet)
    if dress.margins is not None:
        write_margins(root, dress.margins, sheet)
    part_list = ElementTree.SubElement(root, "part-list")
    for number, part in enumerate(parts, 1):
        entry = ElementTree.SubElement(part_list, "score-part", id=f"P{number}")
        ElementTree.SubElement(entry, "part-name").text = part.name
    for number, part in enumerate(parts, 1):
        _write_part(ElementTree.SubElement(root, "part", id=f"P{number}"), part, sheet)
    first = root.find("part/measure")
    if dress.numbers is not None and first is not None:
        write_bar_numbers(first, dress.numbers)
    if dress.lyrics is not None:
        write_lyric_lines(root, dress.lyrics)
    say_key_left(root, dress.key_lefts)
    _as_small_as_printed(root, sheet)
    written: bytes = ElementTree.tostring(root, encoding="utf-8")
    return written


def _texts(root: ElementTree.Element, texts: Iterable[Text], sheet: Sheet | None) -> None:
    """The texts printed over the music and under it, each a credit."""
    for text in texts:
        kind = TEXT_UNDER_CREDIT if text.page else TEXT_CREDIT
        words = _credit(root, kind, "\n".join(text.lines), text, max(text.page, 1))
        if text.centred:
            words.set("justify", "center")
        elif text.page and sheet is not None:
            words.set("default-x", _tenths(sheet, sheet.margins[2] + text.left))


def _as_small_as_printed(root: ElementTree.Element, sheet: Sheet | None) -> None:
    """Give the letters of a sheet that was read enlarged the size they have on the paper.

    Lengths are in tenths of a staff space, which the scaling of the file makes as small.
    """
    if sheet is None or sheet.enlarged == 1:
        return
    for words in root.iterfind(".//*[@font-size]"):
        words.set("font-size", f"{float(words.get('font-size', 0)) / sheet.enlarged:.2f}")


def _tenths(sheet: Sheet, millimetres: float) -> str:
    return f"{millimetres / sheet.space * 10:.2f}"


def _defaults(root: ElementTree.Element, sheet: Sheet) -> None:
    """The scaling, the page and its margins, in tenths of a staff space."""
    defaults = ElementTree.SubElement(root, "defaults")
    scaling = ElementTree.SubElement(defaults, "scaling")
    ElementTree.SubElement(scaling, "millimeters").text = f"{4 * sheet.space / sheet.enlarged:.4f}"
    ElementTree.SubElement(scaling, "tenths").text = "40"
    layout = ElementTree.SubElement(defaults, "page-layout")
    ElementTree.SubElement(layout, "page-height").text = _tenths(sheet, sheet.height)
    ElementTree.SubElement(layout, "page-width").text = _tenths(sheet, sheet.width)
    margins = ElementTree.SubElement(layout, "page-margins", type="both")
    top, bottom, left, right = sheet.margins
    for name, value in (("left", left), ("right", right), ("top", top), ("bottom", bottom)):
        ElementTree.SubElement(margins, f"{name}-margin").text = _tenths(sheet, value)


def _credit(
    root: ElementTree.Element,
    kind: str,
    text: str,
    style: Text | MarginLine | TitleLine,
    page: int = 1,
) -> ElementTree.Element:
    """Add words of a type to a page, the first unless another is given, in their style."""
    credit = ElementTree.SubElement(root, "credit", page=str(page))
    ElementTree.SubElement(credit, "credit-type").text = kind
    words = ElementTree.SubElement(credit, "credit-words")
    words.text = text
    _style(words, style.bold, style.italic)
    return words


def write_bar_numbers(measure: ElementTree.Element, numbers: BarNumbers) -> None:
    """Say at the first measure of a part how its lines are numbered."""
    printed = measure.find("print")
    if printed is None:
        printed = ElementTree.Element("print")
        measure.insert(0, printed)
    said = ElementTree.SubElement(printed, "measure-numbering")
    said.text = "system" if numbers.shown else "none"
    if numbers.shown:
        _style(said, numbers.bold, numbers.italic)
        said.set("font-size", f"{numbers.size:g}")
        said.set("halign", numbers.side)
        said.set("default-y", f"{10 * numbers.over:.1f}")


_LEVEL = 0.5
"""How far a line of words is out of its place for the file to say so, in tenths of a space."""


def write_lyric_lines(root: ElementTree.Element, lines: LyricLines) -> None:
    """Say how the syllables of a score are set: once their letters, and each one's height.

    A verse stands at one height all through; a line of music whose words are lower, as low
    notes push them, or higher says by how much.
    """
    defaults = root.find("defaults")
    if defaults is not None:
        font = ElementTree.SubElement(defaults, "lyric-font")
        font.set("font-size", f"{lines.size:.2f}")
        _style(font, lines.bold, lines.italic)
    for lyric in root.iter("lyric"):
        verse = int(lyric.get("number", "1"))
        own = lyric.attrib.pop("default-y", None)
        if verse > len(lines.under):
            continue
        lyric.set("default-y", f"{-10 * lines.under[verse - 1]:.1f}")
        higher = 0.0 if own is None else float(own) + 10 * lines.under[0]
        if abs(higher) >= _LEVEL:
            lyric.set("relative-y", f"{higher:.1f}")


def _style(words: ElementTree.Element, bold: bool, italic: bool) -> None:
    if italic:
        words.set("font-style", "italic")
    if bold:
        words.set("font-weight", "bold")


def _title_credit(
    root: ElementTree.Element, name: str, text: str, line: TitleLine, sheet: Sheet
) -> None:
    """Say how a field of the header is printed, on a credit of its own."""
    words = _credit(root, name, "\n".join(line.lines) or text, line)
    if line.lines:
        words.set("justify", line.align)
    words.set("font-size", f"{line.size:g}")
    words.set("default-y", _tenths(sheet, sheet.height - line.base))
    if line.faces:
        write_lines(root.findall("credit")[-1], line.lines, line.faces)


def write_lines(
    credit: ElementTree.Element, lines: Sequence[str], faces: Sequence[Face], points: float = 1.0
) -> None:
    """Say each line of a credit in words of its own, as it is set.

    The first is in the credit already. ``points`` is how many points sizes are told in.
    """
    credit[-1].text = lines[0]
    for line, (size, bold, italic) in zip(lines[1:], faces[1:], strict=True):
        words = ElementTree.SubElement(credit, "credit-words")
        words.text = f"\n{line}"
        words.set("font-size", f"{size * points:.2f}")
        _style(words, bold, italic)


def write_margins(root: ElementTree.Element, margins: Margins, sheet: Sheet | None) -> None:
    """The lines of the pages' margins, and where their number stands."""
    for line in margins.lines:
        words = _credit(root, f"{MARGIN_CREDITS}{line.edge}-{line.pages}", line.text, line)
        words.set("justify", line.side)
        words.set("font-size", f"{line.size:g}")
        if line.runs:
            _write_runs(root[-1], words, line.runs)
        if sheet is not None and line.base is not None:
            words.set("default-y", _tenths(sheet, sheet.height - line.base))
        if sheet is not None and line.left is not None:
            words.set("default-x", _tenths(sheet, line.left))
    fields = root.find("identification/miscellaneous")
    if margins.first is not None and fields is not None:
        ElementTree.SubElement(
            fields, "miscellaneous-field", name=PAGE_NUMBER
        ).text = f"{margins.first} {margins.place} {'yes' if margins.on_first else 'no'}"


def _write_runs(
    credit: ElementTree.Element, first: ElementTree.Element, runs: Sequence[TextRun]
) -> None:
    """Say the pieces of a line one after another, each as it is set.

    Words a room of their own apart are pieces too, each so far after the one before it.
    """
    apart = [
        (word, run, run.word_space if number else run.gap)
        for run in runs
        for number, word in enumerate(run.text.split() if run.word_space else [run.text])
    ]
    for at, (text, run, room) in enumerate(apart):
        words = ElementTree.SubElement(credit, "credit-words") if at else first
        words.text = text
        words.set("font-size", f"{run.size:g}")
        _style(words, "bold" in run.style, "italic" in run.style)
        if room:
            words.set("relative-x", f"{10 * room:.2f}")


def _header(
    root: ElementTree.Element, header: dict[str, str], sheet: Sheet | None, beamed: bool = False
) -> None:
    """The title, the subtitle (as a credit of its own type) and who wrote the music."""
    if header.get("title"):
        work = ElementTree.SubElement(root, "work")
        ElementTree.SubElement(work, "work-title").text = header["title"]
    identification = ElementTree.SubElement(root, "identification")
    for name, kind in CREATORS.items():
        if header.get(name):
            ElementTree.SubElement(identification, "creator", type=kind).text = header[name]
    fields = ElementTree.SubElement(identification, "miscellaneous")
    ElementTree.SubElement(fields, "miscellaneous-field", name=GRACE_SLURS).text = "yes"
    if beamed:
        ElementTree.SubElement(fields, "miscellaneous-field", name=BEAMS_MARKED).text = "yes"
    for name in ("subsubtitle", "instrument", "meter", "piece", "opus"):
        if header.get(name):
            ElementTree.SubElement(fields, "miscellaneous-field", name=name).text = header[name]
    if sheet is not None:
        _defaults(root, sheet)
    for kind in ("subtitle", "dedication"):
        if header.get(kind):
            credit = ElementTree.SubElement(root, "credit", page="1")
            ElementTree.SubElement(credit, "credit-type").text = kind
            ElementTree.SubElement(credit, "credit-words").text = header[kind]


def _divisions(part: Part) -> int:
    """The divisions of a quarter note that time every note of the part exactly."""
    found = 1
    for bar in part.bars:
        for notes in bar.voices.values():
            for note in notes:
                found = math.lcm(found, (note.length * 4).denominator, (note.over * 4).denominator)
    return found


def _print(measure: ElementTree.Element, bar: Bar, sheet: Sheet, first: bool) -> None:
    """A ``print`` element: where a new line or page begins, and where its line stands."""
    if not (bar.new_line or bar.new_page or bar.place is not None):
        return
    printed = ElementTree.SubElement(measure, "print")
    if bar.new_page and not first:
        printed.set("new-page", "yes")
    elif (bar.new_line or bar.new_page) and not first:
        printed.set("new-system", "yes")
    place = bar.place
    if place is None:
        return
    system = ElementTree.SubElement(printed, "system-layout")
    margins = ElementTree.SubElement(system, "system-margins")
    ElementTree.SubElement(margins, "left-margin").text = _tenths(sheet, place.left)
    ElementTree.SubElement(margins, "right-margin").text = "0.00"
    if place.top is not None:
        ElementTree.SubElement(system, "top-system-distance").text = _tenths(sheet, place.top)
    if place.gap is not None:
        ElementTree.SubElement(system, "system-distance").text = _tenths(sheet, place.gap)
    for number, gap in enumerate(place.staff_gaps, 2):
        staff = ElementTree.SubElement(printed, "staff-layout", number=str(number))
        ElementTree.SubElement(staff, "staff-distance").text = _tenths(sheet, gap)


def _write_part(element: ElementTree.Element, part: Part, sheet: Sheet | None = None) -> None:
    divisions = _divisions(part)
    for number, bar in enumerate(part.bars, 1):
        measure = ElementTree.SubElement(element, "measure", number=str(number))
        if (bar.pickup and number == 1) or (bar.continues and number > 1):
            measure.set("implicit", "yes")
        if bar.number:
            measure.set("text", str(bar.number))
        if sheet is not None:
            if bar.width is not None:
                measure.set("width", _tenths(sheet, bar.width))
            _print(measure, bar, sheet, first=number == 1)
        _left_barline(measure, bar)
        if bar.piece:
            _piece(measure, bar.headings, sheet)
        _attributes(measure, bar, part, divisions if number == 1 else None)
        _ensemble(measure, bar)
        _bar_marks(measure, bar)
        if bar.tempo is not None:
            _tempo(measure, bar.tempo)
        _voices(measure, bar, divisions, sheet)
        _right_barline(measure, bar)


def _piece(measure: ElementTree.Element, headings: Iterable[Heading], sheet: Sheet | None) -> None:
    """Mark a measure as one that another piece begins at, under its heading."""
    mark = ElementTree.SubElement(measure, "direction")
    kind = ElementTree.SubElement(mark, "direction-type")
    ElementTree.SubElement(kind, "other-direction").text = PIECE
    for heading in headings:
        kind = ElementTree.SubElement(mark, "direction-type")
        words = ElementTree.SubElement(kind, "words", justify=heading.side)
        words.set("font-size", f"{heading.size:.1f}")
        words.set("font-weight", "bold" if heading.bold else "normal")
        words.set("font-style", "italic" if heading.italic else "normal")
        if sheet is not None:
            words.set("default-y", _tenths(sheet, heading.over))
        words.text = heading.text


def _bar_marks(measure: ElementTree.Element, bar: Bar) -> None:
    for mark in bar.marks:
        direction = ElementTree.SubElement(measure, "direction", placement="above")
        kind = ElementTree.SubElement(direction, "direction-type")
        if mark.sign:
            ElementTree.SubElement(kind, mark.sign)
            continue
        words = ElementTree.SubElement(kind, "rehearsal", enclosure=mark.frame)
        words.text = mark.text
        if mark.italic:
            words.set("font-style", "italic")
        if mark.bold:
            words.set("font-weight", "bold")


def _voices(measure: ElementTree.Element, bar: Bar, divisions: int, sheet: Sheet | None) -> None:
    """The notes of each voice, and where each stands on the sheet when there is one."""
    back = Fraction(0)
    for index, (name, notes) in enumerate(bar.voices.items()):
        if index and back:
            ElementTree.SubElement(
                ElementTree.SubElement(measure, "backup"), "duration"
            ).text = str(int(back * 4 * divisions))
        for note in notes:
            _note(measure, note, name, divisions)
            if sheet is not None:
                _place(measure[-len(note.pitches or (None,)) :], note, sheet)
        back = sum((note.length - note.over for note in notes), Fraction(0))


def _left_barline(measure: ElementTree.Element, bar: Bar) -> None:
    if not (bar.repeat_start or bar.ending):
        return
    barline = ElementTree.SubElement(measure, "barline", location="left")
    if bar.ending:
        ending = ElementTree.SubElement(barline, "ending", number=bar.ending, type="start")
        ending.text = bar.ending.replace(",", ". ") + "."
    if bar.repeat_start:
        ElementTree.SubElement(barline, "repeat", direction="forward")


def _right_barline(measure: ElementTree.Element, bar: Bar) -> None:
    if not (bar.repeat_end or bar.ending_stop or bar.style):
        return
    barline = ElementTree.SubElement(measure, "barline", location="right")
    style = bar.style
    if bar.repeat_end and style != "heavy-heavy":
        style = "light-heavy"
    if style:
        ElementTree.SubElement(barline, "bar-style").text = style
    if bar.ending_stop:
        ElementTree.SubElement(barline, "ending", number="1", type="stop")
    if bar.repeat_end:
        ElementTree.SubElement(barline, "repeat", direction="backward")


def _ensemble(measure: ElementTree.Element, bar: Bar) -> None:
    """The braces and brackets of a score's staves, and their names.

    MusicXML has one brace or bracket for a part and none for a part inside another's: a score
    of one part and many staves has a ``part-symbol`` for each.
    """
    if bar.groups is not None:
        for kind, first, last in bar.groups or (("none", 1, max(bar.staves, 1)),):
            attributes = ElementTree.SubElement(measure, "attributes")
            symbol = ElementTree.SubElement(attributes, "part-symbol")
            symbol.set("top-staff", str(first))
            symbol.set("bottom-staff", str(last))
            symbol.text = kind
    for staff, *names in bar.names:
        for kind, name in zip(STAFF_NAMES, names, strict=True):
            if name:
                direction = ElementTree.SubElement(measure, "direction")
                shown = ElementTree.SubElement(direction, "direction-type")
                ElementTree.SubElement(shown, "other-direction").text = f"{kind} {name}"
                ElementTree.SubElement(direction, "staff").text = str(staff)


def _write_keys(attributes: ElementTree.Element, bar: Bar) -> None:
    """The bar's key for every staff, then the keys of single staves."""
    keys: list[tuple[int | None, Key]] = [] if bar.key is None else [(None, bar.key)]
    keys.extend(sorted(bar.staff_keys.items()))
    for staff, key in keys:
        element = ElementTree.SubElement(attributes, "key")
        if staff is not None:
            element.set("number", str(staff))
        ElementTree.SubElement(element, "fifths").text = str(max(min(key.fifths, 7), -7))
        ElementTree.SubElement(element, "mode").text = key.mode


def _attributes(measure: ElementTree.Element, bar: Bar, part: Part, divisions: int | None) -> None:
    changes = (
        bar.key,
        bar.staff_keys or None,
        bar.time,
        bar.clefs or None,
        bar.rhythms or bar.full or None,
        bar.transposes or None,
        bar.staves or None,
        bar.rested,
    )
    if divisions is None and all(change is None for change in changes):
        return
    attributes = ElementTree.SubElement(measure, "attributes")
    if divisions is not None:
        ElementTree.SubElement(attributes, "divisions").text = str(divisions)
    _write_keys(attributes, bar)
    if bar.time is not None:
        beats, beat_type, symbol = bar.time
        time = ElementTree.SubElement(attributes, "time")
        if symbol:
            time.set("symbol", symbol)
        if bar.time_hidden:
            time.set("print-object", "no")
        ElementTree.SubElement(time, "beats").text = str(beats)
        ElementTree.SubElement(time, "beat-type").text = str(beat_type)
    staves = bar.staves or (part.staves if divisions is not None else 0)
    if staves > 1 or bar.staves:
        ElementTree.SubElement(attributes, "staves").text = str(staves)
    for staff, clef in sorted(bar.clefs.items()):
        _clef(attributes, clef, staff if part.staves > 1 else None)
    _staff_lines(attributes, bar, part)
    _transposes(attributes, bar, part)
    if bar.rested is not None:
        count, signs = bar.rested
        style = ElementTree.SubElement(attributes, "measure-style")
        rest = ElementTree.SubElement(style, "multiple-rest")
        rest.set("use-symbols", "yes" if signs else "no")
        rest.text = str(count)


def _clef(attributes: ElementTree.Element, clef: Clef, staff: int | None) -> None:
    """A clef of a bar's or a note's attributes, with its staff's number in a part of several."""
    element = ElementTree.SubElement(attributes, "clef")
    if staff is not None:
        element.set("number", str(staff))
    sign, line = _CLEFS[clef]
    ElementTree.SubElement(element, "sign").text = sign
    ElementTree.SubElement(element, "line").text = line
    if clef is Clef.TREBLE_8VB:
        ElementTree.SubElement(element, "clef-octave-change").text = "-1"


def _staff_lines(attributes: ElementTree.Element, bar: Bar, part: Part) -> None:
    """Which staves are drawn with one line."""
    for staff in sorted(bar.rhythms | bar.full):
        details = ElementTree.SubElement(attributes, "staff-details")
        if part.staves > 1:
            details.set("number", str(staff))
        ElementTree.SubElement(details, "staff-lines").text = "1" if staff in bar.rhythms else "5"


def _transposes(attributes: ElementTree.Element, bar: Bar, part: Part) -> None:
    """How far each staff of a transposing part sounds from what is written."""
    for staff, semitones in sorted(bar.transposes.items()):
        element = ElementTree.SubElement(attributes, "transpose")
        if part.staves > 1:
            element.set("number", str(staff))
        ElementTree.SubElement(element, "chromatic").text = str(semitones)


def _tempo(measure: ElementTree.Element, tempo: Tempo) -> None:
    direction = ElementTree.SubElement(measure, "direction", placement="above")
    if tempo.per_minute <= 0:  # nothing else says that the words are a tempo
        direction.set("system", "only-top")
    if tempo.words:
        words = ElementTree.SubElement(ElementTree.SubElement(direction, "direction-type"), "words")
        words.text = tempo.words
        _stand(words, tempo)
    shown = Duration.from_length(tempo.beat)
    if tempo.per_minute > 0 and shown is not None and shown.log2 in NOTE_TYPES:
        metronome = ElementTree.SubElement(
            ElementTree.SubElement(direction, "direction-type"), "metronome"
        )
        _stand(metronome, tempo)
        ElementTree.SubElement(metronome, "beat-unit").text = NOTE_TYPES[shown.log2]
        for _dot in range(shown.dots):
            ElementTree.SubElement(metronome, "beat-unit-dot")
        last = f"-{tempo.up_to:g}" if tempo.up_to else ""
        ElementTree.SubElement(metronome, "per-minute").text = f"{tempo.per_minute:g}{last}"
    if tempo.per_minute > 0:
        quarters = tempo.per_minute * float(tempo.beat) * 4
        ElementTree.SubElement(direction, "sound", tempo=f"{quarters:g}")


def _stand(element: ElementTree.Element, tempo: Tempo) -> None:
    """Say where a tempo mark stands and how large it is, if that is known."""
    if tempo.size:
        element.set("default-x", f"{10 * tempo.along:.1f}")
        element.set("default-y", f"{10 * tempo.over:.1f}")
        element.set("font-size", f"{tempo.size:g}")


_OTHER_DYNAMICS = frozenset({"ffz", "fffz", "sffp"})
"""Dynamics that editions print and MusicXML has no element for."""


def _pedal(kind: str) -> ElementTree.Element:
    if not kind.startswith("sostenuto"):
        return ElementTree.Element("pedal", type=kind, line="no", sign="yes")
    other = ElementTree.Element("other-direction")  # MusicXML has none for this pedal
    other.text = kind
    return other


def _wedge(hairpin: str, at: float | None) -> ElementTree.Element:
    kind, _, as_words = hairpin.partition(" ")
    wedge = ElementTree.Element("wedge", type=kind)
    if as_words:
        wedge.set("line-type", "dashed")
    if at is not None:
        wedge.set("default-y", f"{-10 * at:.1f}")
    return wedge


def _dynamics(name: str, at: tuple[float, float] | None) -> ElementTree.Element:
    dynamics = ElementTree.Element("dynamics")
    if at is not None:
        right, down = at
        dynamics.set("relative-x", f"{10 * right:.1f}")
        dynamics.set("default-y", f"{-10 * down:.1f}")
        dynamics.set("halign", "center")
    if name in _OTHER_DYNAMICS:
        ElementTree.SubElement(dynamics, "other-dynamics").text = name
    else:
        ElementTree.SubElement(dynamics, name)
    return dynamics


def _directions(measure: ElementTree.Element, note: Sounding, voice: str) -> None:
    """The dynamic, words and hairpin at a note, as directions just before it."""
    marks: list[tuple[str, ElementTree.Element]] = []
    if note.dynamic:
        dynamics = _dynamics(note.dynamic, note.dynamic_at)
        marks.append(("above" if note.dynamic_above else "below", dynamics))
    if note.hairpin:
        wedge = _wedge(note.hairpin, note.hairpin_at)
        marks.append(("above" if note.hairpin_above else "below", wedge))
    if note.pedal:
        marks.append(("below", _pedal(note.pedal)))
    if note.octave is not None:
        marks.append(("above", _octave_shift(note.octave)))
    for end in note.trill_line.split():
        marks.append(("above", ElementTree.Element("wavy-line", type=end)))
    if note.line_ends:
        marks.append(("above", ElementTree.Element("dashes", type="stop")))
    if note.line_words:
        _line_of_words(measure, note, voice)
    for placement, mark in [*marks, *_words(note)]:
        direction = ElementTree.SubElement(measure, "direction", placement=placement)
        ElementTree.SubElement(direction, "direction-type").append(mark)
        ElementTree.SubElement(direction, "voice").text = voice
        ElementTree.SubElement(direction, "staff").text = str(note.staff)


def _line_of_words(measure: ElementTree.Element, note: Sounding, voice: str) -> None:
    """The words at a note that a dashed line carries on from there."""
    direction = ElementTree.SubElement(measure, "direction", placement="above")
    kind = ElementTree.SubElement(direction, "direction-type")
    ElementTree.SubElement(kind, "words").text = note.line_words
    kind = ElementTree.SubElement(direction, "direction-type")
    ElementTree.SubElement(kind, "dashes", type="start")
    ElementTree.SubElement(direction, "voice").text = voice
    ElementTree.SubElement(direction, "staff").text = str(note.staff)


def _words(note: Sounding) -> Iterator[tuple[str, ElementTree.Element]]:
    """The words at a note, each with its side of the staff.

    They begin at the left of the note; those at a whole bar of rest are centred on it.
    """
    looks = chain(note.word_looks, repeat(WordLook()))
    for (text, below), look in zip(note.words, looks, strict=False):
        words = ElementTree.Element("words")
        words.text = text
        _style(words, look.bold, look.italic)
        if look.size:
            words.set("font-size", f"{look.size:.2f}")
        if look.under is not None:
            words.set("default-y", f"{-10 * look.under:.1f}")
            beside = look.across if note.whole_bar else look.beside
            words.set("relative-x", f"{10 * beside:.1f}")
        yield "below" if below else "above", words


def _octave_shift(octave: int) -> ElementTree.Element:
    """An octave sign: ``down`` where the notes are drawn lower than they sound."""
    if octave == 0:
        return ElementTree.Element("octave-shift", type="stop")
    size = "15" if abs(octave) == 2 else "8"
    return ElementTree.Element("octave-shift", type="down" if octave > 0 else "up", size=size)


def _fingers(element: ElementTree.Element, note: Sounding, index: int) -> None:
    """The finger of one pitch of a chord, and with the last the fingers beyond one for each."""
    own = note.fingers[index] if index < len(note.fingers) else None
    if own is not None:
        higher = sum(each is not None and each[0] == own[0] for each in note.fingers[index + 1 :])
        _finger(element, own, _finger_spot(note, str(own[0]), higher))
    if index >= len(note.pitches) - 1:
        for finger in note.more_fingers:
            _finger(element, finger, _finger_spot(note, finger[0], 0))


def _finger_spot(note: Sounding, finger: str, higher: int) -> Sequence[float]:
    """Where a finger is printed, there being so many of its number at higher pitches."""
    alike = [at for what, *at in note.mark_spots if what == finger]
    return alike[higher] if higher < len(alike) else ()


def _finger(
    element: ElementTree.Element, finger: tuple[int | str, bool], spot: Sequence[float]
) -> None:
    notations = element.find("notations")
    if notations is None:
        notations = ElementTree.SubElement(element, "notations")
    technical = notations.find("technical")
    if technical is None:
        technical = ElementTree.SubElement(notations, "technical")
    number, below = finger
    mark = ElementTree.SubElement(technical, "fingering", placement="below" if below else "above")
    mark.text = str(number)
    stand_at(mark, spot)


def _value(note: Sounding) -> Duration | None:
    """The note value a note is drawn as; None for a rest of a whole bar."""
    if note.shown is not None or note.whole_bar:
        return note.shown
    ratio = note.in_time_of
    return Duration.from_length(note.length * (Fraction(*ratio) if ratio else 1))


def _with_its_strokes(note: Sounding, shown: Duration | None) -> Sounding:
    """A note of a tremolo with the strokes its value leaves to say.

    Two quarter notes are written here as the eighths they last: their type has a beam more.
    """
    if not note.tremolo_pair or shown is None or shown.log2 <= 2:
        return note
    return replace(note, strokes=max(1, note.strokes - (shown.log2 - 2)))


def _note(measure: ElementTree.Element, note: Sounding, voice: str, divisions: int) -> None:
    if note.clef is not None:
        _clef(ElementTree.SubElement(measure, "attributes"), note.clef, note.staff)
    _directions(measure, note, voice)
    shown = _value(note)
    note = _with_its_strokes(note, shown)
    for index, pitch in enumerate(note.pitches or (None,)):
        element = _head(measure, note, pitch, chord=index > 0)
        if not note.grace:
            lasts = (note.length - note.over) * 4 * divisions
            ElementTree.SubElement(element, "duration").text = str(int(lasts))
        tied = index < len(note.ties) and note.ties[index]
        if note.hidden and pitch is not None:
            ElementTree.SubElement(element, "tie", type="stop")
        if tied or (note.over and pitch is not None):
            ElementTree.SubElement(element, "tie", type="start")
        ElementTree.SubElement(element, "voice").text = voice
        _look(element, shown, note.in_time_of)
        if pitch is not None and index < len(note.reminders) and note.reminders[index]:
            sign = ElementTree.SubElement(element, "accidental", cautionary="yes")
            sign.text = ACCIDENTALS[pitch.alter]
        if note.stem and pitch is not None:
            ElementTree.SubElement(element, "stem").text = "up" if note.stem > 0 else "down"
        ElementTree.SubElement(element, "staff").text = str(note.staff)
        if index == 0 and note.beam and not note.tremolo_pair:
            ElementTree.SubElement(element, "beam", number="1").text = note.beam
        _notations(element, note, index, tied)
        _fingers(element, note, index)
        if index == 0:
            _lyrics(element, note)


def _place(elements: Sequence[ElementTree.Element], note: Sounding, sheet: Sheet) -> None:
    """Where the heads just written stand along the bar, each by its left."""
    shown = _value(note)
    if note.at is None or shown is None:
        return
    left = note.at - half_width(not note.pitches, shown) * sheet.space
    for element in elements:
        element.set("default-x", _tenths(sheet, left))


def _head(
    measure: ElementTree.Element, note: Sounding, pitch: Pitch | None, chord: bool
) -> ElementTree.Element:
    """A ``note`` element begun: grace, chord, and its pitch or rest."""
    element = ElementTree.SubElement(measure, "note")
    if note.grace:
        grace = ElementTree.SubElement(element, "grace")
        if note.grace_slash:
            grace.set("slash", "yes")
    if chord:
        ElementTree.SubElement(element, "chord")
    if note.hidden:
        element.set("print-object", "no")
    if pitch is None:
        rest = ElementTree.SubElement(element, "rest")
        if note.whole_bar:
            rest.set("measure", "yes")
        elif note.height is not None:
            ElementTree.SubElement(rest, "display-step").text = _STEPS[note.height.step]
            ElementTree.SubElement(rest, "display-octave").text = str(note.height.octave)
        return element
    written = ElementTree.SubElement(element, "pitch")
    ElementTree.SubElement(written, "step").text = _STEPS[pitch.step]
    if pitch.alter:
        ElementTree.SubElement(written, "alter").text = str(pitch.alter)
    ElementTree.SubElement(written, "octave").text = str(pitch.octave)
    return element


def _look(
    element: ElementTree.Element, shown: Duration | None, tuplet: tuple[int, int] | None
) -> None:
    """The note value, its dots and the tuplet a note sits in."""
    if shown is not None and shown.log2 in NOTE_TYPES:
        ElementTree.SubElement(element, "type").text = NOTE_TYPES[shown.log2]
        for _dot in range(shown.dots):
            ElementTree.SubElement(element, "dot")
    if tuplet is not None:
        modification = ElementTree.SubElement(element, "time-modification")
        ElementTree.SubElement(modification, "actual-notes").text = str(tuplet[0])
        ElementTree.SubElement(modification, "normal-notes").text = str(tuplet[1])


def _notations(element: ElementTree.Element, note: Sounding, index: int, tied: bool) -> None:
    """Ties, and on the first note of a chord its slurs, tuplet brackets and marks."""
    first = index == 0
    wanted = tied or (
        first
        and (
            note.slur_starts
            or note.slur_stops
            or note.tuplet_start
            or note.tuplet_stop
            or note.around_start
            or note.around_stop
            or note.strokes
        )
    )
    marks = [mark for mark in note.marks if mark in MARKS] if first else []
    open_ties = [OPEN_TIES[mark] for mark in note.marks if mark in OPEN_TIES] if first else []
    if not (wanted or marks or open_ties):
        return
    notations = ElementTree.SubElement(element, "notations")
    if tied:
        tie = ElementTree.SubElement(notations, "tied", type="start")
        _on_side(tie, note.tie_sides[index] if index < len(note.tie_sides) else 0)
    if not first:
        return
    for kind in open_ties:
        ElementTree.SubElement(notations, "tied", type=kind)
    for _slur in range(note.slur_stops):
        ElementTree.SubElement(notations, "slur", type="stop")
    for _slur in range(note.slur_starts):
        _on_side(ElementTree.SubElement(notations, "slur", type="start"), note.slur_side)
    _tuplet_marks(notations, note)
    _marked(notations, marks, note)


def _on_side(curve: ElementTree.Element, side: int) -> None:
    """Say which side of its notes a slur or a tie is on: 1 over them, -1 under them, 0 nothing."""
    if side:
        curve.set("placement", "above" if side > 0 else "below")


def _tuplet_marks(notations: ElementTree.Element, note: Sounding) -> None:
    """Where the note's tuplets begin and end.

    One inside another is number 2, and both say how many notes they are of.
    """
    for ratio, start, number in (
        (note.around, note.around_start, "1"),
        (note.tuplet, note.tuplet_start, "2" if note.around else "1"),
    ):
        if not start or ratio is None:
            continue
        mark = ElementTree.SubElement(notations, "tuplet", type="start")
        if isinstance(ratio, Unprinted):
            mark.attrib.update(NO_FIGURE)
        if isinstance(ratio, Over | Under):
            mark.set("placement", "above" if isinstance(ratio, Over) else "below")
        if note.around is not None:
            mark.set("number", number)
            for name, count in (("actual", ratio[0]), ("normal", ratio[1])):
                part = ElementTree.SubElement(mark, f"tuplet-{name}")
                ElementTree.SubElement(part, "tuplet-number").text = str(count)
    if note.tuplet_stop:
        stop = ElementTree.SubElement(notations, "tuplet", type="stop")
        if note.around is not None:
            stop.set("number", "2")
    if note.around_stop:
        ElementTree.SubElement(notations, "tuplet", type="stop")


def _marked(notations: ElementTree.Element, marks: list[str], note: Sounding) -> None:
    """Write the marks of a note, and the strokes of a tremble across its stem."""
    for own in marks:
        holder = notations
        *groups, name = MARKS[own].split("/")
        for group in groups:
            found = holder.find(group)
            holder = found if found is not None else ElementTree.SubElement(holder, group)
        name, _, text = name.partition("=")
        mark = ElementTree.SubElement(holder, name)
        mark.text = text or None
        if name == "glissando":
            mark.set("type", "start")
        if name == "arpeggiate":
            tell_arpeggio(mark, *note.arpeggio)
        if note.marks_below is not None and own not in SIDELESS:
            stand_on_side(mark, below=own in note.marks_below)
        stand_at(mark, next((at for what, *at in note.mark_spots if what == own), ()))
    if note.strokes:
        ornaments = notations.find("ornaments")
        if ornaments is None:
            ornaments = ElementTree.SubElement(notations, "ornaments")
        kind = TREMOLO_TYPES[note.tremolo_pair]
        ElementTree.SubElement(ornaments, "tremolo", type=kind).text = str(note.strokes)


def _lyrics(element: ElementTree.Element, note: Sounding) -> None:
    for verse, text, syllabic, extender in note.lyrics:
        lyric = ElementTree.SubElement(element, "lyric", number=str(verse))
        if note.sung_under is not None:
            lyric.set("default-y", f"{-10 * note.sung_under:.1f}")
        ElementTree.SubElement(lyric, "syllabic").text = syllabic
        ElementTree.SubElement(lyric, "text").text = text
        if extender:
            ElementTree.SubElement(lyric, "extend")


__all__ = ["MARKS", "Bar", "LinePlace", "Part", "Sheet", "Sounding", "Tempo", "to_musicxml"]
