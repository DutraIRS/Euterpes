"""The words of a scanned page: its title block, its instruction, the words between its staves.

homr reads the notes and marks of a picture, not its words, so a picture's title, composer, the
word over its first bar (``Allegretto``) and the words at its notes (``dolce``, ``cresc.``) would
be lost. A text reader that runs here, with models that come with the program, finds them. This
module sorts what it read: which line is the title, the subtitle, the composer, the instruction,
which are words at the notes and at which note; and writes them into the MusicXML homr made,
where the importer already looks for them.

It knows nothing of the reader or of homr: it is given the lines read, as boxes in the picture's
pixels, the staves and where homr saw each note.
"""

from __future__ import annotations

import math
import re
from collections.abc import Callable, Collection, Iterator, Sequence
from dataclasses import dataclass, field, replace
from itertools import pairwise
from xml.etree import ElementTree

from euterpes.core.importers.musicxml import UNNUMBERED
from euterpes.core.lilypond.mark_reader import DYNAMICS
from euterpes.core.lilypond.note_edits import TEMPO_WORDS
from euterpes.core.reading.words import PLAYER

MIN_SCORE = 0.8
"""The least confidence of the reader that a line is kept."""


@dataclass(frozen=True, slots=True)
class Line:
    """One line of words found in a picture, in its pixels."""

    text: str
    left: float
    top: float
    right: float
    bottom: float
    score: float = 1.0
    corners: tuple[tuple[float, float], ...] | None = field(default=None, compare=False)
    """The four corners of the line as the reader found it, where it is not upright: a word
    set along a beam stands in a slanted box, and its upright box covers what stands beside it."""
    leaning: bool = field(default=False, compare=False)
    """Whether the digit's ink leans, as an italic figure does: a triplet's 3 may be this one."""
    places: tuple[tuple[float, float], ...] = field(default=(), compare=False)
    """From where to where along the page each letter stands, the spaces left out; none where
    the reader does not say."""
    ties: tuple[float, ...] = field(default=(), compare=False)
    """Where along the page the middle of each small tie under its letters is."""

    @property
    def middle(self) -> tuple[float, float]:
        """Its middle, across the page and down it."""
        return self.centre, (self.top + self.bottom) / 2

    @property
    def height(self) -> float:
        """How tall the line is."""
        return self.bottom - self.top

    @property
    def centre(self) -> float:
        """Where its middle is, across the page."""
        return (self.left + self.right) / 2


@dataclass(frozen=True, slots=True)
class Header:
    """What a page says above its first staff; empty where it says nothing."""

    title: str = ""
    subtitle: str = ""
    composer: str = ""
    opus: str = ""
    instruction: str = ""
    arranger: str = ""
    dedication: str = ""
    """A line over the title, where LilyPond prints a dedication."""
    poet: str = ""

    def __bool__(self) -> bool:
        return any(
            (
                self.dedication,
                self.title,
                self.subtitle,
                self.composer,
                self.opus,
                self.instruction,
                self.arranger,
                self.poet,
            )
        )


_ARRANGER = re.compile(r"^(arr\.?|arreglo|arranged|arrangement|bearb|transcri|setting)", re.I)
"""A line that names who arranged the music."""
_OPUS = re.compile(r"^(op\.?|opus|bwv|k\.?v?\.?|hwv|d\.?|sz\.?|no\.?|n\.)\s*\d", re.IGNORECASE)
"""A catalogue number: ``Op. 9 N. 2``, ``BWV 510``."""
_PARTICLE = re.compile(r"al|da|de|del|della|den|der|des|di|do|dos|du|e|la|le|van|von|y|zu")
"""A word of a name that begins with no capital."""
_OF_A_TEMPO = re.compile(
    r"tempo|larghetto|lento|andantino|vivo|prestissimo|maestoso|marziale|funebre|cantabile"
    r"|grazioso|sostenuto|tranquillo|animato|agitato|espressivo|dolce|scherzando|giusto|rubato"
    r"|con|molto|poco|assai|quasi|non|troppo|mosso"
    r"|slow|slowly|moderate|moderately|fast|quick|quickly|lively|brightly|gently|smoothly|freely"
    r"|tenderly|expressively|with|time"
    r"|langsam|mäßig|massig|schnell|bewegt|lebhaft|ruhig|sehr|nicht|zeitmaß|im"
    r"|lent|lentement|modéré|vif|animé|mouvement|très|" + "|".join(TEMPO_WORDS),
    re.IGNORECASE,
)
"""Words that say how the music goes, in the languages it is printed in: no name has one."""
_METRONOME = re.compile(
    r"\s*\(?\s*(?:M\.\s*M\.\s*)?\S?\s*=\s*\d+(?:\s*(?:[–-]|to)\s*\d+)?\s*\.?\s*\)?\s*$"
)
"""What is left of a metronome mark once its note, which the reader cannot read, is gone:
``( = 140)``, ``d= 63–76``, ``(M. M. d = 60 to 108.)``."""


