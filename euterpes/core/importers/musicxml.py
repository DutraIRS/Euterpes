"""Reading MusicXML (``.musicxml``, ``.xml`` and compressed ``.mxl``) into a score model.

MusicXML is what notation programs and recognition engines exchange. The importer reads the
partwise form: parts and their staves, voices, chords, rests, ties, tuplets, grace notes, keys,
clefs, time signatures, tempo, dynamics, hairpins, articulations, slurs, lyrics, words at
notes, the sustain pedal, bar lines, the names of the parts and the title, subtitle, composer,
poet and arranger. Layout is left out. Files are untrusted: sizes are limited, and a file that
declares entities is refused (:mod:`euterpes.core.importers.untrusted`).
"""

from __future__ import annotations

import copy
import io
import re
import zipfile
from collections.abc import Callable, Iterable, Iterator, Mapping, Sequence
from dataclasses import dataclass, field, replace
from fractions import Fraction
from itertools import pairwise
from xml.etree import ElementTree

from euterpes.core import musicxml_names as xml_names
from euterpes.core.bars import build_bars, renumbered, split_bars
from euterpes.core.duration import Duration
from euterpes.core.engraving.manner import WORDS
from euterpes.core.engraving.notation import beamable
from euterpes.core.general_midi import program_for_name
from euterpes.core.importers.fit import (
    Grid,
    complete_bars,
    fitted,
    grid,
    quintupled,
    shared_spans,
    untupled,
    with_bars_rest,
)
from euterpes.core.importers.hairpins import HAIRPIN_END, Marks, Spacer, end_where_begun, taken_out
from euterpes.core.importers.key_rooms import with_key_room
from euterpes.core.importers.long_rests import (
    LongRest,
    as_thick_bar,
    joined_rests,
    long_rest_of,
)
from euterpes.core.importers.lyric_looks import sung_under, with_lyric_look
from euterpes.core.importers.margins import with_margins
from euterpes.core.importers.mark_places import Spot, dynamic_spot, hairpin_spot
from euterpes.core.importers.notate import silences
from euterpes.core.importers.number_looks import with_number_look
from euterpes.core.importers.placing import Printed, half_width, lefts_of, placed_as_printed
from euterpes.core.importers.script_places import PrintedMark, printed_mark
from euterpes.core.importers.slurs import SlurMark, settle, slur_marks
from euterpes.core.importers.tempo_places import (
    PrintedTempo,
    read_tempo_place,
    tempos_kept,
    with_tempos_sized,
)
from euterpes.core.importers.tempo_text import metronome_words
from euterpes.core.importers.title_looks import steps_of, with_title_looks
from euterpes.core.importers.untrusted import MOST_BARS, parse_xml, too_long
from euterpes.core.importers.word_places import read_words, with_plain_words, with_words_sized
from euterpes.core.lilypond.mark_reader import ARTICULATIONS, DYNAMICS
from euterpes.core.model import (
    DEFAULT_TIME,
    Bar,
    Barline,
    BeamMark,
    Clef,
    ClefChange,
    Event,
    EventKind,
    FieldLook,
    GroupKind,
    KeyChange,
    Note,
    OverBar,
    Paragraph,
    Score,
    Staff,
    StaffGroup,
    Syllable,
    SystemPlace,
    TempoMark,
    TextMark,
    TimeChange,
    TimeSignature,
    Tuplet,
    Voice,
    Volta,
    change_at,
)
from euterpes.core.page_scale import POINT_MM
from euterpes.core.pitch import C_MAJOR, Key, Pitch
from euterpes.core.repeats import REPEAT_SIGNS, from_signs, play_order, volta_label
from euterpes.core.text import N_, MarkedError

LARGEST_FILE = 50_000_000
"""The largest MusicXML text the importer reads, in bytes."""

MOST_PASSES = 64
"""The most times a repeat is played, whatever a file asks."""

MOST_STAVES = 64
"""The most staves a part is given; a note naming one beyond is read on the first."""

OCTAVES = (-1, 9)
"""The lowest and highest octave a note is read in: what lies beyond is no instrument's."""

_TYPES = {name: power for power, name in xml_names.NOTE_TYPES.items()}
_CLEFS = {
    ("G", 2): Clef.TREBLE,
    ("F", 4): Clef.BASS,
    ("C", 1): Clef.SOPRANO,
    ("C", 2): Clef.MEZZOSOPRANO,
    ("C", 3): Clef.ALTO,
    ("C", 4): Clef.TENOR,
    ("C", 5): Clef.BARITONE,
}
_STEPS = "CDEFGAB"
_ARTICULATIONS = {tag: name for name, tag in xml_names.ARTICULATIONS.items()}
_NOTATIONS = {
    **{f"notations/ornaments/{tag}": name for name, tag in xml_names.ORNAMENTS.items()},
    **{f"notations/technical/{tag}": name for name, tag in xml_names.TECHNICAL.items()},
    "notations/arpeggiate": "arpeggio",
    "notations/non-arpeggiate": "arpeggio",
    "notations/fermata": "fermata",
    "notations/glissando[@type='start']": "glissando",
    "notations/slide[@type='start']": "glissando",
    "notations/tied[@type='let-ring']": "laissez-vibrer",
}
"""The marks outside ``articulations``, by where MusicXML writes them."""

TEMPO_SYSTEMS = frozenset({"only-top", "also-top"})
"""A direction marked for the top of the system: a tempo, whose words are the tempo's."""
_BAR_STYLES = {
    "light-light": Barline.DOUBLE,
    "light-heavy": Barline.FINAL,
    "heavy-heavy": Barline.FINAL,  # a recognition engine's "bold double bar": a study's end
    "heavy-light": Barline.DOUBLE,
    "none": Barline.INVISIBLE,
}


SPACER_VOICE = "~spacers"
"""The voice holding spacer rests, sorted after every voice of the file."""

_BEFORE_THE_BAR_LINE = Fraction(1, 32)
"""How long the spacer rest is that a mark over a bar line hangs on, right before the line."""


class MusicXmlError(MarkedError, ValueError):
    """The file is not MusicXML the importer can read. The message is marked for translation."""


def read_musicxml(data: bytes, fit_bars: bool = False) -> Score:
    """Read a MusicXML file, plain or compressed, into a score model.

    ``fit_bars`` holds every bar to its time signature (:mod:`euterpes.core.importers.fit`),
    for a file a recognition engine wrote.

    Raises:
        MusicXmlError: If it is not readable partwise MusicXML.
    """
    root = _partwise(data)
    return _placed(*_read(root, fit_bars), root)


PIECE = "euterpes-piece"
"""The ``other-direction`` that marks the measure a piece begins at, in a file that holds
several one after another: the pages of a method book, read from a scan. The words of the
same direction are the piece's head: its title (in bold) and the paragraphs of its
instruction, or the lines of its heading, each with its size in points and its side. Another
program shows them as words over the music."""

UNNUMBERED = "euterpes-unnumbered"
"""The miscellaneous field that says a scanned first page carries no page number."""

TIMED = "euterpes-timed"
"""The attribute of a scanned page's measure whose notes are where its columns time them, so that
nothing the engine made up is left in it to undo."""


Finish = Callable[[int, Score], Score]
"""What is still done to each score of a file, by its number, before its lines are placed."""


def read_musicxml_book(
    data: bytes, fit_bars: bool = False, finish: Finish | None = None
) -> tuple[Score, ...]:
    """Read a MusicXML file into the scores it holds, one after another, as a book prints them.

    A file marks where a piece begins at a measure (:data:`PIECE`); the pieces are read
    each as a score of its own, each after the first with its head before it, the running key,
    time and clefs carried over, and its first line placed from the top of the page. A file
    with no mark gives the one score :func:`read_musicxml` reads.

    A line of music is placed by its ink, so what changes the ink of a score once it is read
    (its words made a tempo mark, its beams) is given as ``finish``.

    Raises:
        MusicXmlError: If it is not readable partwise MusicXML.
    """
    root = _partwise(data)
    starts = _piece_starts(root)
    scores = []
    bounds: list[int | None] = [0, *starts, None]
    for number, (start, end) in enumerate(pairwise(bounds)):
        whole = root, _Head()
        piece, head = _piece(root, start or 0, end, last=end is None) if starts else whole
        score, printed = _read(piece, fit_bars)
        if number:
            score = replace(
                score,
                header=head.fields,
                header_looks=head.looks,
                paragraphs=(*head.paragraphs, *score.paragraphs),
                opens_page=head.opens_page,
            )
        if finish is not None:
            read, score = score, finish(number, score)
            notes = lefts_of(read.events(), printed.notes)
            printed = replace(printed, tempos=tempos_kept(score, read, printed.tempos, notes))
        scores.append(_placed(score, printed, root, titled=not number))
    return tuple(scores)


def _partwise(data: bytes) -> ElementTree.Element:
    """The root of a partwise score, the only kind read."""
    root = _root(data)
    if root.tag == "score-timewise":
        raise MusicXmlError(N_("timewise MusicXML is not supported; save it as partwise"))
    if root.tag != "score-partwise":
        raise MusicXmlError(N_("this is not a MusicXML score"))
    _count_from_one_margin(root)
    return root


def _count_from_one_margin(root: ElementTree.Element) -> None:
    """Count the first line of each page from the top margin of the file.

    A page may have a margin of its own, which its lines stand under; a LilyPond file has one.
    """
    margin = "page-layout/page-margins/top-margin"
    usual = _float(root.findtext(f"defaults/{margin}"))
    for printed in root.iterfind("part/measure/print"):
        top = printed.find("system-layout/top-system-distance")
        if top is None or usual is None:
            continue
        own, distance = _float(printed.findtext(margin)), _float(top.text)
        if own is not None and distance is not None:
            top.text = f"{distance + own - usual:.2f}"


def _piece_starts(root: ElementTree.Element) -> list[int]:
    """The measures of the first part, by index, that a piece begins at; never the first."""
    part = root.find("part")
    if part is None:
        return []
    return [
        index
        for index, measure in enumerate(part.findall("measure"))
        if index and _piece_mark(measure) is not None
    ]


def _piece_mark(measure: ElementTree.Element) -> ElementTree.Element | None:
    """The direction that marks a piece's beginning at a measure, if one does."""
    return next(
        (
            direction
            for direction in measure.findall("direction")
            if any(
                (other.text or "").strip() == PIECE
                for other in direction.findall("direction-type/other-direction")
            )
        ),
        None,
    )


@dataclass(frozen=True, slots=True)
class _Head:
    """What stands over a piece after the first, and whether it begins a page."""

    paragraphs: tuple[Paragraph, ...] = ()
    fields: tuple[tuple[str, str], ...] = ()
    looks: tuple[tuple[str, FieldLook], ...] = ()
    opens_page: bool = False


def _piece(
    root: ElementTree.Element, start: int, end: int | None, last: bool
) -> tuple[ElementTree.Element, _Head]:
    """One piece of a file that holds several: its measures, from ``start`` up to ``end``.

    The head of the file is kept; its credits go with the first piece, but the footnotes,
    which stand under the music, with the last. A piece after the first takes the key, the
    time and the clefs in force where it begins, and its first line's place from the top of
    the page, and its head is returned to be set over it.
    """
    piece = copy.deepcopy(root)
    head = _Head()
    begins, after = _page_of(root, start), None if end is None else _page_of(root, end)
    for credit in piece.findall("credit"):
        kind = credit.findtext("credit-type")
        kept = last if kind == "footnote" else not start
        if kind == xml_names.TEXT_UNDER_CREDIT:  # of the last piece on its page
            page = _float(credit.get("page")) or 1.0
            kept = begins <= page and (after is None or page < after)
        if not kept:
            piece.remove(credit)
    for number, part in enumerate(piece.findall("part")):
        measures = part.findall("measure")
        carried = _attributes_in_force(measures[:start])
        for index, measure in enumerate(measures):
            if index < start or (end is not None and index >= end):
                part.remove(measure)
        if not start or start >= len(measures):
            continue
        first = measures[start]
        if number == 0:
            mark = _piece_mark(first)
            if mark is not None:
                head = _head(mark, _defaults(root))
                first.remove(mark)
            printed = first.find("print")
            fresh = printed is not None and printed.get("new-page") == "yes"
            head = replace(head, opens_page=fresh)
            _place_from_the_top(first, _absolute_top(measures[: start + 1]))
        _carry_attributes(first, carried)
    return piece, head


def _page_of(root: ElementTree.Element, index: int) -> int:
    """The page, from 1, that a measure stands on."""
    printed = (each.find("print") for each in root.findall("part[1]/measure")[1 : index + 1])
    return 1 + sum(each is not None and each.get("new-page") == "yes" for each in printed)


