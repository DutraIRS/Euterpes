"""The score of a page of symbols, written out as MusicXML.

Each system's regions between bar lines become bars; each staff's chords of a bar are sorted into
voices that fill it, given their pitches, and written through the program's own partwise writer.
"""

from __future__ import annotations

import itertools
from collections import Counter
from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass, field, replace
from fractions import Fraction
from itertools import pairwise

from euterpes.core.duration import Duration
from euterpes.core.engraving.rests import place_given
from euterpes.core.importers import partwise
from euterpes.core.model import Clef
from euterpes.core.pitch import Key, Pitch
from euterpes.core.reading import again, arranging, names
from euterpes.core.reading.bar_numbers import keep_numbers, number_over, read_bar_numbers
from euterpes.core.reading.curves import Joins, read_joins
from euterpes.core.reading.endings import Ending
from euterpes.core.reading.figures import (
    UNNUMBERED,
    Figure,
    figures_of,
    on_their_staves,
    over_bar_lines,
    said_by,
)
from euterpes.core.reading.frames import without_frames
from euterpes.core.reading.grid import CUT_BAR, GUESSED_BAR, SHORT_BAR
from euterpes.core.reading.lanes import Gap, Lane
from euterpes.core.reading.lettered import has_lettered_heads, with_lettered_heads
from euterpes.core.reading.level_lines import without_frets
from euterpes.core.reading.long_rests import bars_rested, has_thick_bar, rests_kept
from euterpes.core.reading.lyric_lines import SungAt, first_verses, read_lyric_lines
from euterpes.core.reading.margins import read_margins
from euterpes.core.reading.marks import Marks, read_marks
from euterpes.core.reading.metre import common_length, cuts
from euterpes.core.reading.notes import Chord, Found, Head
from euterpes.core.reading.notes import read_chords as _read_chords
from euterpes.core.reading.outlines import Outlines
from euterpes.core.reading.overrun import Overrun, missing_lines, overrun
from euterpes.core.reading.page import Page, Word, scaled
from euterpes.core.reading.phrases import Phrase, with_blanks, with_raised_letters, within
from euterpes.core.reading.prefatory import without_prefaces
from euterpes.core.reading.sheet import sheet_of, standing_on_words
from euterpes.core.reading.signatures import (
    ClefSign,
    Running,
    Signs,
    pitch_of,
    read_signs,
    regions,
)
from euterpes.core.reading.slurs import Slurs
from euterpes.core.reading.spreads import one_by_one
from euterpes.core.reading.staves import Boundary, System, find_staves, find_systems, nearest
from euterpes.core.reading.timing import FLAGGED, SURE, Entries, rests_through, timed_bar
from euterpes.core.reading.titles import (
    Titles,
    headings,
    read_titles,
    set_along,
    side_of,
    stands_on,
)
from euterpes.core.reading.words import (
    SystemWords,
    font_of,
    held_chords,
    lyric_fonts,
    read_words,
    unsung_staves,
)


@dataclass(frozen=True, slots=True)
class Unsolved:
    """A bar whose notes could not be sorted into voices that fill it.

    Attributes:
        bar: The bar's number in the piece, from 1.
        staff: Which staff, from 0.
        page: Which page, from 0, each half of a sheet with two pages being one.
    """

    bar: int
    staff: int
    page: int


def holds_music(page: Page) -> bool:
    """Whether a page shows music as signs of a font: a clef, and notes or rests after it.

    A line may begin with no clef of its own: five note heads are music with or without one.
    """
    signs = [glyph.name for glyph in page.glyphs]
    heads = sum(1 for name in signs if names.head(name) is not None)
    clef = any(names.clef(name) is not None for name in signs)
    notes = heads > 0 or any(names.rest(name) is not None for name in signs)
    return heads >= 5 or (clef and (notes or has_lettered_heads(page)))


@dataclass
class _Ringing:
    """A note that goes on over the bar line: its place in its voice, and what it has left."""

    voice: list[partwise.Sounding]
    place: int
    left: partwise.Sounding


_OPENING = 7.0
"""How far from the left end of its staff a key begins at most that opens a line, in spaces."""


@dataclass
class _State:
    """What is carried from bar to bar and from system to system."""

    running: Running = field(default_factory=Running)
    part: partwise.Part = field(default_factory=lambda: partwise.Part(name="", staves=0))
    unsolved: list[Unsolved] = field(default_factory=list)
    told_key: int | None = None  # the key written for every staff
    told_keys: dict[int, int] = field(default_factory=dict)  # a staff's own, when it differs
    told_time: tuple[int, int, str] | None = None
    printed_time: bool = False  # whether any time signature has been printed so far
    told_clefs: dict[int, Clef] = field(default_factory=dict)
    rhythms: set[int] = field(default_factory=set)
    """The staves already said to have one line."""
    cut_beams: dict[str, _Notes] = field(default_factory=dict)
    """The notes of each beam that the end of the last line cut, by the voice they are in."""
    trilled: frozenset[int] = frozenset()
    """The staves on which a trill line goes on into the next line of music."""
    worded: frozenset[int] = frozenset()
    """The staves on which the dashed line after words does."""
    open_octaves: dict[int, int] = field(default_factory=dict)
    repeat_next: bool = False
    titles: Titles = field(default_factory=lambda: Titles({}))
    under: list[partwise.Text] = field(default_factory=list)  # the texts under the music
    margins: partwise.Margins | None = None
    numbers: partwise.BarNumbers | None = None  # of the bars that begin the lines
    lyrics: list[SungAt] = field(default_factory=list)  # the syllables so far
    key_lefts: list[float] = field(default_factory=list)  # where each line's key begins on it
    hyphened: dict[tuple[int, int], bool] = field(default_factory=dict)
    sung: frozenset[tuple[str, float]] = frozenset()  # the fonts of the lyrics, with their sizes
    sung_words: frozenset[Word] = frozenset()  # the lyrics of the last line of music
    unsung: frozenset[tuple[int, int]] = frozenset()  # see ``unsung_staves``
    next_page: tuple[Page, list[System]] | None = None  # the next with music on it
    sheet: partwise.Sheet | None = None
    last_page: int | None = None
    last_bottom: float = 0.0
    carried: dict[int, dict[int, int]] = field(default_factory=dict)
    slots: tuple[int, ...] = (0,)  # which of the part's staves those of the system being read are
    last: bool = False  # whether a score of the file ends with it, and another follows
    ringing: dict[int, _Ringing] = field(default_factory=dict)  # over the last bar line, by staff
    hairpins: frozenset[int] = frozenset()  # the staves where one goes on into the next line
    numbered: set[int] = field(default_factory=set)  # the sizes of the tuplets numbered so far
    opening: tuple[int, int] | None = None  # a score begun and not yet written: its number, staves
    begun: partwise.Bar | None = None  # the score's first bar
    short: Fraction | None = None  # the length of the bar just read, when shorter than its measure
    cut: Fraction | None = None  # the same of the bar before it, when its rest may follow
    after_short: bool = False  # whether that bar was short with no reason: so may any other be
    closed: bool | None = None  # whether a plain line closed that bar; None when no line did
    barred: bool = False  # whether the score has printed a bar line so far
    shown: bool = False  # whether the metre to begin in is one the music shows, printed nowhere
    first: int = 0  # how many bars of the file come before this score
    slurs: Slurs = field(default_factory=Slurs)  # those of the whole file so far
    in_ending: bool = False  # whether the last line ended inside the bracket of an ending


def read_score(pages: Sequence[Page]) -> tuple[bytes, tuple[Unsolved, ...]]:
    """The music of these pages as MusicXML, and the bars that could not be solved.

    A file that prints another score after the first (a song, then its flute part) is written
    as one piece after another, as a book is; a system whose staves two places fit equally
    well is read all the same and its bars are returned as unsolved, so that it is flagged.

    A piece with no time signature (a hymn) whose bars are all of one length, or whose lines
    without bar lines are all so many bars of one length, is read again in the metre they show.

    Raises:
        ValueError: If the pages hold no music that can be read: no staves, or no bars.
    """
    pages, by = _enlarged(one_by_one(pages))
    state = _read_pages(pages, _State())
    metre = _shown_metre(state)
    if metre is not None:
        state = _read_pages(pages, _State(running=Running(time=metre), shown=True))
    titles = state.titles
    lines = {name: _as_set(found) for name, found in titles.lines.items()}
    texts = *titles.texts, *state.under
    sung = read_lyric_lines(state.lyrics)
    keys = state.key_lefts
    dress = partwise.Dress(texts, state.margins, lines, state.numbers, sung, keys)
    sheet = replace(state.sheet, enlarged=by) if state.sheet is not None else None
    written = partwise.to_musicxml([state.part], titles.fields, sheet, dress)
    return written, tuple(state.unsolved)