def merged(lines: list[Line]) -> list[Line]:
    """The lines with those split along one row joined: a title the reader cut in two."""
    out: list[Line] = []
    for line in sorted(lines, key=lambda each: (each.top, each.left)):
        for index, before in enumerate(out):
            overlap = min(before.bottom, line.bottom) - max(before.top, line.top)
            smaller = min(before.height, line.height)
            # The rows are sorted by height, so a line may stand left or right of the one before.
            gap = max(line.left - before.right, before.left - line.right)
            if (
                overlap > 0.5 * smaller
                and gap < 0.8 * smaller
                and not _is_a_fingers(line, before)
                and not _is_a_fingers(before, line)
            ):
                first, second = (before, line) if before.left <= line.left else (line, before)
                out[index] = Line(
                    f"{first.text} {second.text}",
                    min(before.left, line.left),
                    min(before.top, line.top),
                    max(before.right, line.right),
                    max(before.bottom, line.bottom),
                    min(before.score, line.score),
                )
                break
        else:
            out.append(line)
    return out


def _is_a_fingers(line: Line, words: Line) -> bool:
    """Whether a line is a number much smaller than the words beside it, as over a note."""
    return line.text.strip().isdigit() and line.height < 0.7 * words.height


def header_of(lines: list[Line], width: float, staff_top: float) -> Header:
    """Sort the lines standing above the first staff into a title, a subtitle and the rest.

    Args:
        lines: Everything the reader found on the page.
        width: The page's width in pixels.
        staff_top: Where the first staff begins, down the page.

    The title is the tallest line near the middle, the one nearest it if two are as tall; a page
    with none there, only a tempo word over its staff, has no title. A line right of the middle
    under the title is the composer, the catalogue number beside it. The block of lines from
    the left nearest above the staff is the instruction: a tempo word, or a paragraph of
    advice, whose lines are no title however wide. A name at the left, level with the
    composer's, is the poet's. One centred under the title is the subtitle. A line that is none
    of these is left out.
    """
    above = [
        line
        for line in merged([each for each in lines if each.score >= MIN_SCORE])
        if line.bottom <= staff_top + 0.2 * line.height
        and re.search(r"[^\W\d_]{2}", line.text)  # two letters in a row: not a number or a mark
        and not _DYNAMICS.fullmatch(line.text)
    ]
    paragraph = _paragraph_columns(above, width)
    above = [line for line in above if line not in paragraph]  # none of them is a title
    prose = [  # a short line alone may be a title at the left; a paragraph's lines are none
        line
        for block in _instruction_blocks(above, width, staff_top)
        if len(block) > 1 or block[0].right - block[0].left >= 0.5 * width
        for line in block
    ]
    centred = [
        line for line in above if line not in prose and abs(line.centre - width / 2) < 0.25 * width
    ]
    title = max(
        centred,
        key=lambda each: (round(each.height / (0.0027 * width)), -abs(each.centre - width / 2)),
        default=None,
    )
    dedication = ""
    if title is None:
        below = above
        name = ""
    else:
        over = [
            line.text.strip()
            for line in centred
            if line.bottom <= title.top + 0.2 * line.height
            and abs(line.centre - width / 2) < 0.12 * width
        ]
        dedication = over[-1] if over else ""
        translations = _beside(title, above)
        name = " / ".join(_TRIMMED.sub("", each.text) for each in [title, *translations])
        below = [
            line
            for line in above
            if line.top > title.top and line is not title and line not in translations
        ]
    columns = paragraph or _two_columns(below, width)
    below = [line for line in below if line not in columns]
    poet = _poet(below, width)
    paragraphs = _instruction_blocks(below, width, staff_top)
    below = [line for line in below if not any(line in block for block in paragraphs)]
    paragraphs = [[line for line in block if line is not poet] for block in paragraphs]
    instruction = "\n".join(
        filter(None, (_METRONOME.sub("", _run_on(block)).strip() for block in paragraphs))
    )
    composer = opus = subtitle = arranger = ""
    for line in below:
        right_aligned = line.centre > 0.6 * width
        if _OPUS.match(line.text.strip()):
            opus = opus or line.text.strip()
        elif _ARRANGER.match(line.text.strip()):
            arranger = arranger or line.text.strip()
        elif right_aligned and not composer:
            composer, catalogue = _composer_and_opus(line.text.strip())
            opus = opus or catalogue
        elif abs(line.centre - width / 2) < 0.12 * width and not subtitle:
            subtitle = line.text.strip()
    if columns:
        left = [each.text.strip() for each in columns if each.centre < width / 2]
        right = [each.text.strip() for each in columns if each.centre >= width / 2]
        instruction = "\n".join(filter(None, (*left, *right, instruction)))
    said = poet.text.strip() if poet else ""
    return Header(name, subtitle, composer.strip(), opus, instruction, arranger, dedication, said)


def _poet(lines: Sequence[Line], width: float) -> Line | None:
    """The name of who wrote the words: at the left, level with the composer's at the right."""
    return next(
        (
            line
            for line in lines
            if line.left < 0.4 * width
            and not _credit(line.text)
            and _is_a_name(line.text)
            and any(
                _same_row(line, other) and other.centre > 0.6 * width and not _credit(other.text)
                for other in lines
                if other is not line
            )
        ),
        None,
    )