def _head(mark: ElementTree.Element, page: _PageDefaults | None) -> _Head:
    """The words of a piece's mark as they stand before its music: the title in bold.

    What stands right over the music at the left and at the right is the name of the piece and
    its catalogue number; every other line is a paragraph.
    """
    lines = [w for w in mark.findall("direction-type/words") if (w.text or "").strip()]
    over = _piece_and_number(lines)
    paragraphs = tuple(
        Paragraph(
            (words.text or "").strip(),
            italic=look.italic,
            bold=look.bold,
            centred=words.get("justify") == "center",
            justified=words.get("justify") is None and not look.bold,
            side="right" if words.get("justify") == "right" else "",
            size=look.steps,
            before=True,
        )
        for words, look in ((words, _look_of(words, page)) for words in lines)
        if words not in over.values()
    )
    looks = {name: _look_of(words, page) for name, words in over.items()}
    return _Head(
        paragraphs,
        tuple((name, (words.text or "").strip()) for name, words in over.items()),
        tuple((name, look) for name, look in looks.items() if look != FieldLook()),
    )


def _piece_and_number(lines: Sequence[ElementTree.Element]) -> dict[str, ElementTree.Element]:
    """The last row of a heading, when nothing of it stands in the middle, by LilyPond's names."""
    heights = {words: _float(words.get("default-y")) for words in lines}
    low = min((height for height in heights.values() if height is not None), default=0.0)
    row = [words for words, height in heights.items() if height is not None and height < low + 10]
    names = {"left": "piece", "right": "opus"}
    found = {names.get(words.get("justify", ""), ""): words for words in row}
    lone = not any("\n" in (words.text or "").strip() for words in row)
    return found if len(found) == len(row) and "" not in found and lone else {}


def _look_of(words: ElementTree.Element, page: _PageDefaults | None) -> FieldLook:
    """How a line of a heading is set, its size by that of LilyPond's words by such staves."""
    size, steps = _float(words.get("font-size")), 0.0
    if size and size > 0 and page is not None:
        steps = steps_of(size * POINT_MM / (WORDS * 10 * page.tenth_mm))
    bold, italic = words.get("font-weight") == "bold", words.get("font-style") == "italic"
    return FieldLook(steps, bold, italic)


ATTRIBUTE_ORDER = (
    "footnote", "level", "divisions", "key", "time", "staves", "part-symbol", "instruments",
    "clef", "staff-details", "transpose", "directive", "measure-style",
)  # fmt: skip
"""The children of ``<attributes>`` in the order MusicXML has them."""


def _attributes_in_force(
    measures: list[ElementTree.Element],
) -> dict[tuple[str, str], ElementTree.Element]:
    """The attributes in force after some measures: the last of each kind, by its number."""
    carried: dict[tuple[str, str], ElementTree.Element] = {}
    for measure in measures:
        for attributes in measure.findall("attributes"):
            for child in attributes:
                if child.tag in ATTRIBUTE_ORDER and child.tag not in ("footnote", "level"):
                    carried[(child.tag, child.get("number", ""))] = child
    return carried


def _carry_attributes(
    measure: ElementTree.Element, carried: dict[tuple[str, str], ElementTree.Element]
) -> None:
    """Give a measure the attributes in force that it does not set itself, in MusicXML's order."""
    attributes = measure.find("attributes")
    if attributes is None:
        attributes = ElementTree.Element("attributes")
        at = next((i for i, child in enumerate(measure) if child.tag != "print"), len(measure))
        measure.insert(at, attributes)
    own = {(child.tag, child.get("number", "")): child for child in attributes}
    merged = {**{key: copy.deepcopy(child) for key, child in carried.items()}, **own}
    for child in list(attributes):
        attributes.remove(child)
    for child in sorted(merged.values(), key=lambda each: ATTRIBUTE_ORDER.index(each.tag)):
        attributes.append(child)


def _absolute_top(measures: list[ElementTree.Element]) -> float | None:
    """How far below the top margin the last measure's line has its first staff, in tenths.

    The lines' places are chained, each from the line before (:meth:`_Reader._system_places`);
    None when the last measure's line is not placed.
    """
    cursor: float | None = None
    top: float | None = None
    for measure in measures:
        printed = measure.find("print")
        layout = _system_layout(printed) if printed is not None else None
        if layout is None:
            continue
        top = layout.top
        if top is None and layout.gap is not None and cursor is not None:
            top = cursor + layout.gap
        if top is not None:
            cursor = top + STAFF_TENTHS * (1 + len(layout.staff_gaps)) + sum(layout.staff_gaps)
    return top


def _place_from_the_top(measure: ElementTree.Element, top: float | None) -> None:
    """Place a piece's first line from the top of the page, where it was from the line before."""
    system = measure.find("print/system-layout")
    if top is None or system is None:
        return
    for gap in system.findall("system-distance"):
        system.remove(gap)
    if system.find("top-system-distance") is None:
        at = 1 if system.find("system-margins") is not None else 0
        distance = ElementTree.Element("top-system-distance")
        distance.text = f"{top:.2f}"
        system.insert(at, distance)


def _read(root: ElementTree.Element, fit_bars: bool) -> tuple[Score, Printed]:
    """A partwise score's root as a score model, and where its lines and notes are printed."""
    reader = _Reader(
        _part_names(root), grid(root.findall("part")) if fit_bars else None, _part_sounds(root)
    )
    header = _header(root)  # first: a caption it takes leaves the measure before it is read
    fields = root.iterfind("identification/miscellaneous/miscellaneous-field")
    names = {entry.get("name") for entry in fields}
    reader.beams_marked = xml_names.BEAMS_MARKED in names
    reader.grace_slurs = xml_names.GRACE_SLURS in names
    stems = root.find("identification/encoding/supports[@element='stem']")
    reader.stems_given = stems is None or stems.get("type") != "no"
    if not fit_bars:
        reader.spans = shared_spans(root.findall("part"))
    for part in root.findall("part"):
        reader.read_part(part)
    score, printed = reader.score(header, _texts(root) + _footnotes(root), _defaults(root))
    fields = root.iterfind("identification/miscellaneous/miscellaneous-field")
    if any(entry.get("name") == UNNUMBERED for entry in fields):
        score = replace(score, first_page_numbered=False)
    return with_margins(score, root), printed


def _placed(
    score: Score, printed: Printed, root: ElementTree.Element, titled: bool = True
) -> Score:
    """A score whose header is settled, with its titles, lines and notes where they are printed.

    ``titled`` is whether the titles of the file are over it: those of its first score.
    """
    page = _defaults(root)
    space = None if page is None else 10 * page.tenth_mm
    score = with_lyric_look(with_number_look(score, root, space), root, space)
    score = with_key_room(score, root)
    if printed.staff_tops and space is not None:  # its lines are placed: so are its words
        score = with_tempos_sized(with_words_sized(score, space), printed.tempos, space)
        if titled:
            score = with_title_looks(score, root, space)
    return with_plain_words(placed_as_printed(score, printed))


STAFF_TENTHS = 40.0
"""A staff's height in MusicXML's tenths of a staff space."""


@dataclass(frozen=True, slots=True)
class _PageDefaults:
    """The sheet a program's layout is for, from its ``<defaults>``.

    Attributes:
        tenth_mm: A tenth of a staff space, in millimetres.
        paper_mm: The page's width and height in millimetres, if given.
        margins_mm: The page's margins, top, bottom, left and right in millimetres, and
            whether the sheets are two-sided; None if not given.
    """

    tenth_mm: float
    paper_mm: tuple[float, float] | None
    margins_mm: tuple[float, float, float, float, bool] | None

    @property
    def staff_size(self) -> float:
        """The staff's height in points, as ``set-global-staff-size`` takes it."""
        return round(self.tenth_mm * STAFF_TENTHS / POINT_MM, 2)


@dataclass(frozen=True, slots=True)
class _SystemLayout:
    """Where a program's layout places a line of music, from a ``<print>``, in tenths.

    Attributes:
        left: How far in from the page's left margin the line starts.
        top: From the top margin to its first staff's top line, for a page's first line.
        gap: From the line before's last staff's bottom line to its first staff's top line.
        staff_gaps: From each staff's bottom line to the next staff's top line.
    """

    left: float
    top: float | None
    gap: float | None
    staff_gaps: tuple[float, ...]


def _float(text: str | None) -> float | None:
    """A number a layout wrote, or None for none or not a number."""
    try:
        return None if text is None else float(text)
    except ValueError:
        return None


def _defaults(root: ElementTree.Element) -> _PageDefaults | None:
    """The sheet a file's ``<defaults>`` describes; None without a scaling."""
    millimetres = _float(root.findtext("defaults/scaling/millimeters"))
    tenths = _float(root.findtext("defaults/scaling/tenths"))
    if not millimetres or not tenths or millimetres <= 0 or tenths <= 0:
        return None
    tenth_mm = millimetres / tenths
    layout = root.find("defaults/page-layout")
    paper = margins = None
    if layout is not None:
        width, height = (
            _float(layout.findtext("page-width")),
            _float(layout.findtext("page-height")),
        )
        if width and height:
            paper = (round(width * tenth_mm, 2), round(height * tenth_mm, 2))
        both = layout.find("page-margins[@type='both']")
        odd = layout.find("page-margins[@type='odd']")
        rim = both if both is not None else odd if odd is not None else layout.find("page-margins")
        if rim is not None:
            sides = [
                _float(rim.findtext(f"{side}-margin"))
                for side in ("top", "bottom", "left", "right")
            ]
            values = [round(side * tenth_mm, 2) for side in sides if side is not None]
            if len(values) == 4:
                two_sided = rim.get("type") in ("odd", "even")
                margins = (values[0], values[1], values[2], values[3], two_sided)
    return _PageDefaults(tenth_mm, paper, margins)


def _system_layout(printed: ElementTree.Element) -> _SystemLayout | None:
    """Where a ``<print>`` places the line beginning there; None when it says nothing."""
    system = printed.find("system-layout")
    gaps = []
    for staff in printed.findall("staff-layout"):
        distance = _float(staff.findtext("staff-distance"))
        if distance is not None:
            gaps.append(distance)
    if system is None and not gaps:
        return None
    left = top = gap = None
    if system is not None:
        left = _float(system.findtext("system-margins/left-margin"))
        top = _float(system.findtext("top-system-distance"))
        gap = _float(system.findtext("system-distance"))
    return _SystemLayout(left or 0.0, top, gap, tuple(gaps))


def _footnotes(root: ElementTree.Element) -> tuple[Paragraph, ...]:
    """The sentences printed under the music, as credits of their own type, in page order.

    A scanned page's footnotes are written so (:mod:`euterpes.omr_words`); they are paragraphs
    set after the music, justified as a footnote is.
    """
    return tuple(
        Paragraph(text, justified=True)
        for text in (
            (credit.findtext("credit-words") or "").strip()
            for credit in root.findall("credit")
            if credit.findtext("credit-type") == "footnote"
        )
        if text
    )


def _texts(root: ElementTree.Element) -> tuple[Paragraph, ...]:
    """The texts printed between the titles and the music, and under it, line by line."""
    margin = _float(root.findtext("defaults/page-layout/page-margins/left-margin")) or 0.0
    kinds = (xml_names.TEXT_CREDIT, xml_names.TEXT_UNDER_CREDIT)
    return tuple(
        Paragraph(
            words.text or "",
            italic=words.get("font-style") == "italic",
            bold=words.get("font-weight") == "bold",
            centred=words.get("justify") == "center",
            before=credit.findtext("credit-type") == xml_names.TEXT_CREDIT,
            indent=max(0.0, round(((_float(words.get("default-x")) or margin) - margin) / 10, 1)),
        )
        for credit in root.findall("credit")
        if credit.findtext("credit-type") in kinds
        and (words := credit.find("credit-words")) is not None
        and (words.text or "").strip()
    )


def bars_adding_up(data: bytes) -> tuple[int, int]:
    """How many measures of a MusicXML file hold just their bar's worth, and how many it has.

    The file may be plain or compressed (see :func:`euterpes.core.importers.fit.complete_bars`).

    Raises:
        MusicXmlError: If it is not readable XML.
    """
    return complete_bars(_root(data).findall("part"))


def _root(data: bytes) -> ElementTree.Element:
    """The root element, unzipping a compressed file first."""
    if data[:2] == b"PK":
        data = _unzip(data)
    if len(data) > LARGEST_FILE:
        raise MusicXmlError(N_("the file is too large"))
    return parse_xml(data, MusicXmlError)


def _unzip(data: bytes) -> bytes:
    """The score inside a compressed MusicXML file, as its container names it."""
    try:
        archive = zipfile.ZipFile(io.BytesIO(data))
        name = _rootfile(archive)
        info = archive.getinfo(name)
        if info.file_size > LARGEST_FILE:
            raise MusicXmlError(N_("the compressed score is too large"))
        return archive.read(info)
    except (zipfile.BadZipFile, KeyError) as error:
        raise MusicXmlError(
            N_("not a compressed MusicXML file: {error}"), error=str(error)
        ) from error