_MINIATURE = 1.35
"""Millimetres between two staff lines: with less, a score is read enlarged."""
_USUAL = 1.757
"""Millimetres between two staff lines of a staff 20 points high, the most usual one."""


def _enlarged(pages: Sequence[Page]) -> tuple[Sequence[Page], float]:
    """The pages of a miniature score, enlarged to staves of the usual size, and how many times.

    Its lines and signs stand so near one another that what touches there does not on others.
    """
    found = (staff.space for page in pages for staff in find_staves(page))
    space = max(found, default=_USUAL)
    if space >= _MINIATURE:
        return pages, 1.0
    by = _USUAL / space
    return [scaled(page, by) for page in pages], by


def _as_set(lines: Sequence[Phrase]) -> partwise.TitleLine:
    """The words of a title as they are printed, their letters over the line they stand on."""
    line = lines[0]
    base = stands_on(line)
    under = all(b.box.middle_y > a.box.bottom for a, b in pairwise(lines))
    if len(lines) == 1 or not under:
        return partwise.TitleLine(line.size, base, line.bold, line.italic)
    align = set_along([(each.box.left, each.box.right) for each in lines])
    texts = tuple(each.text for each in lines)
    faces = tuple((each.size, each.bold, each.italic) for each in lines)
    apart = faces if len(set(faces)) > 1 else ()
    return partwise.TitleLine(line.size, base, line.bold, line.italic, texts, align, apart)


def _shown_metre(state: _State) -> tuple[int, int, str] | None:
    """The metre of a piece that prints none, by its bar lines; None when they do not tell.

    Nine bars of ten have to be of one length: one read without its metre may be read wrongly.
    Where no bar line is printed at all, its lines tell (see ``common_length``).
    """
    bars = state.part.bars
    if state.printed_time or any(bar.piece for bar in bars) or len(bars) < 4:
        return None
    found = [_bar_length(bar) for bar in bars]
    length: Fraction | None
    if state.barred:
        length, count = Counter(found).most_common(1)[0]
        length = length if count >= 0.9 * len(bars) and length != 1 else None
    else:
        length = common_length(found[:-1])
    if not length or (length * 8).denominator != 1:
        return None
    value = 4 if (length * 4).denominator == 1 else 8
    return int(length * value), value, ""


def _read_pages(pages: Sequence[Page], state: _State) -> _State:
    """Read the pages into the state's part, and return the state at their end."""
    pages = [with_raised_letters(with_blanks(page)) for page in pages]
    pages = [without_frames(without_frets(without_prefaces(page))) for page in pages]
    laid = [(page, find_systems(page)) for page in pages]
    laid = [(with_lettered_heads(page, systems), systems) for page, systems in laid]
    laid = [(again.with_named_dots(page, systems), systems) for page, systems in laid]
    state.sheet = sheet_of([(page, systems) for page, systems in laid if systems])
    state.sung = lyric_fonts(laid)
    state.unsung = unsung_staves(laid, state.sung)
    every = [(page, system) for page, systems in laid for system in systems]
    placed = arranging.place_systems(every)
    places = list(reversed(placed))
    kept = state.part
    kept.staves = max((len(system.staves) for _, system in every), default=0)
    scores = arranging.widths(every, placed)
    ensembles = arranging.ensembles(every, placed)
    piece = -1
    for number, (page, systems) in enumerate(laid):
        after = next((each for each in laid[number + 1 :] if each[1]), None)
        if systems and not state.titles.fields and places[-1].piece == 0:
            state.titles = read_titles(page, systems)
        outlines = Outlines(page, systems)
        for index in range(len(systems)):
            place = places.pop()
            if place.piece != piece:
                piece = place.piece
                _end_score(state)
                state = _next_score(state, kept, scores[piece], piece)
            state.slots, state.next_page = place.slots, after
            state.last = not places or places[-1].piece != piece
            before = len(kept.bars)
            _read_system(state, page, systems, index, outlines)
            _start_score(state, kept, before, ensembles)
            if place.flagged:
                state.unsolved += [
                    Unsolved(number, place.slots[0], page.number)
                    for number in range(before + 1, len(kept.bars) + 1)
                ]
    if not kept.bars:
        raise ValueError("no music was found on these pages")
    state.margins = read_margins(laid, state.titles)
    if state.sheet is not None and state.margins is not None:
        state.sheet = standing_on_words(state.sheet, state.margins)
    state.numbers = read_bar_numbers(laid)
    keep_numbers(kept.bars, state.numbers)
    _end_score(state)
    state.slurs.write(kept.bars)
    _write_octaves(kept.bars)
    return state


def _end_score(state: _State) -> None:
    """A score that prints bar lines but none after its last bar ends with no line there.

    One that prints none at all has none anywhere, though its bars are told by the metre.
    """
    if state.barred and state.closed is None and not state.part.bars[-1].style:
        state.part.bars[-1].style = "none"
    if not state.barred:
        for bar in state.part.bars[state.first :]:
            bar.style = "none"
    if state.in_ending:
        state.part.bars[-1].ending_stop = True


def _next_score(state: _State, part: partwise.Part, staves: int, piece: int) -> _State:
    """The state at the start of a score of the file: what is carried from bar to bar is new."""
    fresh = _State(
        part=part,
        unsolved=state.unsolved,
        titles=state.titles,
        under=state.under,
        margins=state.margins,
        sung=state.sung,
        sung_words=state.sung_words,
        unsung=state.unsung,
        sheet=state.sheet,
        last_page=state.last_page,
        last_bottom=state.last_bottom,
        slurs=state.slurs,
        key_lefts=state.key_lefts,
    )
    fresh.opening = (piece, staves)
    fresh.first = len(part.bars)
    if piece == 0:
        fresh.running = state.running  # the metre to begin in, when the page prints none
        fresh.shown = state.shown
    return fresh


def _start_score(
    state: _State, part: partwise.Part, before: int, ensembles: list[arranging.Ensemble]
) -> None:
    """Mark the first bar made since a score began as its start, with the staves it has."""
    if state.opening is None or len(part.bars) <= before:
        return
    piece, staves = state.opening
    bar = part.bars[before]
    bar.staves = staves
    bar.piece = piece > 0
    single: set[int] = set()
    for each in part.bars[:before]:
        single = single - each.full | each.rhythms
    bar.full = single - bar.rhythms
    bar.groups = tuple((kind, a + 1, b + 1) for kind, a, b in ensembles[piece].groups)
    bar.names = tuple((staff + 1, full, short) for staff, full, short in ensembles[piece].names)
    state.opening = None


def _begin_line(state: _State, page: Page, system: System, bar: partwise.Bar) -> None:
    """Mark the first bar of a system as the start of a line, and of a page, with its place."""
    sheet = state.sheet
    if sheet is None:
        return
    fresh = state.last_page != page.number
    bar.new_line = bool(state.part.bars)
    bar.new_page = fresh and state.last_page is not None
    top_line = system.staves[0].lines[0]
    gaps = tuple(
        later.lines[0] - earlier.lines[4]
        for earlier, later in zip(system.staves, system.staves[1:], strict=False)
    )
    if fresh:
        bar.place = partwise.LinePlace(
            system.left - sheet.margins[2], top_line - sheet.margins[0], None, gaps
        )
    else:
        bar.place = partwise.LinePlace(
            system.left - sheet.margins[2], None, top_line - state.last_bottom, gaps
        )
    state.last_page = page.number
    state.last_bottom = system.staves[-1].lines[4]


def _widths(
    system: System,
    spans: list[tuple[float, float]],
    bars: list[partwise.Bar],
    chords: Mapping[int, Chord],
) -> None:
    """Each bar's width: from the bar line before it (or the staves' left end) to its own.

    And where along it each of its notes and rests stands.
    """
    before = system.left
    for (_left, right), bar in zip(spans, bars, strict=True):
        edge = system.right if right > system.right else right
        bar.width = edge - before
        for sound in itertools.chain.from_iterable(bar.voices.values()):
            if sound.chord in chords:
                sound.at = chords[sound.chord].stands_at - before
        before = edge