def _is_a_name(text: str) -> bool:
    """Whether a line is somebody's name, with the years they lived or not, and no tempo's."""
    words = re.sub(r"\(.*?\)|[.,]", " ", text).split()
    return (
        len(words) > 1
        and all(word[0].isupper() or _PARTICLE.fullmatch(word) for word in words)
        and not any(_OF_A_TEMPO.fullmatch(word) for word in words)
    )


def without_poet(header: Header) -> Header:
    """A header of music that nobody sings: it has no poet, and what was read as one instructs."""
    said = filter(None, (header.poet, header.instruction))
    return replace(header, poet="", instruction="\n".join(said))


def without_tempo_words(header: Header, marks: Sequence[Line]) -> Header:
    """A header without the words that stand in a metronome mark, written with its tempo.

    The header is read apart from the page's other lines, and reads ``Allegro`` there too.
    """
    said = {re.split(r"[(\[♩♪𝅗𝅘]", mark.text)[0].strip() for mark in marks} - {""}
    kept = [row for row in header.instruction.split("\n") if row.strip(" ([") not in said]
    return replace(header, instruction="\n".join(kept))


_TRIMMED = re.compile(r"^[\s.,:;|]+|\s+$")
"""What the reader takes in from a rule beside a title: a dot, a bar, a space."""
_COMPOSER_OPUS = re.compile(r"^(.*?)([\s.,]*\b((?:op\.?|opus)\s*\d.*))?$", re.IGNORECASE)
"""A composer's name with the catalogue number after it: ``Franz Wohlfahrt.Op.45, Book I.``"""


def _composer_and_opus(text: str) -> tuple[str, str]:
    found = _COMPOSER_OPUS.match(text)
    if found is None or not found.group(3):
        return text, ""
    return found.group(1).rstrip(" .,"), found.group(3)


def _same_row(one: Line, other: Line) -> bool:
    overlap = min(one.bottom, other.bottom) - max(one.top, other.top)
    return overlap > 0.5 * min(one.height, other.height)


def _beside(title: Line, lines: list[Line]) -> list[Line]:
    """The lines in the title's row and of its size: the title in another language.

    A book printed for two countries sets its title twice, side by side, a rule between them:
    ``Etuden. | Studies.``
    """
    return sorted(
        (
            line
            for line in lines
            if line is not title
            and _same_row(line, title)
            and abs(line.height - title.height) <= 0.2 * title.height
        ),
        key=lambda line: line.left,
    )


_PARAGRAPH_ROWS = 3
"""The rows of two columns that are a paragraph however the lines look: a title and its
subtitle in two languages are two rows, and no paragraph."""