def _rootfile(archive: zipfile.ZipFile) -> str:
    try:
        info = archive.getinfo("META-INF/container.xml")
        if info.file_size > LARGEST_FILE:
            raise MusicXmlError(N_("the compressed score is too large"))
        container = parse_xml(archive.read(info), MusicXmlError)
        found = container.find(".//rootfile")
        if found is not None and found.get("full-path"):
            return str(found.get("full-path"))
    except KeyError:
        pass
    names = [
        name
        for name in archive.namelist()
        if name.endswith((".xml", ".musicxml")) and not name.startswith("META-INF")
    ]
    if not names:
        raise MusicXmlError(N_("the compressed file holds no score"))
    return names[0]


_CREATOR_FIELDS = {
    "composer": "composer",
    "lyricist": "poet",
    "poet": "poet",
    "arranger": "arranger",
}
_OWN_FIELDS = frozenset(
    {UNNUMBERED, xml_names.GRACE_SLURS, xml_names.BEAMS_MARKED, xml_names.PAGE_NUMBER}
)
"""What Euterpes' readers say of a file, and is no field of its header."""
_FIELD_NAME = re.compile(r"[A-Za-z][A-Za-z0-9-]*")
"""A header field name LilyPond can take back."""
_NUMBERED = re.compile(r"(Part|P)\s*\d+", re.IGNORECASE)


def _header(root: ElementTree.Element) -> tuple[tuple[str, str], ...]:
    found = {"title": root.findtext("work/work-title") or root.findtext("movement-title") or ""}
    lines = _credit_lines(root)
    # An engine that read the page copies one line of its credits into the movement's title:
    # the whole block, top line first, says more than that one line.
    if lines and found["title"] in lines:
        found["title"] = lines[0]
        if len(lines) > 1:
            found.setdefault("subtitle", lines[1])
    _typed_credits(root, found)
    fields = root.iterfind("identification/miscellaneous/miscellaneous-field")
    if not found["title"] and xml_names.GRACE_SLURS not in {each.get("name") for each in fields}:
        found["title"] = _caption(root)  # Euterpes' own reader has told titles and words apart
    for creator in root.findall("identification/creator"):
        field_name = _CREATOR_FIELDS.get(creator.get("type", ""))
        if field_name:
            found.setdefault(field_name, creator.text or "")
    rights = root.findtext("identification/rights")
    if rights:
        found["copyright"] = rights
    for entry in root.findall("identification/miscellaneous/miscellaneous-field"):
        name = entry.get("name", "")
        if name and name not in _OWN_FIELDS and _FIELD_NAME.fullmatch(name):
            found.setdefault(name, entry.text or "")
    first = ("dedication", "title", "subtitle", "subsubtitle", "composer", "poet", "arranger")
    order = [*first, *(name for name in found if name not in first)]
    return tuple((name, found[name].strip()) for name in order if found.get(name, "").strip())


def _credit_lines(root: ElementTree.Element) -> list[str]:
    """The words of a page's credit block, top line first: the title lines, not its composer."""
    return [
        line
        for line in (
            (credit.findtext("credit-words") or "").strip()
            for credit in sorted(root.findall("credit"), key=_from_the_top, reverse=True)
            if credit.findtext("credit-type") in (None, "title", "subtitle")
        )
        if line
    ]


def _typed_credits(root: ElementTree.Element, found: dict[str, str]) -> None:
    """The subtitle and the dedication a program wrote as credits of their own types.

    The subtitle stands where the block left none.
    """
    for credit in root.findall("credit"):
        kind = credit.findtext("credit-type")
        if kind in ("subtitle", "dedication"):
            found.setdefault(kind, (credit.findtext("credit-words") or "").strip())


def _from_the_top(credit: ElementTree.Element) -> float:
    """Where a credit line stands, highest first: its ``default-y``, missing ones last."""
    words = credit.find("credit-words")
    try:
        return float(words.get("default-y", "0")) if words is not None else 0.0
    except ValueError:
        return 0.0


def _caption(root: ElementTree.Element) -> str:
    """The words standing before the first note of a page, taken for the title, and removed.

    A tunebook prints its line above the first system of a piece with no other title, and
    the engine leaves it as words at the first note. A tempo carries a sound with it, and
    stays where it is. Words in several lines are an instruction set as a block, not a title.
    """
    part = root.find("part")
    first = part.find("measure") if part is not None else None
    if first is None:
        return ""
    words: list[str] = []
    for child in list(first):
        if child.tag == "note":
            break
        if child.tag == "direction" and child.find("sound") is None:
            text = " ".join(each.text or "" for each in child.findall("direction-type/words"))
            if len(re.findall(r"[A-Za-z]+", text)) >= 3 and "\n" not in text.strip():
                words.append(" ".join(text.split()))
                first.remove(child)
    return " ".join(words)


def _part_names(root: ElementTree.Element) -> dict[str, tuple[str, bool]]:
    """Each part's name by its id, and whether it is printed beside the staff.

    Names that only number the parts (``Part 2``, ``P2``) are left out.
    """
    names = {}
    for entry in root.findall("part-list/score-part"):
        element = entry.find("part-name")
        if element is None:
            continue
        text = (element.text or "").strip()
        if text and not _NUMBERED.fullmatch(text):
            names[entry.get("id", "")] = (text, element.get("print-object") != "no")
    return names


def _part_sounds(root: ElementTree.Element) -> dict[str, int]:
    """The General MIDI sound of each part by its id: the file's, else the one its name suggests.

    A part called ``Violino I.`` is the violin.
    """
    sounds = {}
    for entry in root.findall("part-list/score-part"):
        declared = entry.findtext("midi-instrument/midi-program")
        name = (entry.findtext("part-name") or "").strip()
        program = int(declared) - 1 if declared and declared.strip().isdigit() else None
        if program is None and not _NUMBERED.fullmatch(name):
            program = program_for_name(name)
        if program is not None and 0 <= program < 128:
            sounds[entry.get("id", "")] = program
    return sounds


OTHER_PEDALS = frozenset({"sostenuto down", "sostenuto up", "una corda", "tre corde"})
"""The pedals Euterpes writes as an ``other-direction``, MusicXML having no element for them."""


def _marks_of_direction(element: ElementTree.Element, staff: int, state: _PartState) -> None:
    """Hairpins and the sustain pedal, waiting for the next note of their staff."""
    for wedge in element.findall("direction-type/wedge"):
        kind = wedge.get("type")
        if kind == "stop":
            state.pending_hairpin_end.add(staff)
        elif kind in ("crescendo", "diminuendo"):
            state.pending_hairpin[staff] = "cresc" if kind == "crescendo" else "dim"
            if staff not in state.pending_dynamic:  # it stands on the line of the dynamic
                state.pending_spots[staff] = hairpin_spot(wedge)
            above = element.get("placement") == "above"
            (state.hairpins_above.add if above else state.hairpins_above.discard)(staff)
            if wedge.get("line-type") == "dashed":
                state.dashed.add(staff)
    for pedal in element.findall("direction-type/pedal"):
        steps = {"start": ["down"], "stop": ["up"], "change": ["up", "down"]}
        state.pending_pedal.setdefault(staff, []).extend(steps.get(pedal.get("type") or "", []))
    for other in element.findall("direction-type/other-direction"):
        if (other.text or "") in OTHER_PEDALS:
            state.pending_pedal.setdefault(staff, []).append(other.text or "")
    _notation_lines(element, staff, state)


def _notation_lines(element: ElementTree.Element, staff: int, state: _PartState) -> None:
    """Octave shifts and trill lines which take effect from this direction onward."""
    for octave in element.findall("direction-type/octave-shift"):
        size = int(octave.get("size", "8")) // 7
        kind = octave.get("type")
        state.ottava[staff] = (size if kind == "down" else -size) if kind != "stop" else 0
    for wavy in element.findall("direction-type/wavy-line"):
        kind = wavy.get("type")
        if kind in ("start", "stop"):
            state.pending_trill.setdefault(staff, []).append(kind)
    for dashes in element.findall("direction-type/dashes"):
        if dashes.get("type") == "stop" and staff in state.lined:
            state.lined.remove(staff)
            state.pending_lines.setdefault(staff, []).append("stop")


def _is_worded_line(element: ElementTree.Element) -> bool:
    """Whether the words of a direction begin a dashed line over the staff: ``rit. - - -``."""
    started = any(each.get("type") == "start" for each in element.iterfind("direction-type/dashes"))
    return started and element.get("placement") != "below"


def _staves_used(part: ElementTree.Element) -> int:
    """The staves a part's notes are on: an engine may write on a second one it never declares."""
    return max((_staff_of(note) for note in part.iter("note")), default=1)


def _beam(element: ElementTree.Element) -> BeamMark:
    """Where a scanned page's beam begins or ends, as its reader wrote it."""
    written = element.findtext("beam[@number='1']")
    return {"begin": BeamMark.START, "end": BeamMark.END}.get(written or "", BeamMark.AUTO)


def _staff_of(element: ElementTree.Element) -> int:
    """The staff a note or direction names, or the first."""
    number = int(element.findtext("staff") or 1)
    return number if number <= MOST_STAVES else 1


def _lyrics(element: ElementTree.Element) -> tuple[Syllable, ...]:
    """The syllables sung on a note, one per verse."""
    found = []
    for lyric in element.findall("lyric"):
        text = "".join(part.text or "" for part in lyric.findall("text"))
        if not text:
            continue
        number = lyric.get("number", "1")
        verse = int(number) - 1 if number.isdigit() and int(number) > 0 else 0
        place = lyric.findtext("syllabic") or "single"
        extender = lyric.find("extend") is not None
        found.append(Syllable(text, verse, place in ("begin", "middle"), extender))
    return tuple(found)


@dataclass
class _PartState:
    """What carries over from measure to measure within a part."""

    divisions: int = 1
    staves: int = 1
    tuplets: dict[str, dict[str, int]] = field(default_factory=dict)
    """The ids of the tuplets each voice has open by their number in the file, innermost last."""
    pending_dynamic: dict[int, str] = field(default_factory=dict)
    dynamics_above: set[int] = field(default_factory=set)
    hairpins_above: set[int] = field(default_factory=set)
    """The staves whose waiting dynamic is placed over the staff."""
    pending_texts: dict[int, list[TextMark]] = field(default_factory=dict)
    """Words met in directions, waiting for the next note of their staff."""
    pending_hairpin: dict[int, str] = field(default_factory=dict)
    pending_hairpin_end: set[int] = field(default_factory=set)
    pending_spots: dict[int, Spot] = field(default_factory=dict)
    """Where the page has the waiting dynamic or hairpin."""
    pending_pedal: dict[int, list[str]] = field(default_factory=dict)
    pending_at: dict[int, Fraction] = field(default_factory=dict)
    """Where the marks waiting for each staff stand: they go on a note starting there."""
    pending_voice: dict[int, str] = field(default_factory=dict)
    """The voice the waiting marks were written for, when their direction names one."""
    dashed: set[int] = field(default_factory=set)
    """The staves whose waiting hairpin is dashed: ``cresc.`` and a line."""
    spacer_hairpins: set[int] = field(default_factory=set)
    """The staves whose running hairpin began on a spacer rest: it ends on one too."""
    spacer_hairpin_voice: dict[int, str] = field(default_factory=dict)
    """The voice a staff's running spacer hairpin began in; its end goes there too, since
    LilyPond pairs a hairpin's start and end within one voice."""
    pending_trill: dict[int, list[str]] = field(default_factory=dict)
    pending_lines: dict[int, list[str]] = field(default_factory=dict)
    lined: set[int] = field(default_factory=set)
    """The staves over which a line of words runs."""
    ottava: dict[int, int] = field(default_factory=dict)
    ringing: set[int] = field(default_factory=set)
    """The ids of the notes with a tie that is not printed: one may go on over the bar line."""
    slurred: set[tuple[str, str]] = field(default_factory=set)
    """The slurs that start and stop at the chord being read, each by its type and number."""
    tied: set[Pitch] = field(default_factory=set)
    """The pitches a printed tie has begun at and not yet ended."""

    def come_from_nothing(self, element: ElementTree.Element, pitch: Pitch | None) -> list[str]:
        """The mark of a note whose printed tie comes from no note, as at a second ending.

        Such a tie is printed and does not sound: it has no ``tie`` beside its ``tied``. One begun
        before is over at the next note of its pitch, whether or not the file says that it stops.
        """
        if pitch is None:
            return []
        kinds = {tie.get("type") for tie in element.findall("notations/tied")}
        begun = pitch in self.tied
        self.tied.discard(pitch)
        if "start" in kinds:
            self.tied.add(pitch)
        sounds = any(tie.get("type") == "stop" for tie in element.findall("tie"))
        return ["repeat-tie"] if "stop" in kinds and not begun and not sounds else []

    def waiting(self, staff: int) -> bool:
        """Whether marks wait for a note of the staff."""
        return bool(
            self.pending_dynamic.get(staff)
            or self.pending_texts.get(staff)
            or self.pending_hairpin.get(staff)
            or staff in self.pending_hairpin_end
            or self.pending_pedal.get(staff)
            or self.pending_trill.get(staff)
            or self.pending_lines.get(staff)
        )

    def take(self, staff: int, spacer: bool = False) -> Marks:
        """The marks waiting for the staff, taken by a note or (``spacer``) a spacer rest."""
        ended = staff in self.pending_hairpin_end
        self.pending_hairpin_end.discard(staff)
        self.pending_at.pop(staff, None)
        self.pending_voice.pop(staff, None)
        if self.pending_hairpin.get(staff) and spacer:
            self.spacer_hairpins.add(staff)
        elif ended or self.pending_hairpin.get(staff):
            self.spacer_hairpins.discard(staff)
            if not spacer:
                self.spacer_hairpin_voice.pop(staff, None)
        dashed = staff in self.dashed
        self.dashed.discard(staff)
        above = staff in self.dynamics_above
        self.dynamics_above.discard(staff)
        return Marks(
            spot=self.pending_spots.pop(staff, Spot()),
            hairpin_text=dashed,
            dynamic_above=above and staff in self.pending_dynamic,
            dynamic=self.pending_dynamic.pop(staff, ""),
            texts=tuple(self.pending_texts.pop(staff, ())),
            hairpin_above=staff in self.pending_hairpin and staff in self.hairpins_above,
            hairpin_start=self.pending_hairpin.pop(staff, ""),
            hairpin_end=ended,
            pedal=tuple(self.pending_pedal.pop(staff, ())),
            trill_span=tuple(self.pending_trill.pop(staff, ())),
            text_span=tuple(self.pending_lines.pop(staff, ())),
        )