def _keys_at_the_start(signs: Signs, system: System) -> list[float]:
    """How far from the left end of a line its key signature begins, in staff spaces, if it does."""
    lefts = ((key.left - system.left) / system.space for key in signs.keys if key.fifths)
    return [left for left in lefts if left <= _OPENING]


def _read_system(
    state: _State, page: Page, systems: list[System], index: int, outlines: Outlines
) -> None:
    system = systems[index]
    found = _read_chords(page, systems, index)
    found = replace(found, chords=(*found.chords, *again.bars_kept(page, system, found.chords)))
    found = replace(found, chords=(*found.chords, *rests_kept(page, system, found.chords)))
    signs = read_signs(page, systems, index, found)
    state.key_lefts += _keys_at_the_start(signs, system)
    joins = read_joins(page, systems, index, found, state.next_page, signs.clefs)
    numbers = _tuplet_words(page, systems, index, found.usual, outlines)
    said = (said_by(word.text) for words in numbers.values() for word in words)
    state.numbered.update(each[0] for each in said if each is not None)
    running = state.hairpins, state.sung, outlines, state.trilled
    marks = read_marks(page, systems, index, found, *running)
    state.hairpins, state.trilled = marks.unfinished, marks.trills.unfinished
    taken = {w for staff in numbers.values() for w in staff} | {*marks.taken, *signs.eights}
    heading = _heading(state, page, systems, index)
    taken |= {w for w in page.words if any(within(w.box, line.box) for line in heading)}
    held = held_chords(found, joins)
    places = marks.dynamic_places
    bare = {staff for staves, staff in state.unsung if staves == len(system.staves)}
    known = held, state.sung, places, outlines, bare, state.last, state.worded
    words = read_words(page, systems, index, found, taken, *known)
    state.sung_words, state.worded = words.sung, words.lines.unfinished
    sung = [
        SungAt(each.word, each.verse, system.staves[found.chords[each.chord].staff], page.number)
        for each in words.syllables
    ]
    state.lyrics += sung
    extras = _extras(state, (joins, numbers, marks, words), found)
    extras.first_verses.update(first_verses(sung, system.staves))
    spans = regions(system, found) or _with_empty_bars(page, system, signs, found, [])
    if not spans:
        return
    found, extras = _with_figures(page, system, (found, extras), spans)
    if any(line.between for line in system.boundaries):
        system = _with_missing_lines(state, system, (found, signs, extras), spans)
        spans = regions(system, found)
    spans = _by_metre(state, system, (found, signs, extras), spans)
    spans = _with_empty_bars(page, system, signs, found, spans)
    bars = list(zip(spans, _measures(state, signs, spans), strict=True))
    figures = {figure.number for figure in extras.figures}
    kept = again.parts_kept(page, system, found.chords, bars, figures)
    found = replace(found, chords=(*found.chords, *kept))
    state.slurs.chords += len(kept)
    waiting = {
        staff: [clef for clef in signs.clefs if clef.staff == staff]
        for staff in range(len(system.staves))
    }
    first_bar = True
    made: list[partwise.Bar] = []
    for number, (left, right) in enumerate(spans):
        first = min((c.x for c in found.chords if left <= c.x < right), default=None)
        if first is None:
            first = _end_of_rest(signs, left, right)
        if number == 0:
            left = system.left - 12 * system.space
        bar = _read_region(
            state, page, system, (found, signs, extras), waiting, (left, right, first)
        )
        _tempo_of(bar, extras.words, spans, (number, system))
        bar.marks = tuple(each.mark for each in marks.over_bars if left <= each.x < right)
        if first_bar:
            first_bar = False
            bar.repeat_start = bar.repeat_start or _opens_with_repeat(system, found, first)
            bar.headings = tuple(
                partwise.Heading(
                    line.text,
                    line.size,
                    line.bold,
                    line.italic,
                    side_of(page, systems, line),
                    system.staves[0].top - stands_on(line),
                )
                for line in heading
            )
            bar.number = number_over(page, system)
            _begin_line(state, page, system, bar)
        _join_cut(state, bar, _boundary_at(system, right))
        made.append(bar)
        state.part.bars.append(bar)
    _mark_beams(state, made, found)
    _mark_endings(state, marks.endings, spans, made)
    if state.sheet is not None:
        _widths(system, spans, made, dict(enumerate(found.chords, extras.before + 1)))
        _texts_under(state, words.texts, state.sheet)
    _spread_rests(state, page, system, found, list(zip(bars, made, strict=True)))


def _texts_under(state: _State, texts: Iterable[tuple[Phrase, ...]], sheet: partwise.Sheet) -> None:
    """Keep the texts under the music of a page, with the page and where they begin."""
    page = 1 + sum(bar.new_page for bar in state.part.bars)
    for lines in texts:
        first, left = lines[0], min(line.box.left for line in lines) - sheet.margins[2]
        said = tuple(line.text for line in lines)
        state.under.append(
            partwise.Text(said, first.bold, first.italic, False, page, max(left, 0.0))
        )


def _heading(
    state: _State, page: Page, systems: Sequence[System], index: int
) -> tuple[Phrase, ...]:
    """The lines over a system that are the heading of a piece after the first, begun with it."""
    if state.opening is None or state.opening[0] == 0:
        return ()
    return headings(page, systems, index, state.sung_words)


def _spread_rests(
    state: _State,
    page: Page,
    system: System,
    found: Found,
    made: Sequence[tuple[tuple[tuple[float, float], Fraction], partwise.Bar]],
) -> None:
    """Put as many bars in the place of a sign for a rest of several bars as it stands for.

    They share the room of the sign. The signs at its left stay with the first of them, and
    those at its right go to the last. Each is as long as the metre says, whatever the rests of
    the sign would last by themselves.
    """
    for ((left, right), length), bar in made:
        chords = [chord for chord in found.chords if left <= chord.x < right]
        count = bars_rested(page, system.staves[0], (left, right), chords)
        if count < 2:
            continue
        rests = {
            str(2 * slot + 1): partwise.Sounding(length=length, whole_bar=True, staff=slot + 1)
            for slot in state.slots
        }
        width = None if bar.width is None else bar.width / count
        firsts = dict(rests)
        for name, sounds in bar.voices.items():
            first = str(2 * _slot(name) + 1)
            firsts[first] = _with_what_is_said(firsts[first], sounds)
        others = [
            partwise.Bar({name: [rest] for name, rest in rests.items()}, width=width)
            for _ in range(count - 1)
        ]
        last = others[-1]
        last.style, last.repeat_end, last.ending_stop = bar.style, bar.repeat_end, bar.ending_stop
        bar.style, bar.repeat_end, bar.ending_stop = "", False, False
        bar.voices, bar.width = {name: [rest] for name, rest in firsts.items()}, width
        bar.rested = count, not has_thick_bar(page, system.staves[0], (left, right))
        at = next(n for n, each in enumerate(state.part.bars) if each is bar)
        state.part.bars[at + 1 : at + 1] = others


def _with_what_is_said(
    rest: partwise.Sounding, sounds: Sequence[partwise.Sounding]
) -> partwise.Sounding:
    """A rest of several bars with the words and the marks of the signs that it is printed as."""
    return replace(
        rest,
        words=(*rest.words, *(each for sound in sounds for each in sound.words)),
        word_looks=(*rest.word_looks, *(each for sound in sounds for each in sound.word_looks)),
        marks=tuple(sorted({*rest.marks, *(each for sound in sounds for each in sound.marks)})),
        mark_spots=(*rest.mark_spots, *(each for sound in sounds for each in sound.mark_spots)),
    )


def _mark_endings(
    state: _State,
    endings: Sequence[Ending],
    spans: Sequence[tuple[float, float]],
    made: Sequence[partwise.Bar],
) -> None:
    """Tell the bars that the bracket of an ending begins at and stops at.

    One that reaches the end of the line with nothing to close it may go on over the next.
    """
    if state.in_ending and (not endings or endings[0].numbers):
        state.part.bars[-len(made) - 1].ending_stop = True
        state.in_ending = False
    if not state.in_ending:
        endings = [ending for ending in endings if ending.numbers]
    starts = [_nearest(ending.left, [left for left, _ in spans]) for ending in endings]
    for number, (ending, start) in enumerate(zip(endings, starts, strict=True)):
        following = starts[number + 1] if number + 1 < len(starts) else len(made)
        stop = _nearest(ending.right, [right for _, right in spans])
        stop = max(start, min(stop, following - 1))
        made[start].ending = ending.numbers
        state.in_ending = stop == len(made) - 1 and not ending.closed
        made[stop].ending_stop = not state.in_ending