def _paragraph_columns(lines: list[Line], width: float) -> list[Line]:
    """The lines of a paragraph in two columns, found before any title is: its lines are none.

    The lines set larger than the rest, a title row or a tempo word, are left out of it.
    """
    found = _two_columns(lines, width, rows=_PARAGRAPH_ROWS)
    if not found:
        return []
    usual = sorted(line.height for line in found)[len(found) // 2]
    return [line for line in found if line.height <= 1.25 * usual]


def _two_columns(lines: list[Line], width: float, rows: int = 2) -> list[Line]:
    """The lines of a text set in two columns, one language in each, top to bottom.

    ``rows`` rows or more, each with a line on either side of the middle, are such a text: the
    instruction to the player, as a book for two countries prints it. A lone line, such as the
    composer's name at the right, is none of it.
    """
    paired: list[Line] = []
    for line in lines:
        partner = any(
            _same_row(line, other) and (other.centre < width / 2) != (line.centre < width / 2)
            for other in lines
            if other is not line
        )
        if partner:
            paired.append(line)
    found = {round(line.top) for line in paired if line.centre < width / 2}
    return sorted(paired, key=lambda line: line.top) if len(found) >= rows else []


def write_header(header: Header, musicxml: ElementTree.Element) -> None:
    """Put the header's words into a MusicXML score, over what homr wrote.

    The title fills ``work-title`` when it is empty; the names and the catalogue number go
    to ``identification``, the subtitle to a credit of its own; the instruction is words above
    the first note of the first part. A word the score has already is left as it is.
    """
    if header.title:
        _title(musicxml, header.title)
    if header.composer or header.opus or header.arranger or header.poet:
        _identification(musicxml, header)
    if musicxml.find("credit") is None:
        for kind, text in (("subtitle", header.subtitle), ("dedication", header.dedication)):
            if text:
                _typed_credit(musicxml, kind, text)
    if header.instruction:
        _words_before_the_first_note(musicxml, header.instruction)


def _typed_credit(musicxml: ElementTree.Element, kind: str, text: str) -> None:
    credit = ElementTree.Element("credit", page="1")
    ElementTree.SubElement(credit, "credit-type").text = kind
    ElementTree.SubElement(credit, "credit-words").text = text
    index = max(
        (i + 1 for i, child in enumerate(musicxml) if child.tag in ("work", "identification")),
        default=0,
    )
    musicxml.insert(index, credit)


MARGIN = 0.08
"""How much of a page's height, at its head and at its foot, a page number stands in."""
_PAGE_NUMBER = re.compile(r"^[-–—\[( ]*\d{1,4}[-–—\]) .]*$")


def numbered(lines: list[Line], height: float) -> bool:
    """Whether a page carries a number at its head or its foot."""
    return any(
        _PAGE_NUMBER.match(line.text.strip())
        and not MARGIN <= (line.top + line.bottom) / 2 / height <= 1 - MARGIN
        for line in lines
    )


def write_unnumbered(musicxml: ElementTree.Element) -> None:
    """Say in a MusicXML score that its first page carries no number."""
    identification = musicxml.find("identification")
    if identification is None:
        identification = ElementTree.Element("identification")
        musicxml.insert(1 if musicxml.find("work") is not None else 0, identification)
    miscellaneous = identification.find("miscellaneous")
    if miscellaneous is None:
        miscellaneous = ElementTree.SubElement(identification, "miscellaneous")
    ElementTree.SubElement(miscellaneous, "miscellaneous-field", name=UNNUMBERED).text = "yes"


def _title(musicxml: ElementTree.Element, text: str) -> None:
    work = musicxml.find("work")
    if work is None:
        work = ElementTree.Element("work")
        musicxml.insert(0, work)
    title = work.find("work-title")
    if title is None:
        title = ElementTree.SubElement(work, "work-title")
    if not (title.text or "").strip():
        title.text = text


def _identification(musicxml: ElementTree.Element, header: Header) -> None:
    identification = musicxml.find("identification")
    if identification is None:
        identification = ElementTree.Element("identification")
        musicxml.insert(1 if musicxml.find("work") is not None else 0, identification)
    names = {"composer": header.composer, "poet": header.poet, "arranger": header.arranger}
    for kind, name in names.items():
        if name and identification.find(f"creator[@type='{kind}']") is None:
            ElementTree.SubElement(identification, "creator", type=kind).text = name
    if header.opus:
        ElementTree.SubElement(
            ElementTree.SubElement(identification, "miscellaneous"),
            "miscellaneous-field",
            name="opus",
        ).text = header.opus


def _words_before_the_first_note(musicxml: ElementTree.Element, text: str) -> None:
    part = musicxml.find("part")
    measure = part.find("measure") if part is not None else None
    if measure is None:
        return
    direction = ElementTree.Element("direction", placement="above")
    ElementTree.SubElement(ElementTree.SubElement(direction, "direction-type"), "words").text = text
    index = 0
    for position, child in enumerate(measure):
        if child.tag == "note":
            index = position
            break
        index = position + 1
    measure.insert(index, direction)


_LATIN = re.compile(r"[\sA-Za-zÀ-ɏ0-9.,:;!?'’()\[\]\-–—=/&]*")
"""What words over music are written in: not a sign the reader took for a character (崇)."""
PEDAL = re.compile(r"^[A-Z%&]e[doO]{1,2}\.?$")
"""The pedal sign as the reader reads it: ``Ped.``, ``Red.``, ``Seo.``, ``Sedo.``."""
_OTTAVA = re.compile(r"^(8|15|22)\s*(va|vb|ma|mb|ba)\b", re.IGNORECASE)
"""An octave sign, ``8va``: a line over the notes, not words."""
_SYLLABLES = re.compile(r"\w\s*-\s+\w|\w\s+-\s*\w")
"""Syllables joined by hyphens: a line of lyrics."""
_FOOTER = re.compile(
    r"copyright|©|creative commons|public domain|mutopia|www\.|https?:|typeset|engraved|lilypond",
    re.IGNORECASE,
)
"""What a page's footer says."""

AT_ITS_NOTE = 1.5
"""How far from the start of a word the note it is written at begins at most, in staff heights."""
NEAR = 2.0
"""How far from its staff, in the staff's heights, a line is still taken as its words."""


@dataclass(frozen=True, slots=True)
class Staff:
    """Where a staff stands on the page, in the same pixels as the lines read."""

    left: float
    top: float
    right: float
    bottom: float

    @property
    def height(self) -> float:
        """From its top line to its bottom line."""
        return self.bottom - self.top


Box = tuple[float, float, float, float]
"""The left, the top, the right and the bottom of what is on a page."""
Whose = Callable[[Box], Sequence[list[Staff]]]
"""What tells, of what is in a box on a page, the lines of music that it may belong to: all of
them, those left empty that it does not belong to."""


def distance(line: Line, staff: Staff) -> float:
    """How far a line stands above or below a staff; 0 when it is across it."""
    middle = (line.top + line.bottom) / 2
    return max(staff.top - middle, middle - staff.bottom, 0.0)


def in_words(place: tuple[float, float], words: Sequence[Line]) -> bool:
    """Whether a place on the page is in one of its lines of words."""
    import cv2
    import numpy

    x, y = place
    for word in words:
        if word.corners:
            polygon = numpy.array(word.corners, numpy.float32)
            if cv2.pointPolygonTest(polygon, (x, y), False) >= 0:
                return True
        elif word.left <= x <= word.right and word.top <= y <= word.bottom:
            return True
    return False


def _nearest_staff(line: Line, staves: list[Staff]) -> Staff:
    """The staff a line stands nearest to, above or below."""
    return min(staves, key=lambda staff: distance(line, staff))


_NAMES = "|".join(sorted(DYNAMICS, key=len, reverse=True))
_DYNAMIC = re.compile(rf"\W*({_NAMES})[\W\d]*")
"""A dynamic as it is read, with what stands beside it: a digit, a stop, a hairpin's tip."""
_DYNAMICS = re.compile(rf"\W*(?:{_NAMES})(?:[\W\d]+(?:{_NAMES}))*[\W\d]*")
"""One or more of them, read as one line."""


def dynamic_of(text: str) -> str | None:
    """The dynamic a text says and nothing else; None where it says no dynamic."""
    said = _DYNAMIC.fullmatch(text.strip())
    return said[1] if said else None


def is_words(text: str) -> bool:
    """Whether a line read is words, not a number, a dynamic, a sign or a verse."""
    return (
        re.search(r"[^\W\d_]{2}", text) is not None  # two letters in a row: not a number or a mark
        and _LATIN.fullmatch(text) is not None
        and not PEDAL.match(text)
        and not _OTTAVA.match(text)
        and not _DYNAMICS.fullmatch(text)  # each is written as what it is
        and not _SYLLABLES.search(text)
        and not _FOOTER.search(text)
    )


def expression_words(
    lines: list[Line], staves: list[Staff], first_page: bool, heads: Sequence[Head] = ()
) -> list[Line]:
    """The words written over, under or between the staves: ``dolce``, ``cresc.``, ``poco rit.``.

    Args:
        lines: Everything the reader found on the page.
        staves: The page's staves.
        first_page: Whether it is the first page, whose header :func:`header_of` reads.
        heads: The heads of the pieces beginning on the page (:func:`piece_heads`), whose
            lines are no words at the notes.

    Left out: lines the reader doubts, numbers (fingering, bar numbers), dynamics (written by
    themselves), the pedal and octave signs, what is not in the Latin alphabet (a sign the reader
    took for a character), lyrics, an instrument's name left of its staff, a page's head and foot,
    and what stands far from every staff. What is left of a metronome mark once its note is gone
    is dropped from the words, as the dash that draws them on. Which of two players at one piano a
    page is for stands in its middle, however far over the music: it goes to the first note.
    """
    if not staves:
        return []
    top = min(staff.top for staff in staves)
    right = max(staff.right for staff in staves)  # a staff traced short still reaches as far
    kept: list[Line] = []
    words = [each for each in lines if each.score >= MIN_SCORE and is_words(each.text.strip())]
    blocks = _footnote_blocks(words, staves) + [list(head.found) for head in heads]
    footer = footer_top(lines, staves)
    # Sorted out before they are joined: two pedal signs are no word.
    for line in _columns(merged(words), staves, blocks):
        text = _METRONOME.sub("", line.text.strip().rstrip(" -–—_")).strip()
        staff = _nearest_staff(line, staves)
        if PLAYER.fullmatch(text) and not first_page and line.bottom < top:
            kept.append(replace(line, text=text, left=staff.left))
            continue
        if (
            all(is_words(row) for row in text.split("\n"))  # a column, line by line
            and staff.left < line.centre  # left of it stands an instrument's name
            and line.left < right
            and distance(line, staff) <= NEAR * staff.height
            and not (first_page and (line.top + line.bottom) / 2 <= top)
            and not _is_a_running_head(line, staves)
            and line.bottom + (line.bottom - line.top) < footer
            and not any(_in_block(line, block) for block in blocks)
        ):
            kept.append(replace(line, text=text))
    return [line for line in kept if not _in_a_row_of_lyrics(line, kept)]


def _is_a_running_head(line: Line, staves: Sequence[Staff]) -> bool:
    """Whether a line is the page's title: in the middle, well over its first staff."""
    first = min(staves, key=lambda staff: staff.top)
    middle = (min(staff.left for staff in staves) + max(staff.right for staff in staves)) / 2
    return first.top - line.bottom > first.height and abs(line.centre - middle) < first.height / 2


def footer_top(lines: list[Line], staves: list[Staff]) -> float:
    """Where the page's footer begins: at its first line known by its words, under the staves.

    The line just over it is the footer's too, whatever the reader made of its words.
    """
    last = max(staff.bottom for staff in staves)
    return min(
        (line.top for line in lines if line.top >= last and _FOOTER.search(line.text)),
        default=math.inf,
    )


def _columns(lines: list[Line], staves: list[Staff], blocks: list[list[Line]]) -> list[Line]:
    """The lines, with those stacked in a narrow column joined into one of several lines.

    A note to the player stands in a corner over a bar in a few short lines, one under the
    other from one left edge: ``As soon as Ex. 1 is mastered, go on to Ex. 2 without
    stopping on this note``. It is one mark at that note, in as many lines as it was set;
    a word at a note is a line of its own. A line of a block, a footnote or a piece's head,
    is no part of a column.
    """

    def short(line: Line) -> bool:
        staff = _nearest_staff(line, staves)
        return line.right - line.left < FOOTNOTE_WIDTH * (staff.right - staff.left)

    narrow = [
        line
        for line in lines
        if short(line) and not any(_in_block(line, block) for block in blocks)
    ]
    out = [line for line in lines if line not in narrow]
    for block in _grouped(narrow):
        if len(block) == 1 or not _is_a_column(block):
            out += block
            continue
        out.append(
            Line(
                "\n".join(each.text.strip() for each in block),
                min(each.left for each in block),
                min(each.top for each in block),
                max(each.right for each in block),
                max(each.bottom for each in block),
                min(each.score for each in block),
            )
        )
    return out


def _is_a_column(block: Sequence[Line]) -> bool:
    """Whether lines one under the other have one left edge, or one middle."""
    lefts, middles = [line.left for line in block], [line.centre for line in block]
    return min(max(lefts) - min(lefts), max(middles) - min(middles)) <= block[0].height


FOOTNOTE_WIDTH = 0.4
"""How wide, in the staff's width, the widest line of a block under the music must be for the
block to be a footnote: a sentence, where an expression word is a word or two."""
LINE_GAP = 0.8
"""How far apart, in a line's height, two lines of one block may stand."""
BLOCK_EDGE = 2.0
"""How far, in a line's height, a line may start from its block's left edge: an indent."""


def footnotes(lines: list[Line], staves: list[Staff]) -> list[str]:
    """The sentences printed under the music of a page, its footnotes, each block one text.

    A footnote is a block of lines of words under the last staff, beginning within
    :data:`NEAR` of its heights, its lines one under the other from one left edge, the widest
    reaching over :data:`FOOTNOTE_WIDTH` of the staff's width. A page's footer, the copyright
    and the plate number in the bottom margin, stands farther down and is no footnote. The
    lines of a block run on into one text, a word broken at a line's end made whole.
    """
    words = [each for each in lines if each.score >= MIN_SCORE and is_words(each.text.strip())]
    return [_run_on(block) for block in _footnote_blocks(words, staves)]


def _footnote_blocks(words: list[Line], staves: list[Staff]) -> list[list[Line]]:
    """The blocks of lines under the last staff that are footnotes, top first."""
    if not staves:
        return []
    last = max(staves, key=lambda staff: staff.bottom)
    below = merged([line for line in words if line.top >= last.bottom])
    return [
        block
        for block in _blocks(below, last.right - last.left)
        if block[0].top - last.bottom <= NEAR * last.height
    ]


@dataclass(frozen=True, slots=True)
class Head:
    """The head of a piece that begins in the middle of a page: what stands over its first line.

    Attributes:
        line: Which of the page's lines of music, from 0, is the piece's first.
        title: Its title, a short line centred over its words or over the music; empty when
            the piece has none.
        paragraphs: Its instruction, each block of lines run on into one text.
        found: The lines the head is read from, as found on the page.
    """

    line: int
    title: str
    paragraphs: tuple[str, ...]
    found: tuple[Line, ...] = field(default=(), compare=False)


_NUMBERED = re.compile(r"^(n[oº°]?\.?|no\.?|nr\.?|exercise|étude|etude|study)\s*\d+\.?$", re.I)
"""A title that is a number: ``N. 2.``, ``Nº 12``, ``Exercise 3``."""
TITLE_GAP = 2.0
"""How far above its paragraphs a piece's title stands at the most, in the title's height."""
CENTRED = 0.15
"""How far from the staff's middle, in the staff's width, a line is still centred on it."""


def piece_heads(lines: list[Line], systems: list[list[Staff]]) -> list[Head]:
    """The pieces that begin between two lines of music on a page, each with its head.

    A method book ends one exercise and begins the next in the middle of a page: between the
    last staff of one line and the first of the next stand the new piece's title, a short line
    centred on the staff, and its instruction, a block of lines as wide as a footnote
    (:data:`FOOTNOTE_WIDTH`), which the lines that follow belong to. A title alone, with no
    instruction under it, is one when it is a number (``N. 2.``). The words at the notes of a
    line stand near a staff and are no block.

    Args:
        lines: Everything the reader found on the page.
        systems: The page's lines of music, top first, each its staves.
    """
    heads = []
    sure = [  # a fingering in the same row is no part of a title
        each for each in lines if each.score >= MIN_SCORE and re.search(r"[^\W\d_]", each.text)
    ]
    for number, (above, below) in enumerate(pairwise(systems), start=1):
        if not above or not below:
            continue
        floor = max(staff.bottom for staff in above)
        ceiling = min(staff.top for staff in below)
        staff = min(below, key=lambda each: each.top)
        middle = (staff.left + staff.right) / 2
        between = merged(
            [each for each in sure if floor <= (each.top + each.bottom) / 2 <= ceiling]
        )
        blocks = _blocks(
            [each for each in between if is_words(each.text.strip())], staff.right - staff.left
        )
        titles = [
            each
            for each in between
            if abs(each.centre - middle) < CENTRED * (staff.right - staff.left)
            and each.right - each.left < FOOTNOTE_WIDTH * (staff.right - staff.left)
            and not any(_in_block(each, block) for block in blocks)
        ]
        title = None
        if blocks:
            first = blocks[0][0]
            title = max(
                (
                    each
                    for each in titles
                    if each.bottom <= first.top + 0.5 * each.height
                    and first.top - each.bottom <= TITLE_GAP * each.height
                ),
                key=lambda each: each.bottom,
                default=None,
            )
        elif titles:
            title = next((each for each in titles if _NUMBERED.match(each.text.strip())), None)
        if blocks or title is not None:
            found = ([title] if title is not None else []) + [each for b in blocks for each in b]
            heads.append(
                Head(
                    number,
                    _TRIMMED.sub("", title.text) if title is not None else "",
                    tuple(_run_on(block) for block in blocks),
                    tuple(found),
                )
            )
    return heads


def _blocks(words: list[Line], staff_width: float) -> list[list[Line]]:
    """The blocks of lines of words, top first, whose widest line is as wide as a footnote."""
    return [
        block
        for block in _grouped(words)
        if max(each.right - each.left for each in block) >= FOOTNOTE_WIDTH * staff_width
    ]


def _grouped(words: list[Line]) -> list[list[Line]]:
    """The lines of words in blocks, top first: each line just under the last, from its edge."""
    blocks: list[list[Line]] = []
    for line in sorted(words, key=lambda each: (each.top, each.left)):
        if blocks and _follows(line, blocks[-1]):
            blocks[-1].append(line)
        else:
            blocks.append([line])
    return blocks


def _credit(text: str) -> bool:
    """Whether a line names who arranged the music or its catalogue number: no paragraph's."""
    return _ARRANGER.match(text.strip()) is not None or _OPUS.match(text.strip()) is not None


def _instruction_blocks(lines: list[Line], width: float, staff_top: float) -> list[list[Line]]:
    """The instruction over the first staff: the blocks of lines from the left above it.

    A method book sets paragraphs of several lines over the music, each from its own first
    line, from the page's left margin; a tempo word is a block of one, and may stand in from
    it. The last block ends within four of its lines' heights of the staff, or there is none.
    A credit, the arranger's name or a catalogue number, is no line of it, though it stands
    just over the tempo word at the left; a subtitle set left of the middle is none either.
    """
    blocks = _grouped(
        [line for line in lines if line.left < 0.4 * width and not _credit(line.text)]
    )
    if not blocks or blocks[-1][-1].bottom <= staff_top - 4 * blocks[-1][-1].height:
        return []
    margin = [block for block in blocks[:-1] if min(line.left for line in block) < 0.25 * width]
    return [*margin, blocks[-1]]


def _follows(line: Line, block: list[Line]) -> bool:
    """Whether a line is the next of a block: just under its last, from the block's edge."""
    edge = min(each.left for each in block)
    return (
        line.top - block[-1].bottom < LINE_GAP * line.height
        and abs(line.left - edge) <= BLOCK_EDGE * line.height
    )


def _in_block(line: Line, block: list[Line]) -> bool:
    """Whether a line stands within a block's rows."""
    middle = (line.top + line.bottom) / 2
    return block[0].top <= middle <= block[-1].bottom


def _run_on(block: list[Line]) -> str:
    """The lines of a block as one text, a word broken at a line's end made whole."""
    text = ""
    for line in block:
        piece = line.text.strip()
        if text.endswith("-") and piece[:1].islower():
            text = text[:-1] + piece
        else:
            text = f"{text} {piece}".strip()
    return text


def write_footnotes(texts: list[str], musicxml: ElementTree.Element, page: int = 1) -> None:
    """Write a page's footnotes into a MusicXML score, each a credit of its own type.

    They come after the credits the score has, before its parts: words to set under the music.
    """
    at = after_the_head(musicxml)
    for text in texts:
        credit = ElementTree.Element("credit", page=str(page))
        ElementTree.SubElement(credit, "credit-type").text = "footnote"
        ElementTree.SubElement(credit, "credit-words").text = text
        musicxml.insert(at, credit)
        at += 1


HEAD_TAGS = frozenset(
    {"work", "movement-number", "movement-title", "identification", "defaults", "credit"}
)
"""What a partwise score holds before its parts, in order, up to and with its credits."""


def after_the_head(musicxml: ElementTree.Element) -> int:
    """Where a credit goes in a partwise score: after its head and the credits it has."""
    return max((i + 1 for i, child in enumerate(musicxml) if child.tag in HEAD_TAGS), default=0)


def _in_a_row_of_lyrics(line: Line, lines: list[Line]) -> bool:
    """Whether the line stands in a row of four or more: a verse sung under the notes."""
    row = [
        other
        for other in lines
        if min(other.bottom, line.bottom) - max(other.top, line.top)
        > 0.5 * min(other.height, line.height)
    ]
    return len(row) >= 4


def place(
    words: list[Line],
    staves: list[Staff],
    notes: list[tuple[float, float]],
    systems: Sequence[Sequence[Staff]] = (),
    whose: Whose | None = None,
    bars: Sequence[tuple[float, float, float]] = (),
) -> list[tuple[Line, int, bool]]:
    """Each word with the note it is written at, and whether it stands above that note.

    Args:
        words: The words, from :func:`expression_words`.
        staves: The page's staves.
        notes: Where each note or rest is, its middle, in the same pixels.
        systems: The staves again, those played together in one list.
        whose: What tells the lines of music that what is in a box may belong to.
        bars: The bar lines, each as how far along the page it is, its top and its bottom.

    A word goes to the staff it stands nearest, and there to the note nearest its start: words
    begin where they take effect, and one after a bar line is of that bar. Where nothing begins at
    the word on that staff, printed empty or in the middle of a long note, it goes to the note
    of its system nearest its start.
    """
    out = []
    for word in words:
        lines = whose((word.left, word.top, word.right, word.bottom)) if whose else ()
        nearest = _nearest_staff(word, [staff for line in lines for staff in line] or staves)
        crossing = [x for x, top, bottom in bars if top < nearest.bottom and nearest.top < bottom]
        begun = max((x for x in crossing if x < word.left), default=float("-inf"))
        starts = _starts(word, nearest, notes, begun)
        if not starts:  # past the line's last note
            begun = float("-inf")
            starts = _starts(word, nearest, notes, begun)
        if not starts or starts[0][0] > AT_ITS_NOTE * nearest.height:
            for staff in next((system for system in systems if nearest in system), []):
                starts += _starts(word, staff, notes, begun)
        if starts:
            _far, note, staff = min(starts, key=lambda start: start[0])
            out.append((word, note, (word.top + word.bottom) / 2 < (staff.top + staff.bottom) / 2))
    return out


def _starts(
    word: Line, staff: Staff, notes: list[tuple[float, float]], begun: float
) -> list[tuple[float, int, Staff]]:
    """The note of a staff nearest a word's start, with how far along it is; none without notes.

    ``begun`` is where the word's bar begins.
    """
    return sorted(
        (
            (abs(x - word.left), index, staff)
            for index, (x, y) in enumerate(notes)
            if staff.top - staff.height <= y <= staff.bottom + staff.height and x > begun
        ),
        key=lambda start: start[0],
    )[:1]


def notations_of(note: ElementTree.Element) -> ElementTree.Element:
    """The note's ``notations``, made if it has none, where MusicXML puts it: before the lyric."""
    notations = note.find("notations")
    if notations is None:
        notations = ElementTree.Element("notations")
        later = [i for i, child in enumerate(note) if child.tag in ("lyric", "play", "listen")]
        note.insert(later[0] if later else len(note), notations)
    return notations


def write_articulation(
    kind: str,
    notes: list[ElementTree.Element],
    musicxml: ElementTree.Element,
    unless: Collection[str],
) -> None:
    """Write an articulation on each note of a score, or on its chord's first.

    A chord that has one of ``unless`` on any of its notes is left as it is.
    """
    chords: dict[ElementTree.Element, list[ElementTree.Element]] = {}
    for measure in musicxml.iter("measure"):
        chord: list[ElementTree.Element] = []
        for note in measure.findall("note"):
            chord = [*chord, note] if note.find("chord") is not None else [note]
            chords.update((each, chord) for each in chord)
    for note in notes:
        chord = chords.get(note, [note])
        if any(n.find(f"notations/articulations/{k}") is not None for n in chord for k in unless):
            continue
        notations = notations_of(chord[0])
        articulations = notations.find("articulations")
        if articulations is None:
            articulations = ElementTree.SubElement(notations, "articulations")
        ElementTree.SubElement(articulations, kind)


def onsets(measure: ElementTree.Element) -> Iterator[tuple[ElementTree.Element, int]]:
    """Each note or rest of a measure but a grace, with when it begins, in divisions."""
    now = begun = 0
    for child in measure:
        length = int(child.findtext("duration") or 0)
        if child.tag == "backup":
            now -= length
        elif child.tag == "forward":
            now += length
        elif child.tag == "note" and child.find("grace") is None:
            if child.find("chord") is None:
                begun, now = now, now + length
            yield child, begun


def write_words(
    placed: list[tuple[ElementTree.Element, str, bool]], musicxml: ElementTree.Element
) -> None:
    """Write each text as words just before its note in a MusicXML score, above or below it."""
    parents = {child: parent for parent in musicxml.iter() for child in parent}
    for note, text, above in placed:
        words = ElementTree.Element("words")
        words.text = text
        write_direction(parents, note, words, above)


def write_direction(
    parents: dict[ElementTree.Element, ElementTree.Element],
    note: ElementTree.Element,
    sign: ElementTree.Element,
    above: bool,
) -> None:
    """Write a direction, ``sign`` its kind, just before a note of a score, above or below it.

    Args:
        parents: Each element of the score with the element it is in.
        note: The note it is written at.
        sign: What it holds: ``<words>``, ``<wedge>``.
        above: Whether it stands above the note.

    A note of a chord takes it before the chord's first note; it takes the note's staff.
    """
    measure = parents.get(note)
    if measure is None:
        return
    children = list(measure)
    index = children.index(note)
    while index > 0 and children[index].find("chord") is not None:
        index -= 1
    direction = ElementTree.Element("direction", placement="above" if above else "below")
    ElementTree.SubElement(direction, "direction-type").append(sign)
    staff = note.findtext("staff")
    if staff:
        ElementTree.SubElement(direction, "staff").text = staff
    measure.insert(index, direction)