class _Reader:
    """Reads every part into events per staff and voice, and the global changes."""

    def __init__(
        self,
        part_names: dict[str, tuple[str, bool]] | None = None,
        held: Grid | None = None,
        sounds: dict[str, int] | None = None,
    ) -> None:
        self._part_names = part_names or {}
        self._sounds = sounds or {}
        """The General MIDI sound each part asks for, by its id."""
        self._grid = held
        self.beams_marked = False
        """Whether the file says its beams were written as seen, even with no grid."""
        self.grace_slurs = False
        self.stems_given = True
        """Whether the stems are those of a page or a program, not left to the engraver."""
        """Whether the file says a slur from a grace note is the grace note's own."""
        """The bars every part is held to, or None when each bar is as long as it reads."""
        self.spans: list[tuple[Fraction, Fraction]] = []
        """Where each measure, as written, begins and ends in every part (without a grid)."""
        self._passes: dict[Fraction, int] = {}
        """How often each repeat that ends at a position is played, when more than twice."""
        self._events: dict[tuple[int, int, str], list[Event]] = {}
        self._clefs: dict[tuple[int, int], dict[Fraction, Clef]] = {}
        self._rhythms: set[tuple[int, int]] = set()
        """The staves of one line, by part and staff."""
        self._keys: dict[tuple[int, int], dict[Fraction, Key]] = {}
        self._sounding: dict[tuple[int, int], dict[Fraction, int]] = {}
        """Per staff, semitones from a written note to the note that sounds, by position."""
        self._staff_counts: list[int] = []
        self._symbols: dict[int, list[tuple[str, int, int]]] = {}
        """How the staves of a part are joined, where the file says: the sign and the first and
        the last staff of each."""
        self._staff_names: dict[tuple[int, int], dict[str, str]] = {}
        """What single staves of a part are called (``STAFF_NAMES``), by part and staff."""
        self._names: list[str] = []
        self._times: dict[Fraction, TimeSignature] = {}
        self._numeric_time = False
        self._times_shown: set[bool] = set()
        """Whether its time signatures are printed: both, when some are and some are not."""
        self._tempos: dict[Fraction, TempoMark] = {}
        self._barlines: dict[Fraction, Barline] = {}
        self._inner: dict[Fraction, Barline] = {}
        """Repeat signs inside a bar, by position."""
        self._passed: set[Fraction] = set()
        """The bar lines inside a measure that a note is held over, which are not drawn."""
        self._thick_ends: set[Fraction] = set()
        """Where a repeat ends with two thick lines (``heavy-heavy``), by position."""
        self._breaks: dict[Fraction, bool] = {}
        """Where a program's layout begins a new line, by position: True for a new page."""
        self._systems: dict[Fraction, _SystemLayout] = {}
        """Where a program's layout places the line beginning at a position."""
        self._widths: dict[Fraction, float] = {}
        self._across: dict[int, tuple[Fraction, float]] = {}
        """The measure each event is printed in, by where it begins, and how far the middle of
        its heads is from the measure's left, in staff spaces."""
        """The width a program's layout gives the measure beginning at a position, in tenths."""
        self._sung: dict[int, float] = {}
        """How far under the middle of its staff the first verse of each event is printed."""
        self._marked: dict[int, list[PrintedMark]] = {}
        """Where the marks and the fingerings of each event are printed, if the file says it."""
        self._tempo_places: dict[Fraction, PrintedTempo] = {}
        self._pickup: Fraction | None = None
        self._measures: list[tuple[Fraction, Fraction]] = []
        """Where each measure of the first part begins and ends, as the file wrote them."""
        self._numbers: dict[Fraction, int] = {}
        """The numbers measures show, where the file says they are not as counted (``text``)."""
        self._unnumbered: set[Fraction] = set()
        """Where a measure after the first is ``implicit``: it has no number of its own."""
        self._rests_of_bars: frozenset[Fraction] = frozenset()
        """Those of them that are the rest of the bar before (:meth:`_find_rests_of_bars`)."""
        self._long_rests: dict[Fraction, LongRest] = {}
        """The rests of several bars printed as one, by where each begins."""
        self._within_rests: frozenset[Fraction] = frozenset()
        """Where the bars after the first begin in those that every part has."""
        self._length = Fraction(0)
        self._next_id = 0
        self._next_tuplet = 0
        self._looks: dict[int, tuple[bool, bool, int]] = {}
        """Whether each tuplet shows its figure and its bracket, and on which side, by id."""
        self._counts: dict[int, tuple[int, int]] = {}
        """How many notes each tuplet has, and in the time of how many, by id."""
        self._voltas: dict[Fraction, Volta] = {}
        self._ending_open: tuple[Fraction, str] | None = None
        self._spacers: dict[tuple[int, int], list[Spacer]] = {}
        """Marks that found no note where they stand, by part and staff: for spacer rests."""
        self._slur_marks: list[SlurMark] = []
        """Where the slurs of the file start and stop."""

    def _keep_measure(self, measure: ElementTree.Element, start: Fraction, end: Fraction) -> None:
        """Keep where a measure of the first part is, how wide and the number it shows."""
        self._measures.append((start, end))
        width, shown = _float(measure.get("width")), measure.get("text", "")
        if width is not None:
            self._widths[start] = width
        if shown.isdecimal():
            self._numbers[start] = int(shown)

    def read_part(self, part: ElementTree.Element) -> None:
        index = len(self._staff_counts)
        state = _PartState(staves=_staves_used(part))
        start = Fraction(0)
        for number, measure in enumerate(part.findall("measure")):
            before = {key: len(lane) for key, lane in self._events.items()}
            span = self._grid.spans[measure.get("number", "")] if self._grid else None
            if span is not None:
                start = span[0]  # a bar the part lacks stays empty
                state.tuplets.clear()  # an engine tells the tuplets of each bar by themselves
            until = None
            if number < len(self.spans):
                start, until = self.spans[number]
            end = self._read_measure(index, measure, start, state, span and span[1], until)
            if number == 0 and start == 0 and measure.get("implicit") == "yes" and end > start:
                self._pickup = end - start
            elif measure.get("implicit") == "yes":
                self._unnumbered.add(start)
            if span is not None:
                self._fit(index, before, span[0], end, timed=measure.get(TIMED) == "yes")
            self._slur_graces(index, before)
            if index == 0:
                self._keep_measure(measure, start, end)
            start = end
        for staff in list(state.pending_at):
            self._to_spacer(index, staff, state)
        self._staff_counts.append(state.staves)
        self._names.append(part.get("id", ""))
        self._length = max(self._length, start)

    def _settle_slurs(self) -> None:
        """Make each slur begin and end in one voice (:mod:`euterpes.core.importers.slurs`).

        Only for a page read by the program, as :meth:`_slur_graces`: a MusicXML file keeps the
        slurs it wrote.
        """
        if self._grid is None and not self.grace_slurs:
            return
        crossing = {
            event.id for lane in self._events.values() for event in lane if event.slur_voice
        }
        settle(self._events, self._slur_marks, crossing)

    def _slur_graces(self, part: int, before: dict[tuple[int, int, str], int]) -> None:
        r"""Make the grace notes slurred to the notes after them, in what a measure just read.

        Only for a page read by the program (a scan, or the signs of a PDF): there a slur from a
        grace note to the next note is what LilyPond draws for ``\appoggiatura``. A MusicXML
        file keeps the slur it wrote, so that an explicit slur on a grace note comes back as it
        went out.
        """
        if self._grid is None and not self.grace_slurs:
            return
        for key, lane in self._events.items():
            if key[0] == part:
                first = before.get(key, 0)
                lane[first:] = _slurred_graces(lane[first:])

    def _fit(
        self,
        part: int,
        before: dict[tuple[int, int, str], int],
        start: Fraction,
        end: Fraction,
        *,
        timed: bool,
    ) -> None:
        """Cut what a measure just read put past its end, in each voice of the part.

        Tuplets an engine made up to account for a rest it misread are undone first, except in a
        measure that is timed already (:data:`TIMED`).
        """
        for key, lane in self._events.items():
            if key[0] == part:
                first = before.get(key, 0)
                own = lane[first:] if timed else self._as_printed(lane[first:], start, end)
                lane[first:] = fitted(own, end)
                if self._grid and start not in self._grid.partials:
                    lane[first:] = with_bars_rest(lane[first:], start, end)

    def _as_printed(self, voice: list[Event], start: Fraction, end: Fraction) -> list[Event]:
        """A voice of a measure with the tuplets the page prints, not those an engine made up."""
        if self._grid and start in self._grid.quintuplets:
            fives = quintupled(voice, start, end, self._next_tuplet)
            if fives:
                ids = [each.id for event in fives for each in event.tuplets]
                self._next_tuplet = max(ids, default=self._next_tuplet - 1) + 1
                return fives
        return untupled(voice, start, end)

    def _read_measure(
        self,
        part: int,
        measure: ElementTree.Element,
        start: Fraction,
        state: _PartState,
        end: Fraction | None = None,
        until: Fraction | None = None,
    ) -> Fraction:
        """Read one measure and return where the next one starts: ``end``, when it is given.

        ``until`` is where the other parts end it: a part that holds less is silent up to there.
        """
        position = start
        furthest = start
        previous: tuple[int, str] | None = None
        for child in measure:
            if child.tag == "note":
                position, previous = self._note(part, child, position, state, previous)
                self._seen_across(part, previous, child, start)
            elif child.tag in ("backup", "forward"):
                step = self._length_of(child, state)
                # An engine may step back further than the measure goes; never before it.
                position = (
                    position + step if child.tag == "forward" else max(position - step, start)
                )
            elif child.tag == "barline" and child.get("location") == "middle":
                self._inner_sign(child, position)
            elif child.tag == "barline":
                self._barline(child, start)
            else:
                self._sign(part, child, position, state)
            furthest = max(furthest, position)
        if end is not None:
            furthest = end
        elif until is not None:
            furthest = max(furthest, until)
        for staff, at in list(state.pending_at.items()):
            if at < furthest:
                self._to_spacer(part, staff, state)
        self._barlines.update(self._measure_end_signs(measure, furthest))
        self._held_at_the_end(part, measure, furthest, state.staves)
        self._endings(measure, start, furthest)
        return furthest

    def _sign(
        self, part: int, child: ElementTree.Element, position: Fraction, state: _PartState
    ) -> None:
        """Read what stands at a position of a measure and takes no time."""
        if child.tag == "attributes":
            self._attributes(part, child, position, state)
        elif child.tag == "direction":
            self._direction(part, child, position, state)
        elif child.tag == "sound" and child.get("tempo"):
            self._tempo(position, float(child.get("tempo", "0")), Fraction(1, 4), "")
        elif child.tag == "print":
            self._print(child, position)

    def _print(self, child: ElementTree.Element, position: Fraction) -> None:
        """A new line or page of the layout a program wrote, where it begins, and its place."""
        if child.get("new-system") == "yes" or child.get("new-page") == "yes":
            page = child.get("new-page") == "yes"
            self._breaks[position] = self._breaks.get(position, False) or page
        layout = _system_layout(child)
        if layout is not None and position not in self._systems:
            self._systems[position] = layout

    def _seen_across(
        self,
        part: int,
        lane: tuple[int, str] | None,
        element: ElementTree.Element,
        measure: Fraction,
    ) -> None:
        """Keep where a program or a scan has the note or rest just read, and how it is turned.

        ``default-x`` says where the head's left is along its measure. The head of a chord that
        others stand aside from is the leftmost on a stem up, the rightmost on a stem down. A
        file that places its notes has its stems and the heights of its rests from the page too,
        unless it says that it does not know them; and it may say where their marks are.
        """
        left = _float(element.get("default-x"))
        if left is None or lane is None or element.get("print-object") == "no":
            return
        event = self._events[(part, *lane)][-1]
        self._marked.setdefault(event.id, []).extend(_printed_marks(element))
        if event.grace or event.kind is EventKind.MEASURE_REST:
            return
        middle = left / 10 + half_width(event.kind is EventKind.REST, event.duration)
        stem = {"up": 1, "down": -1}.get(element.findtext("stem") or "", 0)
        if event.id in self._across:
            middle = (max if stem < 0 else min)(middle, self._across[event.id][1])
        self._events[(part, *lane)][-1] = replace(
            event,
            stem=(stem or event.stem) if self.stems_given else 0,
            rest_pitch=_height(element),
        )
        self._across[event.id] = (measure, middle)
        under = sung_under(element)
        if under is not None:
            self._sung[event.id] = under

    def _system_places(self, bars: Sequence[Bar]) -> tuple[tuple[SystemPlace, ...], Printed]:
        """Where each line a program's layout places stands, and what it says to place it by.

        The distances between a line's staves are from middle line to middle line. Its bar
        lines are where its measures' widths put them, when every measure of the line has one;
        two measures that a repeat sign parts are one bar, with the sign inside it.
        Its staff's top line is so many staff spaces below the top margin, by position: the
        ``Y-offset`` that puts it there is fitted once the score is engraved
        (:func:`~euterpes.core.importers.placing.placed_as_printed`), and its notes are placed
        there too.
        """
        starts = sorted(self._systems)
        ends = {bar.end for bar in bars}
        if not starts:
            return (), Printed({}, {})
        measures = sorted(self._widths)
        places, tops = [], {}
        lefts: dict[Fraction, float] = {}
        cursor: float | None = None  # the line before's bottom line, in tenths from the top margin
        for at, following in zip(starts, [*starts[1:], None], strict=True):
            layout = self._systems[at]
            staff_top = layout.top
            if staff_top is None and layout.gap is not None and cursor is not None:
                staff_top = cursor + layout.gap
            distances = tuple(round((STAFF_TENTHS + gap) / 10, 2) for gap in layout.staff_gaps)
            own = [m for m in measures if at <= m and (following is None or m < following)]
            edges: tuple[float, ...] = ()
            if own and own[0] == at and len(own) == self._measures_from(at, following):
                total = 0.0
                for measure, after in zip(own, [*own[1:], None], strict=True):
                    lefts[measure] = total / 10
                    total += self._widths[measure]
                    # Else a sign inside the bar, or a bar inside a rest of several.
                    if after in self._rests_of_bars or after in self._within_rests:
                        continue
                    if after is None or after in ends:
                        edges += (round(total / 10, 2),)
            if staff_top is not None or distances or edges:
                places.append(SystemPlace(at, None, distances, edges))
            if staff_top is not None:
                tops[at] = staff_top / 10
                staves = 1 + len(layout.staff_gaps)
                cursor = staff_top + STAFF_TENTHS * staves + sum(layout.staff_gaps)
        notes = {
            event: lefts[measure] + middle
            for event, (measure, middle) in self._across.items()
            if measure in lefts
        }
        tempos = self._tempos_along(lefts, notes)
        return tuple(places), Printed(tops, notes, self._sung, tempos, self._marked)

    def _tempos_along(
        self, measures: Mapping[Fraction, float], notes: Mapping[int, float]
    ) -> dict[Fraction, PrintedTempo]:
        """How far along its line each tempo mark is that the file places, by its position.

        ``measures`` and ``notes`` are the lefts of the measures and the middles of the notes there.
        """
        found = {}
        for at, place in self._tempo_places.items():
            if place.beside is None:
                measure = max((start for start, _end in self._measures if start <= at), default=at)
                left = measures.get(measure)
            else:
                there = (
                    event
                    for lane, events in self._events.items()
                    for event in events
                    if lane[:2] == place.beside and event.onset == at
                )
                left = min(lefts_of(there, notes).values(), default=None)
            if left is not None:
                found[at] = replace(place, along=left + place.along, beside=None)
        return found

    def _measures_from(self, at: Fraction, until: Fraction | None) -> int:
        """How many measures of the first part begin from a position before another."""
        return sum(
            1 for start, _end in self._measures if at <= start and (until is None or start < until)
        )

    def _endings(self, measure: ElementTree.Element, start: Fraction, end: Fraction) -> None:
        """Volta brackets: an ending opened at a measure's left and closed at a right."""
        for barline in measure.findall("barline"):
            ending = barline.find("ending")
            if ending is None:
                continue
            numbers = [int(n) for n in re.findall(r"\d+", ending.get("number", ""))]
            if barline.get("location") == "left" and ending.get("type") == "start":
                label = (ending.text or "").strip() or volta_label(numbers) or "1."
                self._ending_open = (start, label)
            elif ending.get("type") in ("stop", "discontinue") and self._ending_open:
                opened, label = self._ending_open
                self._voltas.setdefault(opened, Volta(opened, end, label))
                self._ending_open = None

    def _to_spacer(self, part: int, staff: int, state: _PartState) -> None:
        """Hang the marks waiting for a staff on a spacer rest where they stand."""
        at = state.pending_at[staff]
        voice = state.pending_voice.get(staff, "")
        running = state.spacer_hairpin_voice.get(staff, "")
        taken = state.take(staff, spacer=True)
        if taken.hairpin_end and not voice:
            voice = running  # the end stands in the voice its hairpin began in
        if taken.hairpin_start:
            state.spacer_hairpin_voice[staff] = voice
        elif taken.hairpin_end:
            state.spacer_hairpin_voice.pop(staff, None)
        self._spacers.setdefault((part, staff), []).append((at, taken, voice))

    def _marks_at(
        self, part: int, staff: int, voice: str, onset: Fraction, state: _PartState
    ) -> Marks:
        """The marks for a note: those waiting where it starts. Ones left behind go on a spacer.

        Marks written for another voice wait for that voice's note.
        """
        if state.pending_voice.get(staff, voice) != voice and state.pending_at.get(staff) == onset:
            return Marks()
        at = state.pending_at.get(staff)
        ends_spacer_hairpin = (
            staff in state.spacer_hairpins
            and staff in state.pending_hairpin_end
            and staff not in state.pending_voice  # a named voice says where it ends
            # A note of the voice the hairpin began in takes its end, as the source has it.
            and state.spacer_hairpin_voice.get(staff, "") != voice
        )
        if at is not None and (at < onset or (at == onset and ends_spacer_hairpin)):
            self._to_spacer(part, staff, state)
        elif at == onset:
            return state.take(staff)
        return Marks()

    @staticmethod
    def _length_of(element: ElementTree.Element, state: _PartState) -> Fraction:
        return Fraction(int(element.findtext("duration") or 0), state.divisions * 4)

    def _attributes(
        self, part: int, element: ElementTree.Element, position: Fraction, state: _PartState
    ) -> None:
        divisions = int(element.findtext("divisions") or state.divisions)
        if divisions <= 0:
            raise MusicXmlError(
                N_("the file keeps time with {divisions} divisions"), divisions=divisions
            )
        state.divisions = divisions
        long_rest = long_rest_of(element)
        if long_rest is not None:
            self._long_rests[position] = long_rest
        declared = min(int(element.findtext("staves") or 1), MOST_STAVES)
        state.staves = max(state.staves, declared)
        self._symbols.setdefault(part, []).extend(_joined_staves(element, state.staves))
        for key in element.findall("key"):
            fifths = int(key.findtext("fifths") or 0)
            mode = key.findtext("mode") or "major"
            number = key.get("number")
            staves = [int(number)] if number else range(1, state.staves + 1)
            for staff in staves:
                self._keys.setdefault((part, staff), {})[position] = Key(fifths, mode)
        time = element.find("time")
        if time is not None and time.findtext("beats") and time.findtext("beat-type"):
            beats = sum(
                int(part_beats) for part_beats in (time.findtext("beats") or "4").split("+")
            )
            written = TimeSignature(beats, int(time.findtext("beat-type") or 4))
            shown = time.get("print-object") != "no"
            self._times_shown.add(shown)
            if shown and written.sign and time.get("symbol") not in ("common", "cut"):
                self._numeric_time = True  # MusicXML shows numbers unless it names a sign
            told = shown or written != self._time_in_force(position)
            if told and not self._grid:  # a grid brings its own metres
                self._times[position] = written
        for clef in element.findall("clef"):
            found = clef_of(clef)
            if found is not None:
                self._clefs.setdefault((part, int(clef.get("number", "1"))), {})[position] = found
        self._rhythms |= {
            (part, int(details.get("number", "1")))
            for details in element.findall("staff-details")
            if details.findtext("staff-lines") == "1"
        }
        self._transposes(part, element, position, state.staves)

    def _time_in_force(self, position: Fraction) -> TimeSignature | None:
        """The last time signature read up to a position, if there is one."""
        return self._times.get(max((at for at in self._times if at <= position), default=position))

    def _transposes(
        self, part: int, element: ElementTree.Element, position: Fraction, count: int
    ) -> None:
        """Note how far each staff of a transposing part sounds from what is written."""
        for transpose in element.findall("transpose"):
            chromatic = int(transpose.findtext("chromatic") or 0)
            semitones = chromatic + 12 * int(transpose.findtext("octave-change") or 0)
            number = transpose.get("number")
            for staff in [int(number)] if number else range(1, count + 1):
                changes = self._sounding.setdefault((part, staff), {})
                changes[position] = max(min(semitones, 60), -60)  # beyond is no instrument

    def _note(
        self,
        part: int,
        element: ElementTree.Element,
        position: Fraction,
        state: _PartState,
        previous: tuple[int, str] | None,
    ) -> tuple[Fraction, tuple[int, str] | None]:
        """Read one note; returns the position after it and where it went (staff, voice)."""
        staff = _staff_of(element)
        voice = element.findtext("voice") or "1"
        grace_mark = element.find("grace")
        grace = grace_mark is not None
        length = Fraction(0) if grace else self._length_of(element, state)
        pitch = _pitch(element)
        tie = any(tie.get("type") == "start" for tie in element.findall("tie"))
        marked = _articulations(element)
        shape, joined = xml_names.arpeggio_of(element.findall("notations/*"))
        signs = (*(name for name, _side in marked), *state.come_from_nothing(element, pitch))
        above, below = (
            tuple(name for name, side in marked if side == wanted) for wanted in ("above", "below")
        )
        if element.get("print-object") == "no" and pitch is not None:
            lane = self._events.get((part, staff, voice), [])
            if self._goes_on(lane, element, (position, length), state):
                chord_note = element.find("chord") is not None
                return position if chord_note else position + length, (staff, voice)
        slurs = element.findall("notations/slur")
        # An acciaccatura's own slur, as Euterpes names it, comes with the command.
        implied = [s for s in slurs if s.get("id", "").startswith("grace-slur-")]
        slurs = [s for s in slurs if s not in implied]
        # A chord with no note before it, as an engine may write, is read as a note of its own.
        if element.find("chord") is not None and previous is not None:
            if pitch is not None:
                # The chord of the note before, also where it is written on the other staff.
                chord = self._events[(part, *previous)]
                before = chord[-1]
                # A mark or a slur is the whole chord's, whichever of its notes it is written on.
                more = (m for m in signs if m not in before.articulations)
                # The same slur on two of them is one, and each has a number of its own.
                new = _slur_ends(slurs) - state.slurred
                state.slurred |= new
                self._slur_marks += slur_marks(new, before, (part, *previous))
                chord[-1] = replace(
                    before,
                    notes=(*before.notes, self._note_of(pitch, tie, element)),
                    articulations=(*before.articulations, *more),
                    arpeggio_shape=before.arpeggio_shape or shape,
                    arpeggio_joined=before.arpeggio_joined or joined,
                    forced_above=(*before.forced_above, *above),
                    forced_below=(*before.forced_below, *below),
                    texts=(*before.texts, *_finger_changes(element)),
                    slur_starts=before.slur_starts + sum(1 for kind, _ in new if kind == "start"),
                    slur_ends=before.slur_ends + sum(1 for kind, _ in new if kind == "stop"),
                    slur_side=before.slur_side or _curves_side(slurs),
                )
            return position, previous
        state.slurred = _slur_ends(slurs)
        lane = self._events.setdefault((part, staff, voice), [])
        onset = position
        tuplets = self._tuplets(element, state)
        duration = _duration(element, length, tuplets)
        trembled = _tremolo(element, duration) if pitch is not None else 0
        kind = EventKind.NOTE if pitch is not None else EventKind.REST
        rest = element.find("rest")
        if rest is not None and element.get("print-object") == "no":
            kind = EventKind.SKIP  # the time passes, and the page shows nothing
        elif rest is not None and rest.get("measure") == "yes":
            kind = EventKind.MEASURE_REST
        marks = self._marks_at(part, staff, voice, onset, state)
        lane.append(
            Event(
                id=self._next_id,
                kind=kind,
                onset=onset,
                length=length,
                duration=duration,
                notes=(self._note_of(pitch, tie, element),) if pitch is not None else (),
                tuplets=tuplets,
                grace=grace,
                grace_slash=grace_mark is not None and grace_mark.get("slash") == "yes",
                grace_slur=grace and any(s.get("type") == "start" for s in implied),
                beam=_beam(element) if self._grid or self.beams_marked else BeamMark.AUTO,
                articulations=signs,
                arpeggio_shape=shape,
                arpeggio_joined=joined,
                forced_above=above,
                forced_below=below,
                tremolo=trembled,
                tremolo_pair=_tremolo_pair(element, trembled),
                dynamic=marks.dynamic,
                dynamic_above=marks.dynamic_above,
                dynamic_shift=marks.spot.shift,
                places=marks.spot.places,
                texts=(*marks.texts, *_finger_changes(element)),
                slur_starts=sum(1 for slur in slurs if slur.get("type") == "start"),
                slur_ends=sum(1 for slur in slurs if slur.get("type") == "stop"),
                slur_side=_curves_side([*slurs, *implied]),
                lyrics=_lyrics(element),
                hairpin_start=marks.hairpin_start,
                hairpin_end=marks.hairpin_end,
                hairpin_text=marks.hairpin_text,
                hairpin_above=marks.hairpin_above,
                pedal=marks.pedal,
                trill_span=marks.trill_span,
                text_span=marks.text_span,
                ottava=state.ottava.get(staff, 0),
            )
        )
        if tie and element.find("notations/tied") is None:
            state.ringing.add(self._next_id)
        ends = [_slur_end(slur) for slur in slurs]  # two may begin at a note with no number
        self._slur_marks += slur_marks(ends, lane[-1], (part, staff, voice))
        self._next_id += 1
        return position + length, (staff, voice)

    @staticmethod
    def _goes_on(
        lane: list[Event],
        element: ElementTree.Element,
        when: tuple[Fraction, Fraction],
        state: _PartState,
    ) -> bool:
        """Whether an unprinted note is what the note before it has left, which it then lasts too.

        So a note is written that rings on over a bar line with no tie printed, as in editions
        of old music with bar lines between the staves only: one note, tied to itself unseen.
        """
        position, length = when
        stops = any(tie.get("type") == "stop" for tie in element.findall("tie"))
        if not stops or not lane or lane[-1].id not in state.ringing:
            return False
        before, pitch = lane[-1], _pitch(element)
        printed = any(tie.get("type") == "start" for tie in element.findall("notations/tied"))
        up = _tie_up(element)
        notes = tuple(
            replace(n, tie=printed, tie_up=up) if n.pitch == pitch else n for n in before.notes
        )
        if element.find("chord") is not None:
            lane[-1] = replace(before, notes=notes)
            return True
        if before.end != position:
            return False
        whole = plain = before.length + length
        for tuplet in before.tuplets:
            plain /= tuplet.ratio
        shown = Duration(before.duration.log2, before.duration.dots)
        if shown.length != plain:
            shown = Duration.from_length(plain) or replace(shown, multiplier=plain / shown.length)
        lane[-1] = replace(before, notes=notes, length=whole, duration=shown)
        return True

    def _note_of(self, pitch: Pitch, tie: bool, element: ElementTree.Element) -> Note:
        """A note of a chord. On a scanned page a natural printed before it is kept as forced.

        An engine gives an F with a natural and an F with no sign alike as F; only the sign
        tells them apart when a key the engine missed is put back (``scanned.tidy``). A sign
        marked as a reminder of what the key and the bar already say is kept in any file.
        """
        printed = (element.findtext("accidental") or "").strip() == "natural"
        sign = element.find("accidental")
        reminder = sign is not None and sign.get("cautionary") == "yes"
        fingers = [(int(f), below) for f, below in _fingerings(element) if f in _FINGERS]
        finger, below = fingers[0] if fingers else (None, False)
        return Note(
            pitch,
            tie=tie,
            finger=finger,
            forced_accidental=reminder or (self._grid is not None and printed and pitch.alter == 0),
            finger_below=below,
            extra_fingers=tuple(fingers[1:]),
            tie_up=_tie_up(element) if tie else None,
        )

    def _tuplets(self, element: ElementTree.Element, state: _PartState) -> tuple[Tuplet, ...]:
        """The tuplets the note sits in, outermost first, from the open stack and this note.

        A file may write the notes of two voices by turns: those of one end no tuplet of the
        other. One that begins with the number of an open one ends that: nested ones differ in it.
        """
        still_open = state.tuplets.setdefault(element.findtext("voice") or "", {})
        modification = element.find("time-modification")
        if modification is None:
            still_open.clear()
            return ()
        actual = int(modification.findtext("actual-notes") or 3)
        normal = int(modification.findtext("normal-notes") or 2)
        if actual <= 0 or normal <= 0:  # a tuplet of no notes: the note is read as a plain one
            still_open.clear()
            return ()
        marks = element.findall("notations/tuplet")
        opening = [mark for mark in marks if mark.get("type") == "start"]
        for marked in opening or ([] if still_open else [ElementTree.Element("tuplet")]):
            still_open.pop(marked.get("number", "1"), None)
            around = [self._counts[tuplet_id] for tuplet_id in still_open.values()]
            still_open[marked.get("number", "1")] = self._next_tuplet
            self._counts[self._next_tuplet] = _counts(marked, (actual, normal), around)
            self._looks[self._next_tuplet] = (
                marked.get("show-number") != "none",
                marked.get("bracket") != "no",
                {"above": 1, "below": -1}.get(marked.get("placement", ""), 0),
            )
            self._next_tuplet += 1
        alone = len(still_open) == 1
        found = tuple(
            Tuplet(
                tuplet_id,
                *((actual, normal) if alone else self._counts[tuplet_id]),
                *self._looks[tuplet_id][:2],
                side=self._looks[tuplet_id][2],
            )
            for tuplet_id in still_open.values()
        )
        for mark in marks:
            if mark.get("type") == "stop":
                still_open.pop(mark.get("number", "1"), None)
        return found

    def _direction(
        self, part: int, element: ElementTree.Element, position: Fraction, state: _PartState
    ) -> None:
        staff = _staff_of(element)
        if state.pending_at.get(staff, position) != position:
            self._to_spacer(part, staff, state)  # marks elsewhere that no note took
        tempo = self._tempos.get(position)
        self._direction_marks(element, (part, staff), position, state)
        if self._tempos.get(position) is not tempo and (
            place := read_tempo_place(element, (part, staff))
        ):
            self._tempo_places[position] = place
        if state.waiting(staff):
            state.pending_at.setdefault(staff, position)
            voice = element.findtext("voice") or ""
            if voice:
                state.pending_voice.setdefault(staff, voice)

    def _direction_marks(
        self,
        element: ElementTree.Element,
        where: tuple[int, int],
        position: Fraction,
        state: _PartState,
    ) -> None:
        part, staff = where
        _marks_of_direction(element, staff, state)
        _dynamics_of(element, staff, state)
        for other in element.findall("direction-type/other-direction"):
            kind, _, name = (other.text or "").partition(" ")
            if kind in xml_names.STAFF_NAMES:
                self._staff_names.setdefault((part, staff), {})[kind] = name
        over = _over_the_bar(element, position)
        if over:
            state.pending_texts.setdefault(staff, []).extend(over)
        words = element.findall("direction-type/words")
        metronome = element.find("direction-type/metronome")
        sound = element.find("sound")
        word = " ".join((w.text or "").strip() for w in words).strip()
        tempo_word = (
            word
            if words
            and (
                metronome is not None or sound is not None or element.get("system") in TEMPO_SYSTEMS
            )
            else ""
        )
        if metronome is not None and metronome.findtext("per-minute"):
            unit = _TYPES.get(metronome.findtext("beat-unit") or "quarter", 2)
            beat = Duration(unit, 1 if metronome.find("beat-unit-dot") is not None else 0).length
            said = metronome.findtext("per-minute")
            self._tempo(position, _first_number(said), beat, tempo_word, _range_end(said))
        elif self._grid is not None and (written := metronome_words(word)) is not None:
            # A scan: its engine reads a drawn "♩ = 120" as the letters of a word.
            self._tempo(position, written.per_minute, written.beat, written.words)
        elif sound is not None and sound.get("tempo") and position not in self._tempos:
            speed = _first_number(sound.get("tempo"))
            self._tempo(position, speed, Fraction(1, 4), tempo_word)
        elif tempo_word:
            self._tempos[position] = TempoMark(position, Fraction(1, 4), None, tempo_word)
        elif word and staff not in state.lined and _is_worded_line(element):
            state.lined.add(staff)
            state.pending_lines.setdefault(staff, []).append(f"start:{word}")
        elif word:
            state.pending_texts.setdefault(staff, []).extend(
                read_words(w, element.get("placement") == "below") for w in words if w.text
            )

    def _tempo(
        self,
        position: Fraction,
        per_minute: float,
        beat: Fraction,
        word: str,
        up_to: float | None = None,
    ) -> None:
        if per_minute > 0:
            self._tempos[position] = TempoMark(position, beat, per_minute, word, up_to=up_to)
        elif word:  # no number to be had: the word alone
            self._tempos[position] = TempoMark(position, Fraction(1, 4), None, word)

    def _barline(self, element: ElementTree.Element, start: Fraction) -> None:
        repeat = element.find("repeat")
        if (
            element.get("location") == "left"
            and repeat is not None
            and repeat.get("direction") == "forward"
            and start > 0
        ):
            closing = self._barlines.get(start) in (Barline.REPEAT_END, Barline.REPEAT_END_START)
            both = (
                Barline.REPEAT_END_START_THICK
                if start in self._thick_ends
                else Barline.REPEAT_END_START
            )
            self._barlines[start] = both if closing else Barline.REPEAT_START

    def _inner_sign(self, element: ElementTree.Element, position: Fraction) -> None:
        """A repeat sign or a double bar inside a bar."""
        repeat = element.find("repeat")
        if repeat is None:
            style = _BAR_STYLES.get(element.findtext("bar-style") or "")
            if style in (Barline.DOUBLE, Barline.FINAL):
                self._inner[position] = style
            elif style is Barline.INVISIBLE:
                self._passed.add(position)
            return
        backward = repeat.get("direction") == "backward"
        sign = Barline.REPEAT_END if backward else Barline.REPEAT_START
        if backward:
            self._count_passes(repeat, position)
        if element.findtext("bar-style") == "heavy-heavy":
            self._thick_ends.add(position)
        if self._inner.get(position, sign) is not sign:  # one ends where the next begins
            thick = position in self._thick_ends
            sign = Barline.REPEAT_END_START_THICK if thick else Barline.REPEAT_END_START
        self._inner[position] = sign

    def _count_passes(self, repeat: ElementTree.Element, position: Fraction) -> None:
        """How often the repeat ending here is played: ``times``, within reason."""
        written = repeat.get("times", "")
        if written.isdecimal() and (times := int(written[:9])) > 2:
            self._passes[position] = min(times, MOST_PASSES)

    def _measure_end_signs(
        self, measure: ElementTree.Element, end: Fraction
    ) -> dict[Fraction, Barline]:
        for barline in measure.findall("barline"):
            if barline.get("location", "right") != "right":
                continue
            repeat = barline.find("repeat")
            if repeat is not None and repeat.get("direction") == "backward":
                self._count_passes(repeat, end)
                if barline.findtext("bar-style") == "heavy-heavy":
                    self._thick_ends.add(end)
                return {end: Barline.REPEAT_END}
            style = _BAR_STYLES.get(barline.findtext("bar-style") or "")
            if style is not None:
                return {end: style}
        return {}

    def _held_at_the_end(
        self, part: int, measure: ElementTree.Element, end: Fraction, staves: int
    ) -> None:
        """A fermata over the bar line a measure ends at, on a spacer rest right before it."""
        for barline in measure.findall("barline"):
            if barline.get("location", "right") != "right":
                continue
            for sign in barline.findall("fermata"):
                staff = staves if sign.get("type") == "inverted" else 1
                marks = Marks(articulations=("fermata",))
                self._spacers.setdefault((part, staff), []).append(
                    (end - _BEFORE_THE_BAR_LINE, marks, "")
                )

    def _overlong(self, changes: tuple[TimeChange, ...]) -> list[tuple[Fraction, Fraction]]:
        """The bars that are longer than their time signature says: cadenzas.

        Each is a measure, or a part of one that says which bar lines a note is held over.
        """
        if self._grid is not None:
            return []
        return [
            (start, end)
            for whole in self._whole_measures()
            for start, end in pairwise(
                sorted({*whole, *(at for at in self._passed if whole[0] < at < whole[1])})
            )
            if end - start > change_at(changes, start).time.bar_length
        ]

    def _short_measures(self, changes: tuple[TimeChange, ...]) -> dict[Fraction, Fraction]:
        """Measures holding less than their time signature says, but for the last one.

        Where each begins, and how long it is.
        """
        return {
            start: end - start
            for start, end in self._whole_measures()[:-1]
            if 0 < end - start < change_at(changes, start).time.bar_length
        }

    def _whole_measures(self) -> list[tuple[Fraction, Fraction]]:
        """Where each measure begins and ends, one that is the rest of a bar joined to its bar."""
        whole: list[tuple[Fraction, Fraction]] = []
        for start, end in self._measures:
            if start in self._rests_of_bars and whole:
                start = whole.pop()[0]
            whole.append((start, end))
        return whole

    def _find_rests_of_bars(self, changes: tuple[TimeChange, ...]) -> frozenset[Fraction]:
        """Where a measure without a number is the rest of the bar that the one before begins.

        MusicXML writes a bar cut by a repeat sign or a double bar as two measures, the second
        ``implicit``; the two last as long as one bar of the metre. A bar that a line's end cuts
        with no bar line there (its style is ``none``) may be of any length.
        """
        turns = {change.position for change in changes}
        return frozenset(
            at
            for (start, at), (_at, end) in pairwise(self._measures)
            if at in self._unnumbered - turns
            and (
                end - start == change_at(changes, start).time.bar_length
                or self._barlines.get(at) is Barline.INVISIBLE
            )
        )

    def _ends_unlined(self) -> bool:
        """Whether every measure's bar line is said to be left out."""
        return all(self._barlines.get(end) is Barline.INVISIBLE for _, end in self._measures)

    def _signs_inside(self, bars: tuple[Bar, ...]) -> tuple[tuple[Fraction, Barline], ...]:
        """The repeat signs and double bars inside a bar.

        Those read there, and those at the end of a measure that is only a part of its bar: in a
        page read by the program, wherever a double bar stands and no bar ends.
        """
        page = (Barline.DOUBLE, Barline.FINAL) if self._grid is not None else ()
        ends = {bar.end for bar in bars}
        cut = {
            at: sign
            for at, sign in self._barlines.items()
            if at not in ends and (sign in {*REPEAT_SIGNS, *page} or at in self._rests_of_bars)
        }
        return tuple(sorted({**self._inner, **cut}.items()))

    def score(
        self,
        header: tuple[tuple[str, str], ...],
        paragraphs: tuple[Paragraph, ...] = (),
        page: _PageDefaults | None = None,
    ) -> tuple[Score, Printed]:
        """The score read, and where its file has its lines and notes on the page."""
        times = dict(self._grid.meters if self._grid else self._times)
        times.setdefault(Fraction(0), DEFAULT_TIME)
        unbarred = self._grid is not None and self._grid.unbarred
        if len(self._measures) > 1 and self._ends_unlined():
            unbarred = True  # its bars have no lines at all, and need none said to be left out
            self._barlines = {}
        changes = tuple(TimeChange(at, time) for at, time in sorted(times.items()))
        length = self._length
        if too_long(changes, length):
            raise MusicXmlError(
                N_("a tune longer than {count} bars cannot be read"), count=MOST_BARS
            )
        if self._grid is None:
            self._rests_of_bars = self._find_rests_of_bars(changes)
        short = dict(self._grid.partials) if self._grid else self._short_measures(changes)
        pickup = self._pickup or short.pop(Fraction(0), None)  # marked as one or not
        overlong = self._overlong(changes)
        bars = build_bars(changes, length, pickup, self._barlines, overlong, short)
        unlined = {at for at, sign in self._barlines.items() if sign is Barline.INVISIBLE}
        broken = self._rests_of_bars & (self._breaks.keys() | unlined)
        bars = renumbered(split_bars(bars, broken, self._barlines), self._numbers)
        voltas = tuple(volta for _, volta in sorted(self._voltas.items()))
        inner = self._signs_inside(bars)
        passes = tuple(sorted(self._passes.items()))
        self._place_spacers([bar.end for bar in bars])
        self._join_across()
        self._settle_slurs()
        joined = self._join_rests(bars)
        staves: list[Staff] = []
        groups: list[StaffGroup] = []
        for part, count in enumerate(self._staff_counts):
            numbers = []
            for staff in range(1, count + 1):
                numbers.append(len(staves))
                staves.append(self._staff(part, staff, len(staves)))
            groups += self._groups_of(part, numbers)
        places, printed = self._system_places(bars)
        breaks = tuple(sorted(at for at in self._breaks if 0 < at < length))
        # A page whose every line has its place is laid out: its lines hold what they hold there.
        placed = {Fraction(0), *breaks} <= printed.staff_tops.keys()
        laid_out = ((Fraction(0), length),) if placed else ()
        found = Score(
            staves=tuple(staves),
            groups=tuple(groups),
            times=changes,
            tempos=tuple(mark for _, mark in sorted(self._tempos.items())),
            bars=bars,
            play_order=play_order(from_signs(bars, voltas, inner, passes), length),
            voltas=voltas,
            inner_signs=inner,
            repeat_passes=passes,
            header=header,
            paragraphs=paragraphs,
            breaks=breaks,
            fixed_lines=laid_out,
            fixed_pages=laid_out,
            page_breaks=tuple(
                sorted(at for at, new in self._breaks.items() if new and 0 < at < length)
            ),
            numeric_time=self._numeric_time,
            blank_gaps=True,
            bar_lines=not unbarred,
            time_signatures=self._times_shown != {False}
            and (self._grid is None or not self._grid.unmetered),
            paper_mm=None if page is None else page.paper_mm,
            staff_size=None if page is None else page.staff_size,
            margins_mm=None if page is None else page.margins_mm,
            indents_mm=self._indents(page),
            system_places=places,
            joined=joined,
        )
        return found, printed

    def _join_rests(self, bars: tuple[Bar, ...]) -> tuple[tuple[int, int], ...]:
        """The rests of several bars that print as one, their bars told apart from the others."""
        if not self._long_rests:
            return ()
        lines = {at for at, sign in self._barlines.items() if sign is not Barline.NORMAL}
        changes = {*self._breaks, *self._times, *self._tempos, *lines}
        changes.update(at for keys in self._keys.values() for at in keys)
        changes.update(at for clefs in self._clefs.values() for at in clefs)
        events = [event for lane in self._events.values() for event in lane]
        joined = joined_rests(self._long_rests, bars, events, changes)
        self._within_rests = frozenset(
            bars[index].start
            for first, count in joined
            for index in range(first + 1, first + count)
        )
        thick = {
            bars[first].start
            for first, _count in joined
            if not self._long_rests[bars[first].start].signs
        }
        for lane in self._events.values():
            lane[:] = [as_thick_bar(event, thick) for event in lane]
        return joined

    def _indents(self, page: _PageDefaults | None) -> tuple[float | None, float | None]:
        """How far in the first line and the others start, from the lines' left margins."""
        if page is None:
            return (None, None)
        lefts = [layout.left for _at, layout in sorted(self._systems.items())]
        if not lefts:
            return (None, None)
        first, later = lefts[0], min(lefts[1:], default=lefts[0])
        if first == later == 0:  # LilyPond sets the first line in, unless told
            named = any(text and shown for text, shown in self._part_names.values())
            return (None, None) if named else (0.0, None)
        return (round(first * page.tenth_mm, 2), round(later * page.tenth_mm, 2))

    def _place_spacers(self, bar_lines: list[Fraction]) -> None:
        """Spacer rests carrying the marks no note took.

        One written for a voice with notes fills that voice's gap where it stands; the rest go
        in a voice of their own, each lasting until the next mark there. All are cut at the bar
        lines.
        """
        staves = {(part, staff) for part, staff, _voice in self._events}
        for part, staff in sorted(staves):
            lanes = {
                voice: lane
                for (own_part, own_staff, voice), lane in self._events.items()
                if (own_part, own_staff) == (part, staff)
            }
            end_where_begun(lanes, self._spacers.setdefault((part, staff), []))
        for (part, staff), marks in self._spacers.items():
            if not marks:
                continue
            apart: list[tuple[Fraction, Marks]] = []
            for at, taken, voice in sorted(marks, key=lambda item: item[0]):
                lane = self._events.get((part, staff, voice), [])
                if voice and taken == HAIRPIN_END and _end_on_a_rest(lane, at):
                    continue
                until = _gap_end(lane, at) if voice else None
                later = [
                    other
                    for other, _marks, other_voice in marks
                    if other_voice == voice and other > at
                ]
                if until is not None and later:
                    until = min(until, min(later))  # the next mark there begins where this ends
                if until is None:
                    if voice and taken.hairpin_end:
                        apart += taken_out(lane, at)
                    apart.append((at, taken))
                else:
                    lane.extend(self._spacers_for(at, until, taken, bar_lines))
            apart.sort(key=lambda item: item[0])
            events = self._events.setdefault((part, staff, SPACER_VOICE), [])
            for index, (at, taken) in enumerate(apart):
                until = apart[index + 1][0] if index + 1 < len(apart) else self._length
                events.extend(self._spacers_for(at, until, taken, bar_lines))

    def _spacers_for(
        self, at: Fraction, until: Fraction, marks: Marks, bar_lines: list[Fraction]
    ) -> list[Event]:
        """Spacer rests from ``at`` to ``until``, the first carrying the marks."""
        return [
            self._spacer(piece.onset, piece.duration, marks if number == 0 else Marks())
            for number, piece in enumerate(silences(at, max(until - at, Fraction(0)), bar_lines))
        ]

    def _spacer(self, onset: Fraction, duration: Duration, marks: Marks) -> Event:
        self._next_id += 1
        return Event(
            id=self._next_id - 1,
            kind=EventKind.SKIP,
            onset=onset,
            length=duration.length,
            duration=duration,
            dynamic=marks.dynamic,
            dynamic_above=marks.dynamic_above,
            dynamic_shift=marks.spot.shift,
            places=marks.spot.places,
            texts=marks.texts,
            hairpin_start=marks.hairpin_start,
            hairpin_end=marks.hairpin_end,
            hairpin_text=marks.hairpin_text,
            hairpin_above=marks.hairpin_above,
            pedal=marks.pedal,
            articulations=marks.articulations,
        )

    def _join_across(self) -> None:
        """Mark the notes of each beam that joins two staves as one voice (``slur_voice``)."""
        voices: dict[tuple[int, str], list[tuple[int, int, str]]] = {}
        for key in self._events:
            voices.setdefault((key[0], key[2]), []).append(key)
        beams = 0
        for keys in voices.values():
            if len(keys) < 2:
                continue
            notes = [(event, key) for key in keys for event in self._events[key]]
            notes = [(event, key) for event, key in notes if beamable(event)]
            notes.sort(key=lambda each: (each[0].onset, each[0].id))
            for beam in _beams_across(notes):
                beams += 1
                for lane in (self._events[key] for key in keys):
                    lane[:] = [
                        replace(event, slur_voice=beams) if event.id in beam else event
                        for event in lane
                    ]

    def _groups_of(self, part: int, numbers: list[int]) -> list[StaffGroup]:
        """How a part's staves are joined: by one brace where the file does not say."""
        symbols = self._symbols.get(part) or [("brace", 1, len(numbers))]
        return [
            StaffGroup(_SYMBOLS[kind], tuple(numbers[first - 1 : last]))
            for kind, first, last in dict.fromkeys(symbols)
            if kind in _SYMBOLS and 1 <= first < last <= len(numbers)
        ]

    def _staff(self, part: int, staff: int, number: int) -> Staff:
        lanes = sorted(
            (voice, events)
            for (p, s, voice), events in self._events.items()
            if p == part and s == staff and events
        )
        voices = tuple(
            Voice(
                0 if len(lanes) == 1 else index + 1,
                tuple(sorted(events, key=lambda event: event.onset)),
            )
            for index, (_, events) in enumerate(lanes)
        )
        clefs = self._clefs.get((part, staff), {})
        keys = self._keys.get((part, staff), {})
        called = self._staff_names.get((part, staff), {})
        full, short = (called.get(kind, "") for kind in xml_names.STAFF_NAMES)
        name, printed = ("", False)
        if self._staff_counts[part] == 1:
            name, printed = self._part_names.get(self._names[part], ("", False))
        clefs.setdefault(Fraction(0), Clef.TREBLE)
        keys.setdefault(Fraction(0), C_MAJOR)
        sounding = self._sounding.get((part, staff), {})
        changed = tuple(sorted(sounding.items())) if any(sounding.values()) else ()
        program = program_for_name(full) if full else None  # what the page calls it
        return Staff(
            number=number,
            voices=voices,
            sounding=sounding.get(Fraction(0), 0),
            sounding_changes=changed,
            clefs=tuple(ClefChange(at, clef) for at, clef in sorted(clefs.items())),
            keys=tuple(KeyChange(at, key) for at, key in sorted(keys.items())),
            program=self._sounds.get(self._names[part]) if program is None else program,
            name="" if printed else name,
            instrument=full or (name if printed else ""),
            short_instrument=short,
            rhythm=(part, staff) in self._rhythms,
        )