def _nearest(x: float, places: Sequence[float]) -> int:
    return min(range(len(places)), key=lambda number: abs(places[number] - x))


def _end_of_rest(signs: Signs, left: float, right: float) -> float:
    """Where a bar with no notes ends for the signs in it: before a clef at its end.

    That one is of the bar after it, as it would be after notes.
    """
    ends = [
        sign.x for sign in signs.clefs if left < sign.x < right and sign.x - left > right - sign.x
    ]
    return min(ends, default=right)


def _with_empty_bars(
    page: Page, system: System, signs: Signs, found: Found, spans: list[tuple[float, float]]
) -> list[tuple[float, float]]:
    """The regions of a system with its empty bars: two bar lines and nothing at all between.

    Such a bar holds no note and no rest, only a word or a segno over the staff (the *Da Capo*
    after an ending). One that holds a signature is not a bar but the signature's own place,
    unless a rest of several bars stands after the signature. A line with no music at all is
    left for the player to fill: there a bar has room after its signature.
    """
    ends = [(b.left + b.right) / 2 for b in system.boundaries]
    placed = [sign.x for sign in signs.clefs] + [sign.x for sign in signs.times]
    placed += [sign.x for sign in (*signs.keys, *signs.staff_keys)]
    room = 3 * system.space
    empty = [
        (left, right)
        for left, right in pairwise(ends)
        if spans
        and left > spans[0][0]
        and right - left > room
        and not any(begin < right and left < end for begin, end in spans)
        and not any(left <= x < right for x in placed)
    ]
    if not (found.chords or spans):
        empty = [
            (left, right)
            for left, right in pairwise([system.left, *ends])
            for end in (_end_of_rest(signs, left, right),)
            if end - max([left + room / 2, *(x + room / 2 for x in placed if x < end)]) > room
        ]
    return sorted([*spans, *empty])


@dataclass(frozen=True, slots=True)
class _Extras:
    """What a system's curves and tuplet numbers add to its chords."""

    joins: Joins
    numbers: dict[int, list[Word]]
    marks: Marks
    shifts: dict[int, int]
    words: SystemWords
    lyrics: dict[int, tuple[tuple[int, str, str, bool], ...]]
    clefs: dict[int, Clef] = field(default_factory=dict)
    """The clefs that change inside a bar, by the chord each stands before."""
    rests: dict[int, Pitch] = field(default_factory=dict)
    """The note at whose height each rest stands, by its number."""
    before: int = 0
    """How many chords the lines before hold."""
    figures: list[Figure] = field(default_factory=list)
    first_verses: dict[int, float] = field(default_factory=dict)
    """How far under the top line of a staff, by its number, its first verse stands."""
    reminders: set[tuple[int, int]] = field(default_factory=set)
    """The heads, by chord and place in it, with a sign that the key and the bar already say."""


def _with_figures(
    page: Page, system: System, read: tuple[Found, _Extras], spans: list[tuple[float, float]]
) -> tuple[Found, _Extras]:
    """The tuplet figures of a system, those of beams over a bar line given to their notes."""
    found, extras = read
    figures = figures_of(page, extras.numbers, system.space)
    figures = on_their_staves(found.chords, figures, len(system.staves), system.space)
    chords, left = over_bar_lines(found.chords, figures, spans, system.space)
    return replace(found, chords=tuple(chords)), replace(extras, figures=left)


def _lyrics_of(
    state: _State, words: SystemWords, found: Found
) -> dict[int, tuple[tuple[int, str, str, bool], ...]]:
    """The syllables of a system by chord, a hyphen left open by the line before closing here."""
    by_verse: dict[tuple[int, int], list[tuple[int, str, str, bool]]] = {}
    for syllable in words.syllables:
        key = (state.slots[found.chords[syllable.chord].staff], syllable.verse)
        by_verse.setdefault(key, []).append(
            (syllable.chord, syllable.text, syllable.syllabic, syllable.extender)
        )
    made: dict[int, list[tuple[int, str, str, bool]]] = {}
    for key, entries in by_verse.items():
        entries.sort()
        chord, text, syllabic, extender = entries[0]
        if state.hyphened.get(key):
            syllabic = {"single": "end", "begin": "middle"}.get(syllabic, syllabic)
            entries[0] = (chord, text, syllabic, extender)
        state.hyphened[key] = entries[-1][2] in ("begin", "middle")
        for chord, text, syllabic, extender in entries:
            made.setdefault(chord, []).append((key[1], text, syllabic, extender))
    return {chord: tuple(sorted(items)) for chord, items in made.items()}


def _extras(
    state: _State,
    read: tuple[Joins, dict[int, list[Word]], Marks, SystemWords],
    found: Found,
) -> _Extras:
    """The joins, marks and words of a system, with the octaves its chords are drawn away from."""
    joins, numbers, marks, words = read
    shifts: dict[int, int] = {}
    for number, chord in enumerate(found.chords):
        for sign in marks.octaves:
            if sign.staff == chord.staff and sign.left <= chord.x <= sign.right:
                count = sign.octaves or state.open_octaves.get(state.slots[chord.staff], 0)
                if count:
                    shifts[number] = count
                break
    state.open_octaves = {
        state.slots[sign.staff]: sign.octaves or state.open_octaves.get(state.slots[sign.staff], 0)
        for sign in marks.octaves
        if sign.open
    }
    before = state.slurs.chords
    state.slurs.add_line(joins, len(found.chords))
    lyrics = _lyrics_of(state, words, found)
    return _Extras(joins, numbers, marks, shifts, words, lyrics, before=before)


def _tuplet_words(
    page: Page, systems: list[System], index: int, usual: float, outlines: Outlines
) -> dict[int, list[Word]]:
    """The tuplet numbers of a system, by staff: italic digits set small, or two as in ``3:2``.

    One between two systems is of the one whose ink it is nearest to, unless its bracket's hooks
    turn to the notes of the other.
    """
    found: dict[int, list[Word]] = {}
    for word in page.words:
        if not word.italic or said_by(word.text) is None:
            continue
        if word.size > 0.6 * usual or _in_a_text(word, page.words):
            continue
        x, y = word.box.middle_x, word.box.middle_y
        turned = figures_of(page, {0: [word]}, systems[index].space)[0].points
        place = nearest(systems, x, y + 4 * systems[index].space * turned)
        owner = outlines.owner(word.box)
        if not turned and place is not None and owner is not None and owner != place[0]:
            staves = systems[owner].staves
            place = owner, 0 if y < staves[0].top else len(staves) - 1
        if place is not None and place[0] == index:
            found.setdefault(place[1], []).append(word)
    return found


def _in_a_text(word: Word, words: Sequence[Word]) -> bool:
    """Whether letters of its font follow a number, as in "2 Ped.": it counts no notes then."""
    box, gap = word.box, word.box.height
    return any(
        other.text[:1].isalpha()
        and font_of(other) == font_of(word)
        and 0 <= other.box.left - box.right < gap
        and other.box.top < box.middle_y < other.box.bottom
        for other in words
    )


def _opens_with_repeat(system: System, found: Found, first: float) -> bool:
    for boundary in system.boundaries:
        if boundary.right < first and any(
            0 <= dot.box.middle_x - boundary.right <= 1.5 * system.space
            for dot in found.repeat_dots
        ):
            return True
    return False


def _signed_bar(
    state: _State, signs: Signs, system: System, region: tuple[float, float]
) -> partwise.Bar:
    """A new bar, with the keys and the time that begin in ``region`` where they have changed.

    A key signature belongs to its staff. A staff follows the top staff's signature unless it
    prints another of its own, so one bar tells a key to every staff, or to one staff alone.
    The same time printed again is told again.
    """
    left, first = region
    running = state.running
    single = {slot for slot, staff in zip(state.slots, system.staves, strict=True) if staff.rhythm}
    for key in signs.keys:
        if left <= key.x < first:
            for slot in state.slots:
                running.fifths[slot] = 0 if slot in single else key.fifths
    for key in signs.staff_keys:
        if left <= key.x < first:
            running.fifths[state.slots[key.staff]] = key.fifths
    again = False
    for sign in signs.times:
        if left <= sign.x < first:
            running.time = (sign.numerator, sign.denominator, sign.symbol)
            state.printed_time = again = True
    bar = partwise.Bar()
    bar.rhythms.update(slot + 1 for slot in single - state.rhythms)
    state.rhythms |= single
    _tell_keys(state, bar, state.slots)
    if again or state.told_time != running.time:
        bar.time = running.time
        bar.time_hidden = not state.printed_time
        state.told_time = running.time
    return bar