def _joined_staves(attributes: ElementTree.Element, count: int) -> Iterator[tuple[str, int, int]]:
    """The signs that join staves of a part, each with the first and the last of them."""
    for symbol in attributes.findall("part-symbol"):
        first, last = (symbol.get(f"{end}-staff") or "" for end in ("top", "bottom"))
        yield (
            (symbol.text or "").strip(),
            int(first) if first.isdigit() else 1,
            int(last) if last.isdigit() else count,
        )


_SYMBOLS = {"brace": GroupKind.BRACE, "bracket": GroupKind.BRACKET, "square": GroupKind.BRACKET}
"""What the staves of a part are joined by, by the name of its ``part-symbol``."""


def _beams_across(notes: list[tuple[Event, tuple[int, int, str]]]) -> list[set[int]]:
    """The beams written over the notes of a voice that join more than one of its lanes."""
    found: list[set[int]] = []
    beam: list[tuple[Event, tuple[int, int, str]]] = []
    for event, lane in notes:
        if event.beam is BeamMark.START:
            beam = [(event, lane)]
        elif beam:
            beam.append((event, lane))
        if event.beam is BeamMark.END:
            if len({lane for _event, lane in beam}) > 1:
                found.append({event.id for event, _lane in beam})
            beam = []
    return found


def _end_on_a_rest(lane: list[Event], at: Fraction) -> bool:
    """End a hairpin on the rest that begins at ``at``; whether the lane has such a rest."""
    for place, event in enumerate(lane):
        if event.onset == at and event.kind is EventKind.REST:
            lane[place] = replace(event, hairpin_end=True)
            return True
    return False


def _gap_end(lane: list[Event], at: Fraction) -> Fraction | None:
    """Where the silence of a voice that holds ``at`` ends, or None if a note sounds there."""
    if not lane or any(event.onset <= at < event.end for event in lane):
        return None
    return min((event.onset for event in lane if event.onset > at), default=None)


def _first_number(written: str | None) -> float:
    """The first number of a tempo as printed, such as ``63-76`` or ``c. 120``; 0 without one."""
    found = re.search(r"\d+(?:\.\d+)?", written or "")
    return float(found.group()) if found else 0.0


def _range_end(written: str | None) -> float | None:
    """The second number of a tempo printed as a range, ``63-76``; None for one number."""
    found = re.search(r"\d\s*[-\u2013]\s*(\d+(?:\.\d+)?)", written or "")
    return float(found[1]) if found else None


def clef_of(element: ElementTree.Element) -> Clef | None:
    """The clef that a ``clef`` element of MusicXML is; None for one that is not known."""
    sign = element.findtext("sign") or "G"
    line = int(element.findtext("line") or {"G": 2, "F": 4, "C": 3}.get(sign, 2))
    found = _CLEFS.get((sign, line))
    if found is Clef.TREBLE and element.findtext("clef-octave-change") == "-1":
        return Clef.TREBLE_8VB
    return found