def _tell_keys(state: _State, bar: partwise.Bar, slots: Sequence[int]) -> None:
    """Write on ``bar`` the key of each staff that is not the one written last.

    Staves that all stand in one key are told it once, for every staff of the part; a staff in
    a key of its own is told its key alone.
    """
    wanted = {slot: state.running.fifths.get(slot, 0) for slot in slots}
    told = {slot: state.told_keys.get(slot, state.told_key) for slot in slots}
    if len(set(wanted.values())) == 1:
        key = next(iter(wanted.values()))
        if any(each != key for each in told.values()):
            bar.key = Key(key)
            state.told_key = key
            state.told_keys.clear()
        return
    for slot, fifths in wanted.items():
        if told[slot] != fifths:
            bar.staff_keys[slot + 1] = Key(fifths)
            state.told_keys[slot] = fifths


def _entries(
    found: Found, extras: _Extras, staff_index: int, span: tuple[float, float]
) -> list[tuple[int, Chord]]:
    """A staff's chords between two x, with their numbers, from the left; no metronome marks."""
    left, right = span
    return sorted(
        (
            (n, c)
            for n, c in enumerate(found.chords)
            if c.staff == staff_index
            and left <= c.x < right
            and n not in extras.words.metronome_chords
        ),
        key=lambda entry: entry[1].x,
    )


def _by_metre(
    state: _State,
    system: System,
    read: tuple[Found, Signs, _Extras],
    spans: list[tuple[float, float]],
) -> list[tuple[float, float]]:
    """The regions of a line that prints no bar line, cut into bars by the metre.

    A line with no bar line holds a whole number of bars of the time signature in force, and
    its notes begin a bar where the metre says. The line is cut there when its notes fill a
    whole number of bars; otherwise it is left as one region and so flagged.
    """
    found, signs, extras = read
    if system.boundaries or len(spans) != 1:
        return spans
    printed = signs.times[-1] if signs.times else None
    if printed is None and not (state.printed_time or state.shown):
        return spans  # no time signature has been printed: the metre is not known
    time = (printed.numerator, printed.denominator) if printed else state.running.time[:2]
    measure = Fraction(time[0], time[1])
    left, right = spans[0]
    entries = [
        _full_size(_entries(found, extras, n, (left, right))) for n in range(len(system.staves))
    ]
    sizes = UNNUMBERED | state.numbered
    edges = cuts(entries, extras.figures, sizes, measure, system.space, partial=state.shown)
    return list(pairwise([left, *edges, right]))


def _full_size(entries: Entries) -> Entries:
    """The chords but for grace notes, which take no time of their own."""
    return [entry for entry in entries if not entry[1].small]


def _early(state: _State, system: System, edge: float) -> float:
    """What it costs that the bar that ends at ``edge`` is less than its metre says.

    The first bar of a piece may well be, one beside a repeat sign or a double bar, which may
    stand inside a bar, and one that a line of the page begins or ends in. Where no metre is
    printed, any may.
    """
    if not (state.printed_time or state.shown):
        return GUESSED_BAR
    line = _boundary_at(system, edge)
    short = not state.part.bars or not state.closed or line is None or _is_signed(line)
    return CUT_BAR if short else SHORT_BAR


def _timed(
    state: _State,
    by_staff: list[Entries],
    extras: _Extras,
    system: System,
    span: tuple[float, float, Fraction],
) -> tuple[list[list[Lane]], Fraction, bool]:
    """The voices of each staff in a bar, how long the bar lasts, and whether that is sure.

    A bar of a piece with no metre is as long as its notes make it, with no tuplet that no figure
    tells, and a line of one with no bar line either is one bar. A bar that cannot be timed has
    each staff's notes in one voice, as they stand.
    """
    left, right, measure = span
    figures = [figure for figure in extras.figures if left <= figure.x < right]
    mine = [_full_size(entries) for entries in by_staff]
    sizes = UNNUMBERED | state.numbered
    early = _early(state, system, right)
    bar = None
    if not (state.printed_time or state.shown):
        whole = max(measure, sum((c.length for each in mine for _, c in each), Fraction(0)))
        bar = timed_bar(mine, figures, frozenset(), whole, system.space, early=0.0, most=SURE)
        measure = measure if system.boundaries else whole
    if bar is None:
        bar = timed_bar(mine, figures, sizes, measure, system.space, early=early, as_shown=True)
    if bar is not None:
        return bar.staves, bar.length, bar.cost <= FLAGGED
    rests = [rests_through(entries) for entries in mine]
    lanes = [
        Lane(entries, [[] for _ in range(len(entries) + 1)], len(entries) == len(through) == 1)
        for entries, through in zip(mine, rests, strict=True)
    ]
    return (
        [[lane] if lane.entries else [] for lane in lanes],
        measure,
        all(len(entries) == len(through) for entries, through in zip(mine, rests, strict=True)),
    )


def _measures(state: _State, signs: Signs, spans: Sequence[tuple[float, float]]) -> list[Fraction]:
    """How long the time signatures say each bar of a line of music is."""
    beats, value = state.running.time[:2]
    found = []
    for left, right in spans:
        for sign in signs.times:
            if left <= sign.x < right:
                beats, value = sign.numerator, sign.denominator
        found.append(Fraction(beats, value))
    return found


def _with_missing_lines(
    state: _State,
    system: System,
    read: tuple[Found, Signs, _Extras],
    spans: list[tuple[float, float]],
) -> System:
    """A line whose bar lines stand between its staves, with those that notes ring on over."""
    found, signs, extras = read
    lines = list(system.boundaries)
    held = [
        state.ringing[slot].left.length if slot in state.ringing else Fraction(0)
        for slot in state.slots
    ]
    for (left, right), measure in zip(spans, _measures(state, signs, spans), strict=True):
        staves = [
            _full_size(_entries(found, extras, staff, (left, right)))
            for staff in range(len(system.staves))
        ]
        missing, held = missing_lines(staves, held, measure, system.space)
        lines += [Boundary(x, x, False, 1, 0, True) for x in missing]
    return replace(system, boundaries=tuple(sorted(lines, key=lambda line: line.left)))


def _is_open(system: System, left: float, right: float) -> bool:
    """Whether a bar line of this bar stands between the staves only."""
    lines = (_boundary_at(system, left), _boundary_at(system, right))
    return any(line is not None and line.between for line in lines)


def _overrun(
    state: _State, system: System, by_staff: list[Entries], span: tuple[float, float, Fraction]
) -> Overrun | None:
    """The bar's voices when its notes may ring on over the bar lines; None when they do not.

    A note already said to go on ends with its bar when the bar after it has no such reading.
    """
    left, right, measure = span
    if state.ringing or _is_open(system, left, right):
        rings = [state.ringing.get(slot) for slot in state.slots]
        held = [Fraction(0) if ring is None else ring.left.length for ring in rings]
        mine = [_full_size(entries) for entries in by_staff]
        over = overrun(mine, held, measure, system.space)
        if over is not None:
            return over
    for ring in state.ringing.values():
        note = ring.voice[ring.place]
        lasts = note.length - note.over
        ring.voice[ring.place] = replace(note, length=lasts, over=Fraction(0), ties=ring.left.ties)
    state.ringing = {}
    return None


def _ring_on(state: _State, bar: partwise.Bar, over: Overrun) -> None:
    """Begin each voice with what the note before the bar line has left, and carry its last on."""
    before, state.ringing = state.ringing, {}
    measure = _measure(state)
    for index, left_over in enumerate(over.left_over):
        slot = state.slots[index]
        voice = bar.voices.setdefault(str(2 * slot + 1), [])
        if slot in before:
            left = before[slot].left
            length = min(left.length, measure)
            voice.insert(0, replace(left, length=left.length, over=left.length - length))
        if left_over:
            place = max(n for n, sound in enumerate(voice) if not sound.grace)
            last = voice[place]
            voice[place] = replace(last, over=left_over, ties=())
            left = partwise.Sounding(
                left_over,
                last.pitches,
                ties=last.ties,
                tie_sides=last.tie_sides,
                staff=last.staff,
                hidden=True,
            )
            state.ringing[slot] = _Ringing(voice, place, left)