def _height(element: ElementTree.Element) -> Pitch | None:
    """The note at whose height a rest is displayed; None where the file does not say."""
    step = element.findtext("rest/display-step")
    if step is None or step not in _STEPS:
        return None
    return Pitch(_STEPS.index(step), 0, _octave(element.findtext("rest/display-octave")))


def _pitch(element: ElementTree.Element) -> Pitch | None:
    pitch = element.find("pitch")
    if pitch is None:
        unpitched = element.find("unpitched")
        if unpitched is None:
            return None
        pitch = unpitched
        step = pitch.findtext("display-step") or "C"
        return Pitch(_STEPS.index(step), 0, _octave(pitch.findtext("display-octave")))
    step = pitch.findtext("step") or "C"
    alter = round(float(pitch.findtext("alter") or 0))
    return Pitch(
        _STEPS.index(step.upper()), max(min(alter, 2), -2), _octave(pitch.findtext("octave"))
    )


def _octave(written: str | None) -> int:
    lowest, highest = OCTAVES
    return max(min(int(written or 4), highest), lowest)


def _counts(
    mark: ElementTree.Element, whole: tuple[int, int], around: list[tuple[int, int]]
) -> tuple[int, int]:
    """How many notes a tuplet has, in the time of how many, when it opens inside others.

    The mark may say so. The note's own ``time-modification``, ``whole``, counts them all: what
    the ones around leave of it is this one's.
    """
    said = [mark.findtext(f"tuplet-{part}/tuplet-number") or "" for part in ("actual", "normal")]
    if all(each.isdigit() and int(each) for each in said):
        return int(said[0]), int(said[1])
    left = Fraction(*whole)
    for actual, normal in around:
        left /= Fraction(actual, normal)
    return (left.numerator, left.denominator) if around else whole