def _measure(state: _State) -> Fraction:
    beats, value, _symbol = state.running.time
    return Fraction(beats, value)


def _read_region(
    state: _State,
    page: Page,
    system: System,
    read: tuple[Found, Signs, _Extras],
    waiting: dict[int, list[ClefSign]],
    region: tuple[float, float, float],
) -> partwise.Bar:
    found, signs, extras = read
    left, right, first = region
    bar = _signed_bar(state, signs, system, (left, first))
    state.begun = state.begun or bar
    measure = _measure(state)
    open_bar = _is_open(system, left, right)
    by_staff: list[list[tuple[int, Chord]]] = []
    pitches: dict[int, tuple[tuple[Pitch, int], ...]] = {}
    for staff_index in range(len(system.staves)):
        entries = _entries(found, extras, staff_index, (left, right))
        _open_clef(state, state.slots[staff_index], waiting[staff_index], first, bar)
        _pitch_staff(state, (system, waiting, extras), staff_index, entries, pitches, open_bar)
        by_staff.append(entries)
    before = state.carried
    state.carried = {
        state.slots[staff]: lines
        for staff, lines in _tied_alterations(by_staff, pitches, extras.joins.ties).items()
    }
    for slot, entries in zip(state.slots, by_staff, strict=True):
        if open_bar and entries:
            said = pitches.get(entries[-1][0], ())
            state.carried[slot] = {p.octave * 7 + p.step: p.alter for p, _ in said}
        elif open_bar:
            state.carried[slot] = before.get(slot, {})
    over = _overrun(state, system, by_staff, (left, right, measure))
    if over is not None:
        staves, length, sure = [[lane] for lane in over.lanes], measure, True
    else:
        staves, length, sure = _timed(state, by_staff, extras, system, (left, right, measure))
    if length < measure and not state.part.bars:
        bar.pickup = True
    state.short = length if length < measure else None
    if not any(by_staff):
        bar.voices["1"] = _hidden([Gap(measure)])
    for staff_index, lanes in enumerate(staves):
        graces = [entry for entry in by_staff[staff_index] if entry[1].small]
        staff = _Staff(staff_index, lanes, graces, sure)
        _write_staff(state, (page, system, bar), staff, (pitches, extras), length)
    if over is not None:
        _ring_on(state, bar, over)
    _bars_again(state, bar, by_staff, extras.before)
    _bar_line(state, system, found, bar, right)
    return bar


def _bars_again(state: _State, bar: partwise.Bar, by_staff: Sequence[Entries], before: int) -> None:
    """Give the staves whose bar is a sign for the music of one or two bars before that music."""
    for slot, entries in zip(state.slots, by_staff, strict=True):
        for number, chord in entries:
            back = again.bars_back(chord)
            if not 0 < back <= len(state.part.bars):
                continue
            for name in [name for name in bar.voices if _slot(name) == slot]:
                del bar.voices[name]
            for name, sounds in state.part.bars[-back].voices.items():
                if _slot(name) == slot:
                    bar.voices[name] = again.copies(sounds, before + number + 1)


def _tempo_of(
    bar: partwise.Bar,
    words: SystemWords,
    spans: list[tuple[float, float]],
    which: tuple[int, System],
) -> None:
    """Give the bar the tempo marks that stand in its region (the first holds those before it).

    ``which`` is its number in its line of music, and that line.
    """
    number, system = which
    space = system.space
    for tempo in words.tempos:
        mine = number == 0 and tempo.x < spans[0][1]
        mine = mine or spans[number][0] <= tempo.x < spans[number][1]
        mine = mine or (number == len(spans) - 1 and tempo.x >= spans[-1][1])
        if mine and bar.tempo is None:
            bar.tempo = partwise.Tempo(
                tempo.beat or Fraction(1, 4),
                float(tempo.per_minute),
                tempo.words,
                float(tempo.up_to),
                tempo.size,
                (tempo.x - spans[number][0]) / space,
                (system.staves[0].lines[0] - tempo.base) / space,
            )


def _write_octaves(bars: Sequence[partwise.Bar]) -> None:
    """Write an octave sign where the one wanted differs from the one running on its staff.

    What the page does not show, such as a gap in a second voice, says nothing about the sign.
    """
    running: dict[int, int] = {}
    for bar in bars:
        if bar.piece:
            running.clear()
        for voice in bar.voices.values():
            for place, sound in enumerate(voice):
                if sound.grace or sound.hidden:
                    continue
                wanted = sound.octave or 0
                if wanted == running.get(sound.staff, 0):
                    voice[place] = replace(sound, octave=None)
                else:
                    running[sound.staff] = wanted


def _pass_clefs(state: _State, slot: int, waiting: list[ClefSign], x: float) -> Clef | None:
    """Put in force the clefs a staff prints left of ``x``: the new clef, None when none is new.

    ``waiting`` are the staff's clefs of the line not passed yet, from the left.
    """
    running = state.running
    while waiting and waiting[0].x < x:
        clef = waiting.pop(0)
        running.middles[slot] = clef.middle
        running.clefs[slot] = clef.clef
    current = running.clefs.get(slot, Clef.TREBLE)
    if state.told_clefs.get(slot) == current:
        return None
    return current


def _open_clef(
    state: _State, slot: int, waiting: list[ClefSign], first: float, bar: partwise.Bar
) -> None:
    """Write the clef a staff's bar begins with, when it is not the one written last.

    ``first`` is where the bar's first note stands, on any staff: a staff whose bar is empty has
    its clef too. A staff the first lines leave out has, from the start, the clef it first shows.
    """
    clef = _pass_clefs(state, slot, waiting, first)
    if clef is None:
        return
    told_in = bar if slot in state.told_clefs or state.begun is None else state.begun
    told_in.clefs[slot + 1] = clef
    state.told_clefs[slot] = clef


def _pitch_staff(
    state: _State,
    where: tuple[System, dict[int, list[ClefSign]], _Extras],
    staff_index: int,
    entries: list[tuple[int, Chord]],
    pitches: dict[int, tuple[tuple[Pitch, int], ...]],
    open_bar: bool = False,
) -> None:
    """Give each note of a staff's bar its pitch: its clef, its key and the accidentals before.

    In a bar whose lines leave the staves open, as editions of old music have it, an accidental
    is for its note and the same note right after it, over the bar line too, and for no other.
    """
    system, waiting, extras = where
    running = state.running
    memory: dict[int, int] = {}
    said: dict[int, tuple[int, float]] = {}
    slot = state.slots[staff_index]
    carried = state.carried.get(slot, {})
    staff = system.staves[staff_index]
    if staff.rhythm:
        _pitchless(entries, pitches)
        return
    for number, chord in entries:
        clef = _pass_clefs(state, slot, waiting[staff_index], chord.x)
        if clef is not None:
            extras.clefs[number] = clef
            state.told_clefs[slot] = clef
        middle = running.middles.get(slot, 34)
        if chord.rest is not None:
            top = (staff.lines[2] - chord.rest.box.top) / staff.space
            place = place_given(top, chord.value)
            extras.rests[number] = Pitch.from_diatonic(middle + place)
        if open_bar:
            memory = _just_before(carried, number, entries, pitches)
        elif carried and chord.x <= entries[0][1].x + 1.5 * system.space:
            for head in chord.heads:
                line = middle + head.position
                if head.alter is None and line in carried:
                    memory[line] = carried[line]
        fifths = running.fifths.get(slot, 0)
        found = [pitch_of(head, staff, middle, fifths, memory) for head in chord.heads]
        for place, pitch in enumerate(found):
            alter = _held_alter(extras.joins, (number, place), entries, pitches)
            found[place] = pitch if alter is None else replace(pitch, alter=alter)
        extras.reminders.update((number, at) for at in _reminding(chord, found, fifths, said))
        shift = extras.shifts.get(number)
        raised = ((_raised(pitch, shift), place) for place, pitch in enumerate(found))
        pitches[number] = tuple(sorted(raised, key=lambda pair: pair[0].midi))


def _reminding(
    chord: Chord, pitches: Sequence[Pitch], fifths: int, said: dict[int, tuple[int, float]]
) -> list[int]:
    """Which heads of a chord have a sign that only reminds (see :func:`_reminds`)."""
    return [
        place
        for place, (head, pitch) in enumerate(zip(chord.heads, pitches, strict=True))
        if _reminds(head, pitch, fifths, said)
    ]


def _reminds(head: Head, pitch: Pitch, fifths: int, said: dict[int, tuple[int, float]]) -> bool:
    """Whether a head has a sign that its key and the signs before it in the bar make needless.

    ``said`` is what those signs say and where the note of each is, by staff line, and is brought
    up to date. Two voices' heads on one spot have one sign between them, which reminds of nothing.
    """
    if head.alter is None:
        return False
    line, box = pitch.octave * 7 + pitch.step, head.glyph.box
    before, at = said.get(line, (Key(fifths).alteration(pitch.step), -box.width))
    said[line] = pitch.alter, box.left
    return before == pitch.alter and box.left - at >= box.width


def _just_before(
    carried: dict[int, int],
    number: int,
    entries: list[tuple[int, Chord]],
    pitches: dict[int, tuple[tuple[Pitch, int], ...]],
) -> dict[int, int]:
    """The alterations of the chord before one on its staff, by staff line."""
    order = [each for each, _ in entries]
    place = order.index(number)
    if place == 0:
        return dict(carried)
    return {p.octave * 7 + p.step: p.alter for p, _ in pitches.get(order[place - 1], ())}


def _held_alter(
    joins: Joins,
    end: tuple[int, int],
    entries: list[tuple[int, Chord]],
    pitches: dict[int, tuple[tuple[Pitch, int], ...]],
) -> int | None:
    """The alteration a tie brings to a note of the same bar; None for a note not tied to.

    What another voice printed on the line since then does not change it. A sign before a head
    that two voices share is the other voice's.
    """
    begun = joins.tied.get(end)
    if begun is None:
        return None
    mine = next(chord for number, chord in entries if number == end[0])
    head = mine.heads[end[1]]
    shared = any(
        chord is not mine
        and any(other.position == head.position for other in chord.heads)
        and abs(chord.x - mine.x) < 0.5 * head.glyph.box.width
        for _number, chord in entries
    )
    if head.alter is not None and not shared:
        return None
    return next((p.alter for p, place in pitches.get(begun[0], ()) if place == begun[1]), None)


def _pitchless(
    entries: list[tuple[int, Chord]], pitches: dict[int, tuple[tuple[Pitch, int], ...]]
) -> None:
    """The notes of a staff of one line: middle C, as LilyPond's manual writes such a staff."""
    for number, chord in entries:
        pitches[number] = tuple((Pitch(0, 0, 4), place) for place in range(len(chord.heads)))


def _tied_alterations(
    by_staff: list[list[tuple[int, Chord]]],
    pitches: dict[int, tuple[tuple[Pitch, int], ...]],
    ties: frozenset[tuple[int, int]],
) -> dict[int, dict[int, int]]:
    """For each staff, the alterations of the notes tied out of the bar, by staff line.

    The note a tie ends at carries the accidental of the first, a natural too: the next bar
    prints none. The tie of the last note on its line goes out of the bar.
    """
    found: dict[int, dict[int, int]] = {}
    for staff_index, entries in enumerate(by_staff):
        carried: dict[int, int] = {}
        for number, _chord in sorted(entries, key=lambda entry: entry[1].x):
            for pitch, place in pitches.get(number, ()):
                line = pitch.octave * 7 + pitch.step
                if (number, place) in ties:
                    carried[line] = pitch.alter
                else:
                    carried.pop(line, None)
        found[staff_index] = carried
    return found


def _raised(pitch: Pitch, octaves: int | None) -> Pitch:
    return pitch if not octaves else Pitch(pitch.step, pitch.alter, pitch.octave + octaves)


@dataclass(frozen=True, slots=True)
class _Staff:
    """One staff's voices in a bar and its grace notes, and whether the bar's times are sure."""

    index: int
    lanes: list[Lane]
    graces: Entries
    sure: bool


def _sounding(
    chord: Chord,
    number: int,
    made: tuple[dict[int, tuple[tuple[Pitch, int], ...]], _Extras],
    staff: int,
) -> partwise.Sounding:
    pitches, extras = made
    joins, marks = extras.joins, extras.marks
    pairs = pitches.get(number, ())
    ties = tuple((number, place) in joins.ties for _, place in pairs)
    reminders = tuple((number, place) in extras.reminders for _, place in pairs)
    fingers = {(n, h): (finger, below) for n, h, finger, below in marks.fingers}
    given = tuple(fingers.get((number, place)) for _, place in pairs)
    signs = [name for n, name in marks.scripts if n == number]
    for name, open_ties in (("laissez-vibrer", joins.ringing), ("repeat-tie", joins.resumed)):
        signs += [name] if number in open_ties else []
    return partwise.Sounding(
        length=chord.length,
        pitches=tuple(pitch for pitch, _ in pairs),
        ties=ties if any(ties) else (),
        tie_sides=tuple(joins.tie_sides.get((number, place), 0) for _, place in pairs),
        reminders=reminders if any(reminders) else (),
        tuplet=chord.ratio,
        tuplet_start=chord.opens,
        tuplet_stop=chord.closes,
        around=chord.around,
        around_start=chord.opens_around,
        around_stop=chord.closes_around,
        chord=extras.before + number + 1,
        marks=tuple(sorted(signs)),
        marks_below=tuple(sorted(name for n, name in marks.scripts_below if n == number)),
        mark_spots=tuple((name, x, y) for n, name, x, y in marks.spots if n == number),
        arpeggio=next(((way, on) for n, way, on in marks.arpeggios if n == number), ("", False)),
        trill_line=" ".join(sorted((e for n, e in marks.trills.ends if n == number), reverse=True)),
        line_words=next((t.text for n, t in extras.words.lines.begun if n == number), ""),
        line_ends=number in extras.words.lines.ended,
        dynamic=next((text for n, text in marks.dynamics if n == number), ""),
        dynamic_above=number in marks.dynamics_above,
        hairpin=next((kind for n, kind in marks.hairpins if n == number), ""),
        hairpin_above=number in marks.hairpins_above,
        dynamic_at=next(
            ((right, down) for n, right, down in marks.dynamic_spots if n == number), None
        ),
        hairpin_at=next((down for n, down in marks.hairpin_spots if n == number), None),
        pedal=next((kind for n, kind in marks.pedals if n == number), ""),
        fingers=given if any(given) else (),
        more_fingers=tuple((text, below) for n, text, below in marks.more_fingers if n == number),
        words=tuple(
            (text, below) for n, text, below, _look in extras.words.at_notes if n == number
        ),
        word_looks=tuple(look for n, _text, _below, look in extras.words.at_notes if n == number),
        lyrics=extras.lyrics.get(number, ()),
        sung_under=extras.first_verses.get(chord.staff),
        octave=extras.shifts.get(number, 0),
        strokes=chord.strokes,
        tremolo_pair=chord.pair,
        staff=staff + 1,
        group=chord.group,
        clef=extras.clefs.get(number),
        stem=chord.stem,
        height=extras.rests.get(number),
    )


def _grace(
    chord: Chord,
    number: int,
    made: tuple[dict[int, tuple[tuple[Pitch, int], ...]], _Extras],
    staff: int,
) -> partwise.Sounding:
    return replace(
        _sounding(chord, number, made, staff),
        length=Fraction(0),
        shown=Duration(chord.value, chord.dots),
        tuplet=None,
        tuplet_start=False,
        tuplet_stop=False,
        around=None,
        around_start=False,
        around_stop=False,
        grace=True,
        grace_slash=chord.slashed,
        octave=None,
        group=-1,
    )