def _duration(
    element: ElementTree.Element, length: Fraction, tuplets: tuple[Tuplet, ...]
) -> Duration:
    """The notated duration: from the note type and dots, else from the length.

    The type and dots are what the note looks like; ``length`` (from ``<duration>``) is how long
    it lasts, and places everything after it. A file whose two disagree (a dotted sixteenth that
    lasts two sixteenths, from too coarse ``<divisions>``) gets a multiplier, so that the text
    lasts what the file says and the staves stay together.
    """
    plain = length
    for tuplet in tuplets:
        plain /= tuplet.ratio
    written = element.findtext("type")
    if written in _TYPES:
        shown = Duration(_TYPES[written], len(element.findall("dot")))
        if plain and shown.length != plain:
            return Duration(shown.log2, shown.dots, plain / shown.length)
        return shown
    return Duration.from_length(plain) or Duration(2, 0, plain * 4 if plain else Fraction(1))


def _over_the_bar(element: ElementTree.Element, position: Fraction) -> list[TextMark]:
    """The rehearsal marks and the segno or coda of a direction, which stand over a bar line.

    A rehearsal mark is in a square where the file does not say, as MusicXML has it.
    """
    below, over = element.get("placement") == "below", OverBar(position)
    marks = [
        replace(read_words(words, below, "square"), over_bar=over)
        for words in element.findall("direction-type/rehearsal")
        if (words.text or "").strip()
    ]
    return marks + [
        TextMark("", below, marks=(sign,), over_bar=over)
        for sign in ("segno", "coda")
        if element.find(f"direction-type/{sign}") is not None
    ]


_FINGERS = frozenset({"0", "1", "2", "3", "4", "5"})
_FINGER_CHANGE = re.compile(r"[0-5](?:[-~][0-5])+")
"""A change of finger on one key as one text, ``3-5``: a small tie between them is a ``~``."""


def _fingerings(element: ElementTree.Element) -> list[tuple[str, bool]]:
    """A note's fingerings, each with whether it is set below: a digit, or a change (``3-5``).

    MusicXML writes a change as a second ``fingering`` marked as a substitution of the first.
    """
    found: list[tuple[str, bool]] = []
    for mark in element.findall("notations/technical/fingering"):
        written = (mark.text or "").strip()
        if mark.get("substitution") == "yes" and found:
            before, below = found.pop()
            found.append((f"{before}-{written}", below))
        else:
            found.append((written, mark.get("placement") == "below"))
    return found


def _dynamics_of(element: ElementTree.Element, staff: int, state: _PartState) -> None:
    """Keep a direction's dynamics for the next note; one LilyPond has no command for as words."""
    above = element.get("placement") == "above"
    for group in element.iterfind("direction-type/dynamics"):
        _dynamics_in(group, staff, above, state)


def _dynamics_in(group: ElementTree.Element, staff: int, above: bool, state: _PartState) -> None:
    for mark in group:
        name = (mark.text or "").strip() if mark.tag == "other-dynamics" else mark.tag
        if name in DYNAMICS:
            state.pending_dynamic[staff] = name
            state.pending_spots[staff] = dynamic_spot(group, name)
            (state.dynamics_above.add if above else state.dynamics_above.discard)(staff)
        elif name.isalpha() and name != "n":  # ``ffz``; ``n`` is a silence, which prints nothing
            state.pending_texts.setdefault(staff, []).append(TextMark(name, not above))


def _finger_changes(element: ElementTree.Element) -> tuple[TextMark, ...]:
    """The changes of finger on a note's key, as the words of a fingering; any finger of a rest."""
    rest = element.find("rest") is not None
    return tuple(
        TextMark(written, below, fingering=True)
        for written, below in _fingerings(element)
        if _FINGER_CHANGE.fullmatch(written) or (rest and written in _FINGERS)
    )


def _tremolo(element: ElementTree.Element, duration: Duration) -> int:
    """The value a note is trembled in, from the strokes of its tremolo; else 0.

    A note of a two-note tremolo (``start`` and ``stop``) lasts as long as its type says, which
    is what all the repeats of it come to.
    """
    mark = element.find("notations/ornaments/tremolo")
    if mark is None or mark.get("type", "single") not in ("single", "start", "stop"):
        return 0
    strokes = (mark.text or "").strip()
    return duration.tremolo_value(int(strokes)) if strokes in ("1", "2", "3", "4") else 0


def _slurred_graces(events: list[Event]) -> list[Event]:
    r"""The events, a grace note slurred to the note after it written as the grace note's own.

    A slur that begins at the first grace note of a group and ends at the next played note is
    what ``\appoggiatura`` and ``\acciaccatura`` draw (a slash makes it the latter): it is
    kept as the grace note's, with no slur of its own, so that the notes are written as those
    commands and not as ``\grace`` with a slur. LilyPond draws no slur of the command's own when
    the grace note begins another, longer one: both are then written.
    """
    made = list(events)
    for index, event in enumerate(made):
        if not event.grace or event.slur_starts != 1 or (index and made[index - 1].grace):
            continue
        after = next((k for k in range(index + 1, len(made)) if not made[k].grace), None)
        if after is None or not made[after].slur_ends:
            continue
        made[index] = replace(event, slur_starts=event.slur_starts - 1, grace_slur=True)
        made[after] = replace(made[after], slur_ends=made[after].slur_ends - 1)
    return made


def _tremolo_pair(element: ElementTree.Element, trembled: int) -> int:
    """1 for the first and 2 for the second note of a two-note tremolo, else 0."""
    mark = element.find("notations/ornaments/tremolo")
    kind = mark.get("type", "single") if mark is not None else "single"
    return {"start": 1, "stop": 2}.get(kind, 0) if trembled else 0


def _slur_ends(slurs: Iterable[ElementTree.Element]) -> set[tuple[str, str]]:
    """The slurs that start and stop at a note, each by its type and its number, else 1."""
    return {_slur_end(slur) for slur in slurs}


def _tie_up(element: ElementTree.Element) -> bool | None:
    """Whether the tie from a note is printed over it; None where nothing says it."""
    side = _curves_side(element.findall("notations/tied"))
    return side > 0 if side else None


def _curves_side(slurs: Iterable[ElementTree.Element]) -> int:
    """The side of their notes the curves that start at one are on: 1 over them, -1 under them.

    It is 0 where nothing says it, or where two of them differ.
    """
    said = {
        _CURVE_SIDES.get(slur.get("placement") or slur.get("orientation") or "", 0)
        for slur in slurs
        if slur.get("type") == "start"
    }
    return said.pop() if len(said) == 1 else 0


_CURVE_SIDES = {"above": 1, "over": 1, "below": -1, "under": -1}


def _slur_end(slur: ElementTree.Element) -> tuple[str, str]:
    return slur.get("type", ""), slur.get("number") or "1"


def _articulations(element: ElementTree.Element) -> list[tuple[str, str]]:
    """The marks of a note, each with the side it is said to be printed on, if any."""
    return [(name, xml_names.side_of(mark)) for name, mark in _named_marks(element)]


def _named_marks(element: ElementTree.Element) -> list[tuple[str, ElementTree.Element]]:
    """The marks of a note by their names, each with the element that says it."""
    found = [
        (_ARTICULATIONS[mark.tag], mark)
        for mark in element.findall("notations/articulations/*")
        if mark.tag in _ARTICULATIONS
    ]
    for path, name in _NOTATIONS.items():
        if (mark := element.find(path)) is not None:
            found.append((name, mark))
    for mark in element.findall("notations/ornaments/other-ornament"):
        name = (mark.text or "").strip()
        if name in ARTICULATIONS:
            found.append((name, mark))
    return found


def _printed_marks(element: ElementTree.Element) -> list[PrintedMark]:
    """Where the marks and the fingerings of a note are printed, those that say it."""
    marks = [(f"Script.{name}", mark) for name, mark in _named_marks(element)]
    for mark in element.findall("notations/technical/fingering"):
        marks.append((f"Fingering.{(mark.text or '').strip()}", mark))
    return [found for kind, mark in marks if (found := printed_mark(mark, kind)) is not None]