def _write_staff(
    state: _State,
    where: tuple[Page, System, partwise.Bar],
    staff: _Staff,
    made: tuple[dict[int, tuple[tuple[Pitch, int], ...]], _Extras],
    length: Fraction,
) -> None:
    page, _system, bar = where
    slot = state.slots[staff.index]
    entries = [entry for lane in staff.lanes for entry in lane.entries]
    chords = [c for _, c in entries]
    if not staff.sure:
        state.unsolved.append(Unsolved(len(state.part.bars) + 1, slot, page.number))
    before: dict[int, list[tuple[int, Chord]]] = {}
    after: list[tuple[int, Chord]] = []
    for grace in staff.graces:
        later = [c for c in chords if c.x > grace[1].x]
        if later:
            first = min(later, key=lambda c: c.x)
            before.setdefault(id(first), []).append(grace)
        elif chords:
            after.append(grace)
    last = max(chords, key=lambda c: c.x) if chords else None
    voices: dict[str, list[partwise.Sounding]] = {}
    for place, lane in enumerate(staff.lanes):
        whole = lane.whole
        sounds: list[partwise.Sounding] = []
        for number, chord in lane.entries:
            # among a tuplet's notes, a grace note is in it
            inside = None if chord.opens else chord.ratio
            around = None if chord.opens_around else chord.around
            sounds.extend(
                replace(
                    _grace(c, n, made, slot),
                    tuplet=inside or around,
                    around=around if inside else None,
                )
                for n, c in before.get(id(chord), [])
            )
            sound = _sounding(chord, number, made, state.slots[chord.staff])
            sounds.append(replace(sound, length=length, whole_bar=True) if whole else sound)
            if chord is last:
                sounds.extend(_grace(c, n, made, slot) for n, c in after)
        if not whole:  # the rest of a whole bar is as long as the bar, and leaves no gap
            sounds = _with_hidden_rests(sounds, lane.gaps)
        voices[str(2 * slot + place + 1 if place < 2 else 100 + 4 * slot + place)] = sounds
    signs = {made[1].before + n + 1 for n, chord in entries if again.is_part(chord)}
    bar.voices.update(again.said_again(voices, signs))


_Notes = list[tuple[list[partwise.Sounding], int]]
"""Notes, each as the bar's voice that holds it and its place there."""


def _beamed(bars: Sequence[partwise.Bar]) -> dict[tuple[str, int], _Notes]:
    """The notes of each beam of a system, by the voice and the number of the beam."""
    joined: dict[tuple[str, int], _Notes] = {}
    for bar in bars:
        for name, sounds in bar.voices.items():
            for place, sound in enumerate(sounds):
                if sound.group >= 0:
                    joined.setdefault((name, sound.group), []).append((sounds, place))
    return joined


def _hold_voices(state: _State, bars: Sequence[partwise.Bar], found: Found) -> None:
    """Keep a beam that runs on over a bar line in the voice it began in.

    The voices of a bar are numbered from the top, so a note above a beam's second part gives
    that part another number than its first: the two then change numbers in that bar.
    """
    open_beams = {name: found.from_before for name in state.cut_beams}
    for bar in bars:
        for name, groups in open_beams.items():
            goes_on = [
                other
                for other, sounds in bar.voices.items()
                if _slot(other) == _slot(name) and any(sound.group in groups for sound in sounds)
            ]
            if goes_on and name not in goes_on:
                moved = bar.voices.pop(goes_on[0])
                if name in bar.voices:
                    bar.voices[goes_on[0]] = bar.voices[name]
                bar.voices[name] = moved
        open_beams = {
            name: frozenset(sound.group for sound in sounds if sound.group >= 0)
            for name, sounds in bar.voices.items()
        }


def _slot(name: str) -> int:
    """The staff of the part that a voice of a bar is on, by the number it was given."""
    number = int(name)
    return (number - 1) // 2 if number < 100 else (number - 100) // 4


def _mark_beams(state: _State, bars: Sequence[partwise.Bar], found: Found) -> None:
    """Mark the first and the last note of each beam of a system's voices.

    A beam may run on over a rest, a bar line or the end of a line of music, so its notes need
    not follow one another.
    """
    _hold_voices(state, bars, found)
    joined = _beamed(bars)
    for (name, group), notes in joined.items():
        if group in found.from_before:
            notes[:0] = state.cut_beams.pop(name, [])
    state.cut_beams = {
        name: notes for (name, group), notes in joined.items() if group in found.to_next
    }
    for notes in joined.values():
        for sounds, place in notes:
            sounds[place] = replace(sounds[place], beam="")
        if len(notes) > 1:
            for (sounds, place), mark in ((notes[0], "begin"), (notes[-1], "end")):
                sounds[place] = replace(sounds[place], beam=mark)


def _with_hidden_rests(
    sounds: list[partwise.Sounding], gaps: Sequence[Sequence[Gap]]
) -> list[partwise.Sounding]:
    """A voice that stops short of the bar, with its unprinted rests put back where they fall."""
    made: list[partwise.Sounding] = []
    notes = iter(sounds)
    for gap in gaps[:-1]:
        made.extend(_hidden(gap))
        while True:
            sound = next(notes)
            made.append(sound)
            if not sound.grace:
                break
    made.extend(notes)
    made.extend(_hidden(gaps[-1]))
    return made


def _hidden(gaps: Sequence[Gap]) -> list[partwise.Sounding]:
    return [
        partwise.Sounding(
            length=gap.length,
            hidden=True,
            tuplet=gap.ratio,
            tuplet_start=gap.opens,
            tuplet_stop=gap.closes,
        )
        for gap in gaps
    ]


def _boundary_at(system: System, edge: float) -> Boundary | None:
    for boundary in system.boundaries:
        if (boundary.left + boundary.right) / 2 == edge:
            return boundary
    return None


def _is_signed(boundary: Boundary | None) -> bool:
    """Whether a repeat sign, a double bar or a final bar stands here, not a plain bar line."""
    return boundary is not None and (boundary.count > 1 or boundary.thick)


def _bar_line(state: _State, system: System, found: Found, bar: partwise.Bar, edge: float) -> None:
    if state.repeat_next:
        bar.repeat_start = True
        state.repeat_next = False
    boundary = _boundary_at(system, edge)
    if boundary is None:
        return
    if boundary.count == 2:
        bar.style = "light-heavy" if boundary.thick else "light-light"
    if boundary.heavy == 2:
        bar.style = "heavy-heavy"  # ``:..:``, one repeat's end and the next one's start
    reach = 1.5 * system.space
    for dot in found.repeat_dots:
        if 0 <= boundary.left - dot.box.middle_x <= reach:
            bar.repeat_end = True
        elif 0 <= dot.box.middle_x - boundary.right <= reach:
            state.repeat_next = True


def _join_cut(state: _State, bar: partwise.Bar, boundary: Boundary | None) -> None:
    """Say whether ``bar``, just read, is the rest of the bar before, which a sign cuts in two.

    A repeat sign or a double bar may stand inside a bar (a repeat that begins on the upbeat):
    both parts are short, as long together as the time signature printed says. A line of the
    page may also end inside a bar, with no bar line at all where others end with one: the bar
    goes on in the next line, however long it is (a cadenza). Between two lines the sign of two
    repeats, one ending and one beginning, is drawn half on each: LilyPond's ``:..:``.
    """
    if state.begun is not bar:
        _join_to(state, bar, state.part.bars[-1])
    may_go_on = state.printed_time and not (bar.pickup or bar.continues or state.after_short)
    state.cut = state.short if may_go_on else None
    beats, value, _symbol = state.running.time
    less = _bar_length(bar) < Fraction(beats, value)
    state.after_short = less and not (bar.pickup or bar.continues)
    state.closed = None if boundary is None else not _is_signed(boundary)
    state.barred = state.barred or boundary is not None


def _join_to(state: _State, bar: partwise.Bar, before: partwise.Bar) -> None:
    beats, value, _symbol = state.running.time
    measure = Fraction(beats, value)
    if state.closed is None:
        if state.barred and bar.time is None:
            before.style = "none"
            bar.continues = _bar_length(before) != measure
        return
    if state.short is not None and state.printed_time and bar.time is None:
        if all(sound.hidden for voice in before.voices.values() for sound in voice):
            before.voices["1"] = _hidden([Gap(measure - state.short)])  # an empty bar makes room
            state.cut = measure - state.short
        whole = state.cut is not None and state.cut + state.short == measure
        bar.continues = whole and (not state.closed or bar.repeat_start)
    if bar.new_line and bar.repeat_start and before.repeat_end:
        before.style = "heavy-heavy"


def _bar_length(bar: partwise.Bar) -> Fraction:
    """How long a bar is: its longest voice."""
    voices = [[s.length - s.over for s in voice if not s.grace] for voice in bar.voices.values()]
    return max((sum(lengths, Fraction(0)) for lengths in voices), default=Fraction(0))
