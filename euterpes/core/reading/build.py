"""The score of a page of symbols, written out as MusicXML.

Each system's regions between bar lines become bars; each staff's chords of a bar are sorted into
voices that fill it, given their pitches, and written through the program's own partwise writer.
"""

from __future__ import annotations

from collections import Counter
from collections.abc import Sequence
from dataclasses import dataclass, field, replace
from fractions import Fraction
from itertools import pairwise, product

from euterpes.core.duration import Duration
from euterpes.core.importers import partwise
from euterpes.core.model import Clef
from euterpes.core.pitch import Key, Pitch
from euterpes.core.reading import arranging, names
from euterpes.core.reading.curves import Joins, read_joins
from euterpes.core.reading.marks import Marks, read_marks
from euterpes.core.reading.metre import MOST_BARS, cuts
from euterpes.core.reading.notes import Chord, Found
from euterpes.core.reading.notes import read_chords as _read_chords
from euterpes.core.reading.page import Page, Word
from euterpes.core.reading.rhythm import (
    RATIOS,
    UNNUMBERED,
    borrowed,
    by_stems,
    dealt,
    interlocked,
    numbered,
    repeated,
    short_bar,
    timeline,
    unnumbered,
    voices,
)
from euterpes.core.reading.signatures import (
    ClefSign,
    Running,
    Signs,
    pitch_of,
    read_signs,
    regions,
)
from euterpes.core.reading.slurs import Slurs
from euterpes.core.reading.staves import Boundary, System, find_systems, nearest
from euterpes.core.reading.words import (
    SystemWords,
    held_chords,
    lyric_fonts,
    read_header,
    read_words,
)


@dataclass(frozen=True, slots=True)
class Unsolved:
    """A bar whose notes could not be sorted into voices that fill it.

    Attributes:
        bar: The bar's number in the piece, from 1.
        staff: Which staff, from 0.
        page: Which page, from 0.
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
    return heads >= 5 or (clef and notes)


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
    open_octaves: dict[int, int] = field(default_factory=dict)
    written_octave: dict[int, int] = field(default_factory=dict)
    repeat_next: bool = False
    header: dict[str, str] = field(default_factory=dict)
    hyphened: dict[tuple[int, int], bool] = field(default_factory=dict)
    sung: frozenset[tuple[str, float]] = frozenset()  # the fonts of the lyrics, with their sizes
    sheet: partwise.Sheet | None = None
    last_page: int | None = None
    last_bottom: float = 0.0
    carried: dict[int, dict[int, int]] = field(default_factory=dict)
    offset: int = 0  # the part's staff that the system being read begins with
    hairpins: frozenset[int] = frozenset()  # the staves where one goes on into the next line
    numbered: set[int] = field(default_factory=set)  # the sizes of the tuplets numbered so far
    opening: tuple[int, int] | None = None  # a score begun and not yet written: its number, staves
    begun: partwise.Bar | None = None  # the score's first bar
    short: Fraction | None = None  # the length of the bar just read, when shorter than its measure
    cut: Fraction | None = None  # the same of the bar before it, when its rest may follow
    after_short: bool = False  # whether that bar was short with no reason: so may any other be
    closed: bool | None = None  # whether a plain line closed that bar; None when no line did
    barred: bool = False  # whether the score has printed a bar line so far
    slurs: Slurs = field(default_factory=Slurs)  # those of the whole file so far


def read_score(pages: Sequence[Page]) -> tuple[bytes, tuple[Unsolved, ...]]:
    """The music of these pages as MusicXML, and the bars that could not be solved.

    A file that prints another score after the first (a song, then its flute part) is written
    as one piece after another, as a book is; a system whose staves two places fit equally
    well is read all the same and its bars are returned as unsolved, so that it is flagged.

    A piece with no time signature (a hymn) whose bars are all of one length is read again in
    the metre that they show.

    Raises:
        ValueError: If the pages hold no music that can be read: no staves, or no bars.
    """
    state = _read_pages(pages, _State())
    metre = _shown_metre(state)
    if metre is not None:
        state = _read_pages(pages, _State(running=Running(time=metre)))
    return partwise.to_musicxml([state.part], state.header, state.sheet), tuple(state.unsolved)


def _shown_metre(state: _State) -> tuple[int, int, str] | None:
    """The metre of a piece that prints none, by its bar lines; None when they do not tell.

    Nine bars of ten have to be of one length: one read without its metre may be read wrongly.
    """
    bars = state.part.bars
    if state.printed_time or not state.barred or any(bar.piece for bar in bars):
        return None
    lengths = Counter(_bar_length(bar) for bar in bars)
    length, count = lengths.most_common(1)[0]
    if len(bars) < 4 or count < 0.9 * len(bars):
        return None
    value = 4 if (length * 4).denominator == 1 else 8
    beats = length * value
    if length == 1 or beats.denominator != 1 or beats == 0:
        return None
    return int(beats), value, ""


def _read_pages(pages: Sequence[Page], state: _State) -> _State:
    """Read the pages into the state's part, and return the state at their end."""
    laid = [(page, find_systems(page)) for page in pages]
    state.sheet = _sheet([(page, systems) for page, systems in laid if systems])
    state.sung = lyric_fonts(laid)
    every = [(page, system) for page, systems in laid for system in systems]
    placed = arranging.place_systems(every)
    places = iter(placed)
    kept = state.part
    kept.staves = max((len(system.staves) for _, system in every), default=0)
    scores = arranging.widths(every, placed)
    piece = -1
    for page, systems in laid:
        if systems and not state.header:
            state.header = read_header(page, systems)
        for index in range(len(systems)):
            place = next(places)
            if place.piece != piece:
                piece = place.piece
                _end_score(state)
                state = _next_score(state, kept, scores[piece], piece)
            state.offset = place.offset
            before = len(kept.bars)
            _read_system(state, page, systems, index)
            _start_score(state, kept, before)
            if place.flagged:
                state.unsolved += [
                    Unsolved(number, place.offset, page.number)
                    for number in range(before + 1, len(kept.bars) + 1)
                ]
    if not kept.bars:
        raise ValueError("no music was found on these pages")
    _end_score(state)
    state.slurs.write(kept.bars)
    return state


def _end_score(state: _State) -> None:
    """A score that prints bar lines but none after its last bar ends with no line there."""
    if state.barred and state.closed is None and not state.part.bars[-1].style:
        state.part.bars[-1].style = "none"


def _next_score(state: _State, part: partwise.Part, staves: int, piece: int) -> _State:
    """The state at the start of a score of the file: what is carried from bar to bar is new."""
    fresh = _State(
        part=part,
        unsolved=state.unsolved,
        header=state.header,
        sung=state.sung,
        sheet=state.sheet,
        last_page=state.last_page,
        last_bottom=state.last_bottom,
        slurs=state.slurs,
    )
    fresh.opening = (piece, staves)
    if piece == 0:
        fresh.running = state.running  # the metre to begin in, when the page prints none
    return fresh


def _start_score(state: _State, part: partwise.Part, before: int) -> None:
    """Mark the first bar made since a score began as its start, with the staves it has."""
    if state.opening is None or len(part.bars) <= before:
        return
    piece, staves = state.opening
    bar = part.bars[before]
    bar.staves = staves
    bar.piece = piece > 0
    state.opening = None


def _sheet(laid: list[tuple[Page, list[System]]]) -> partwise.Sheet | None:
    """The sheet the pages were set on: its size, staff size and margins, from what is drawn."""
    if not laid:
        return None
    first, systems = laid[0]
    tops: list[float] = []
    bottoms: list[float] = []
    for page, _ in laid:
        boxes = [g.box for g in page.glyphs] + [w.box for w in page.words]
        boxes += [stroke.box for stroke in page.strokes]
        tops += [box.top for box in boxes]
        bottoms += [box.bottom for box in boxes]
    every = [system for _, found in laid for system in found]
    left = min(system.left for system in every)
    right = first.width - max(system.right for system in every)
    top = min(min(tops), 15.0) if tops else 15.0
    bottom = min(15.0, max(5.0, first.height - max(bottoms))) if bottoms else 15.0
    return partwise.Sheet(first.width, first.height, systems[0].space, (top, bottom, left, right))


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


def _widths(system: System, spans: list[tuple[float, float]], bars: list[partwise.Bar]) -> None:
    """Each bar's width: from the bar line before it (or the staves' left end) to its own."""
    before = system.left
    for (_left, right), bar in zip(spans, bars, strict=True):
        edge = system.right if right > system.right else right
        bar.width = edge - before
        before = edge


def _read_system(state: _State, page: Page, systems: list[System], index: int) -> None:
    system = systems[index]
    found = _read_chords(page, systems, index)
    signs = read_signs(page, systems, index, found)
    joins = read_joins(page, systems, index, found)
    numbers = _tuplet_words(page, systems, index, found.usual)
    state.numbered.update(int(word.text) for words in numbers.values() for word in words)
    marks = read_marks(page, systems, index, found, state.hairpins)
    state.hairpins = marks.unfinished
    taken = {w for staff in numbers.values() for w in staff} | set(marks.taken)
    held = held_chords(found, joins)
    places = marks.dynamic_places
    words = read_words(page, systems, index, found, taken, held, state.sung, places)
    extras = _extras(state, (joins, numbers, marks, words), found)
    spans = regions(system, found)
    if not spans:
        return
    spans = _by_metre(state, system, (found, signs, extras), spans)
    spans = _with_empty_bars(system, signs, spans)
    waiting = {
        staff: [clef for clef in signs.clefs if clef.staff == staff]
        for staff in range(len(system.staves))
    }
    first_bar = True
    made: list[partwise.Bar] = []
    for number, (left, right) in enumerate(spans):
        first = min((c.x for c in found.chords if left <= c.x < right), default=right)
        if number == 0:
            left = system.left - 12 * system.space
        bar = _read_region(
            state, page, system, (found, signs, extras), waiting, (left, right, first)
        )
        _tempo_of(bar, extras.words, spans, number)
        if first_bar:
            first_bar = False
            bar.repeat_start = bar.repeat_start or _opens_with_repeat(system, found, first)
            _begin_line(state, page, system, bar)
        _join_cut(state, bar, _boundary_at(system, right))
        made.append(bar)
        state.part.bars.append(bar)
    _mark_beams(state, made, found)
    if state.sheet is not None:
        _widths(system, spans, made)


def _with_empty_bars(
    system: System, signs: Signs, spans: list[tuple[float, float]]
) -> list[tuple[float, float]]:
    """The regions of a system with its empty bars: two bar lines and nothing at all between.

    Such a bar holds no note and no rest, only a word or a segno over the staff (the *Da Capo*
    after an ending). One that holds a signature is not a bar but the signature's own place.
    """
    ends = [(b.left + b.right) / 2 for b in system.boundaries]
    placed = [sign.x for sign in signs.clefs] + [sign.x for sign in signs.times]
    placed += [sign.x for sign in (*signs.keys, *signs.staff_keys)]
    empty = [
        (left, right)
        for left, right in pairwise(ends)
        if left > spans[0][0]
        and right - left > 3 * system.space
        and not any(begin < right and left < end for begin, end in spans)
        and not any(left <= x < right for x in placed)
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
    before: int = 0
    """How many chords the lines before hold."""


def _lyrics_of(
    state: _State, words: SystemWords, found: Found
) -> dict[int, tuple[tuple[int, str, str, bool], ...]]:
    """The syllables of a system by chord, a hyphen left open by the line before closing here."""
    by_verse: dict[tuple[int, int], list[tuple[int, str, str, bool]]] = {}
    for syllable in words.syllables:
        key = (found.chords[syllable.chord].staff + state.offset, syllable.verse)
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
                count = sign.octaves or state.open_octaves.get(chord.staff + state.offset, 0)
                if count:
                    shifts[number] = count
                break
    state.open_octaves = {
        sign.staff + state.offset: sign.octaves
        or state.open_octaves.get(sign.staff + state.offset, 0)
        for sign in marks.octaves
        if sign.open
    }
    before = state.slurs.chords
    state.slurs.add_line(joins.slurs, len(found.chords))
    lyrics = _lyrics_of(state, words, found)
    return _Extras(joins, numbers, marks, shifts, words, lyrics, before=before)


def _tuplet_words(
    page: Page, systems: list[System], index: int, usual: float
) -> dict[int, list[Word]]:
    """The tuplet numbers of a system, by staff: italic digits set small."""
    found: dict[int, list[Word]] = {}
    for word in page.words:
        if not (word.text.isdigit() and word.italic and int(word.text) in RATIOS):
            continue
        if word.size > 0.6 * usual or _in_a_text(word, page.words):
            continue
        place = nearest(systems, word.box.middle_x, word.box.middle_y)
        if place is not None and place[0] == index:
            found.setdefault(place[1], []).append(word)
    return found


def _in_a_text(word: Word, words: Sequence[Word]) -> bool:
    """Whether letters follow a number on its line, as in "2 Ped.": it counts no notes then."""
    box, gap = word.box, word.box.height
    return any(
        other.text[:1].isalpha()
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


def _can_be_sorted(
    chords: Sequence[Chord], measure: Fraction, middle_y: float, space: float
) -> bool:
    """Whether a staff's chords of a bar can be sorted into voices by any of the readings."""
    return (
        voices(chords, measure, middle_y, loose=True, space=space) is not None
        or dealt(chords, measure, space, {}) is not None
    )


def _lent(
    chords: list[Chord],
    numbers: dict[int, list[Word]],
    staff_index: int,
    span: tuple[System, float, float, Fraction],
) -> list[Chord]:
    """A staff's chords, its beamed threes under another staff's tuplet number made triplets.

    Kept only when that lets the bar be sorted into voices.
    """
    system, left, right, measure = span
    others = [
        word
        for other, found in numbers.items()
        if other != staff_index
        for word in found
        if left <= word.box.middle_x < right
    ]
    trial = borrowed(chords, others)
    middle_y = system.staves[staff_index].lines[2]
    if trial != chords and _can_be_sorted(trial, measure, middle_y, system.space):
        return trial
    return chords


def _counted(
    by_staff: list[list[tuple[int, Chord]]],
    numbers: dict[int, list[Word]],
    system: System,
    span: tuple[float, float, Fraction],
) -> list[list[tuple[int, Chord]]]:
    """Each staff's notes of a bar without graces, those under a tuplet's number given a ratio.

    A staff whose notes already fill the bar as they stand keeps them: a small italic digit
    there is a fingering.
    """
    left, right, measure = span
    plain: list[list[tuple[int, Chord]]] = []
    for staff_index, entries in enumerate(by_staff):
        mine = [entry for entry in entries if not entry[1].small]
        chords = [c for _, c in mine]
        words = [word for word in numbers.get(staff_index, []) if left <= word.box.middle_x < right]
        middle_y = system.staves[staff_index].lines[2]
        if not words and voices(chords, measure, middle_y) is None:
            chords = _lent(chords, numbers, staff_index, (system, left, right, measure))
        if words and voices(chords, measure, middle_y) is None:
            trial = numbered(chords, words, system.space)
            if voices(trial, measure, middle_y) is None:
                longer = numbered(chords, words, system.space, several=True)
                if voices(longer, measure, middle_y) is not None:
                    trial = longer
            if voices(trial, measure, middle_y) is None:
                trial = repeated(trial, measure, middle_y, system.space)
            # A digit that is a fingering makes tuplets that leave the bar unsolved, when the
            # notes as they stand could be dealt into voices.
            if _can_be_sorted(trial, measure, middle_y, system.space) or not _can_be_sorted(
                chords, measure, middle_y, system.space
            ):
                chords = trial
        plain.append([(n, c) for (n, _), c in zip(mine, chords, strict=True)])
    return plain


def _at_home(
    by_staff: list[list[tuple[int, Chord]]],
    extras: _Extras,
    system: System,
    span: tuple[float, float, Fraction],
) -> list[list[tuple[int, Chord]]]:
    """Each staff's notes of a bar, those of a beam that joins two staves all on one of them.

    Such a beam is one voice's. It is counted with the staff where that lets the most staves of
    the bar be sorted into voices; when both do, where its first note stands.
    """
    staves: dict[int, list[int]] = {}
    for _, chord in sorted((e for each in by_staff for e in each), key=lambda e: e[1].x):
        if chord.group >= 0 and not chord.small and chord.staff not in staves.get(chord.group, ()):
            staves.setdefault(chord.group, []).append(chord.staff)
    across = {group: found for group, found in staves.items() if len(found) > 1}
    if not across:
        return by_staff
    if len(across) <= _FEW_BEAMS:
        homes = [dict(zip(across, each, strict=True)) for each in product(*across.values())]
    else:
        homes = [{g: found[n] for g, found in across.items()} for n in (0, 1)]
    ways = [_gathered(by_staff, home) for home in homes]

    def solved(way: list[list[tuple[int, Chord]]]) -> int:
        """How many staves' notes can be sorted into voices this way."""
        plain = _counted(way, extras.numbers, system, span)
        return sum(
            not entries
            or _can_be_sorted([c for _, c in entries], span[2], staff.lines[2], system.space)
            for entries, staff in zip(plain, system.staves, strict=True)
        )

    return max(ways, key=solved)


_FEW_BEAMS = 4
"""Up to this many beams across staves in a bar, each is tried on either staff by itself."""


def _gathered(
    by_staff: list[list[tuple[int, Chord]]], homes: dict[int, int]
) -> list[list[tuple[int, Chord]]]:
    """Each staff's notes, those of the beams in ``homes`` on the staff given there."""
    found: list[list[tuple[int, Chord]]] = [[] for _ in by_staff]
    stems = {
        c.group: c.stem for entries in by_staff for _, c in entries if homes.get(c.group) == c.staff
    }
    for n, chord in (entry for entries in by_staff for entry in entries):
        home = chord.staff if chord.small else homes.get(chord.group, chord.staff)
        if home != chord.staff:  # the voice's side is that of its notes at home
            chord = replace(chord, stem=stems[chord.group])
        found[home].append((n, chord))
    return [sorted(entries, key=lambda entry: entry[1].x) for entries in found]


def _signed_bar(
    state: _State, signs: Signs, system: System, region: tuple[float, float]
) -> partwise.Bar:
    """A new bar, with the keys and the time that begin in ``region`` where they have changed.

    A key signature belongs to its staff. A staff follows the top staff's signature unless it
    prints another of its own, so one bar tells a key to every staff, or to one staff alone.
    """
    left, first = region
    running = state.running
    slots = range(state.offset, state.offset + len(system.staves))
    single = {slot for slot, staff in zip(slots, system.staves, strict=True) if staff.rhythm}
    for key in signs.keys:
        if left <= key.x < first:
            for slot in slots:
                running.fifths[slot] = 0 if slot in single else key.fifths
    for key in signs.staff_keys:
        if left <= key.x < first:
            running.fifths[key.staff + state.offset] = key.fifths
    for sign in signs.times:
        if left <= sign.x < first:
            running.time = (sign.numerator, sign.denominator, sign.symbol)
            state.printed_time = True
    bar = partwise.Bar()
    bar.rhythms.update(slot + 1 for slot in single - state.rhythms)
    state.rhythms |= single
    _tell_keys(state, bar, slots)
    if state.told_time != running.time:
        bar.time = running.time
        state.told_time = running.time
    return bar


def _tell_keys(state: _State, bar: partwise.Bar, slots: range) -> None:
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
    """The regions of a line that prints no bar line, cut into bars by the printed metre.

    A line with no bar line holds a whole number of bars of the time signature in force, and
    its notes begin a bar where the metre says. The line is cut there when its notes fill a
    whole number of bars in every staff; otherwise it is left as one region and so flagged.
    """
    found, signs, extras = read
    if system.boundaries or len(spans) != 1:
        return spans
    printed = signs.times[-1] if signs.times else None
    if printed is None and not state.printed_time:
        return spans  # no time signature has been printed: the metre is not known
    time = (printed.numerator, printed.denominator) if printed else state.running.time[:2]
    measure = Fraction(time[0], time[1])
    left, right = spans[0]
    entries = [_entries(found, extras, n, (left, right)) for n in range(len(system.staves))]
    total = max((sum((c.length for _, c in each), Fraction(0)) for each in entries), default=0)
    middles = [staff.lines[2] for staff in system.staves]
    for count in range(2, min(MOST_BARS, int(total / measure) + 1) + 1):
        plain = _counted(entries, extras.numbers, system, (left, right, count * measure))
        edges = cuts([[c for _, c in e] for e in plain], (count, measure), middles, system.space)
        if edges is not None:
            return list(pairwise([left, *edges, right]))
    return spans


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
    running = state.running
    bar = _signed_bar(state, signs, system, (left, first))
    state.begun = state.begun or bar
    measure = Fraction(running.time[0], running.time[1])
    by_staff: list[list[tuple[int, Chord]]] = []
    pitches: dict[int, tuple[tuple[Pitch, int], ...]] = {}
    for staff_index in range(len(system.staves)):
        entries = _entries(found, extras, staff_index, (left, right))
        _open_clef(state, staff_index + state.offset, waiting[staff_index], first, bar)
        _pitch_staff(state, (system, waiting, extras), staff_index, entries, pitches)
        by_staff.append(entries)
    state.carried = {
        staff + state.offset: lines
        for staff, lines in _tied_alterations(by_staff, pitches, extras.joins.ties).items()
    }
    span = (left, right, measure)
    plain = _counted(_at_home(by_staff, extras, system, span), extras.numbers, system, span)
    short = short_bar([[c for _, c in entries] for entries in plain], measure, system.space)
    length = short if short is not None else measure
    if short is not None and not state.part.bars:
        bar.pickup = True
    state.short = short
    if not any(by_staff):
        bar.voices["1"] = _hidden(measure)
    for staff_index, entries in enumerate(plain):
        graces = [entry for entry in by_staff[staff_index] if entry[1].small]
        staff = _Staff(staff_index, entries, graces)
        _write_staff(state, (page, system, bar), staff, (pitches, extras), length)
    _write_octaves(state, bar)
    _bar_line(state, system, found, bar, right)
    return bar


def _tempo_of(
    bar: partwise.Bar, words: SystemWords, spans: list[tuple[float, float]], number: int
) -> None:
    """Give the bar the tempo marks that stand in its region (the first holds those before it)."""
    for tempo in words.tempos:
        mine = number == 0 and tempo.x < spans[0][1]
        mine = mine or spans[number][0] <= tempo.x < spans[number][1]
        mine = mine or (number == len(spans) - 1 and tempo.x >= spans[-1][1])
        if mine and bar.tempo is None:
            bar.tempo = partwise.Tempo(
                tempo.beat or Fraction(1, 4), float(tempo.per_minute), tempo.words
            )


def _write_octaves(state: _State, bar: partwise.Bar) -> None:
    """Write an octave sign where the one wanted differs from the one running on its staff.

    What the page does not show, such as a gap in a second voice, says nothing about the sign.
    """
    for voice in bar.voices.values():
        for place, sound in enumerate(voice):
            if sound.grace or sound.hidden:
                continue
            wanted = sound.octave or 0
            staff = sound.staff - 1
            if wanted == state.written_octave.get(staff, 0):
                voice[place] = replace(sound, octave=None)
            else:
                state.written_octave[staff] = wanted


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
) -> None:
    """Give each note of a staff's bar its pitch: its clef, its key and the accidentals before."""
    system, waiting, extras = where
    running = state.running
    memory: dict[int, int] = {}
    slot = staff_index + state.offset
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
        if carried and chord.x <= entries[0][1].x + 1.5 * system.space:
            for head in chord.heads:
                line = middle + head.position
                if head.alter is None and line in carried:
                    memory[line] = carried[line]
        found = [
            (
                _raised(
                    pitch_of(head, staff, middle, running.fifths.get(slot, 0), memory),
                    extras.shifts.get(number),
                ),
                place,
            )
            for place, head in enumerate(chord.heads)
        ]
        pitches[number] = tuple(sorted(found, key=lambda pair: pair[0].midi))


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

    The note a tie ends at carries the accidental of the first: the next bar prints none.
    """
    found: dict[int, dict[int, int]] = {}
    for staff_index, entries in enumerate(by_staff):
        carried: dict[int, int] = {}
        last = max((chord.x for _, chord in entries), default=0.0)
        for number, chord in entries:
            if chord.x < last - 4.0:  # a tie out of the bar starts at one of its last chords
                continue
            for pitch, place in pitches.get(number, ()):
                if (number, place) in ties and pitch.alter != 0:
                    carried[pitch.octave * 7 + pitch.step] = pitch.alter
        found[staff_index] = carried
    return found


def _raised(pitch: Pitch, octaves: int | None) -> Pitch:
    return pitch if not octaves else Pitch(pitch.step, pitch.alter, pitch.octave + octaves)


@dataclass(frozen=True, slots=True)
class _Staff:
    """One staff's chords of a bar, each with its place in the system's list."""

    index: int
    plain: list[tuple[int, Chord]]
    graces: list[tuple[int, Chord]]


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
    fingers = {(n, h): (finger, below) for n, h, finger, below in marks.fingers}
    given = tuple(fingers.get((number, place)) for _, place in pairs)
    return partwise.Sounding(
        length=chord.length,
        pitches=tuple(pitch for pitch, _ in pairs),
        ties=ties if any(ties) else (),
        tuplet=chord.ratio,
        tuplet_start=chord.opens,
        tuplet_stop=chord.closes,
        chord=extras.before + number + 1,
        marks=tuple(sorted(name for n, name in marks.scripts if n == number)),
        dynamic=next((text for n, text in marks.dynamics if n == number), ""),
        hairpin=next((kind for n, kind in marks.hairpins if n == number), ""),
        pedal=next((kind for n, kind in marks.pedals if n == number), ""),
        fingers=given if any(given) else (),
        more_fingers=tuple((text, below) for n, text, below in marks.more_fingers if n == number),
        words=tuple(
            (text, below) for n, text, below, _style in extras.words.at_notes if n == number
        ),
        word_styles=tuple(
            style for n, _text, _below, style in extras.words.at_notes if n == number
        ),
        lyrics=extras.lyrics.get(number, ()),
        octave=extras.shifts.get(number, 0),
        strokes=chord.strokes,
        tremolo_pair=chord.pair,
        staff=staff + 1,
        group=chord.group,
        clef=extras.clefs.get(number),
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
        grace=True,
        grace_slash=chord.slashed,
        octave=None,
        group=-1,
    )


def _sorted(
    entries: list[tuple[int, Chord]],
    length: Fraction,
    middle_y: float,
    space: float,
    sizes: frozenset[int],
) -> tuple[list[list[Chord]] | None, list[tuple[int, Chord]], dict[int, list[Fraction]]]:
    """A bar's chords as voices: as they stand, with unprinted rests, or as tuplets unmarked.

    Only tuplets of ``sizes`` go unmarked.
    """
    chords = [c for _, c in entries]
    gaps: dict[int, list[Fraction]] = {}
    found = voices(chords, length, middle_y)
    if found is None:
        found = _loose(chords, length, middle_y, space, gaps)
    if found is None:
        found = dealt(chords, length, space, gaps)
    if found is not None and len(found) == 1:
        found = _parted(found[0], length, space, gaps)
    if found is not None:
        return found, entries, gaps
    second = unnumbered(chords, length, middle_y, sizes, space)
    if second is None:
        return None, entries, gaps
    entries = [(n, c) for (n, _), c in zip(entries, second, strict=True)]
    found = voices(second, length, middle_y)
    if found is None:
        found = _loose([c for _, c in entries], length, middle_y, space, gaps)
    if found is None:
        found = dealt(second, length, space, gaps)
    return found, entries, gaps


def _parted(
    line: list[Chord], length: Fraction, space: float, gaps: dict[int, list[Fraction]]
) -> list[list[Chord]]:
    """A line that fills the bar, as the two voices that take turns in it if there are two."""
    found = interlocked(line)
    plans = [_gaps(group, line, length, space) for group in found or []]
    if found is None or any(plan is None for plan in plans):
        return [line]
    gaps.update({place: plan for place, plan in enumerate(plans) if plan})
    return found


def _write_staff(
    state: _State,
    where: tuple[Page, System, partwise.Bar],
    staff: _Staff,
    made: tuple[dict[int, tuple[tuple[Pitch, int], ...]], _Extras],
    length: Fraction,
) -> None:
    page, system, bar = where
    slot = staff.index + state.offset
    entries = staff.plain
    chords = [c for _, c in entries]
    middle_y = system.staves[staff.index].lines[2]
    sizes = UNNUMBERED | state.numbered
    sorted_voices, entries, gaps = _sorted(entries, length, middle_y, system.space, sizes)
    chords = [c for _, c in entries]
    if sorted_voices is None:
        state.unsolved.append(
            Unsolved(len(state.part.bars) + 1, staff.index + state.offset, page.number)
        )
        sorted_voices = by_stems(chords, system.space) or interlocked(chords) or [chords]
        gaps = _in_columns(sorted_voices, system.space)
    number_of = {id(chord): n for n, chord in entries}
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
    for place, group in enumerate(sorted_voices):
        whole = len(group) == 1 and group[0].rest is not None and group[0].value == 0
        sounds: list[partwise.Sounding] = []
        for chord in group:
            sounds.extend(_grace(c, n, made, slot) for n, c in before.get(id(chord), []))
            sound = _sounding(chord, number_of[id(chord)], made, chord.staff + state.offset)
            sounds.append(replace(sound, length=length, whole_bar=True) if whole else sound)
            if chord is last:
                sounds.extend(_grace(c, n, made, slot) for n, c in after)
        if place in gaps:
            sounds = _with_hidden_rests(group, sounds, gaps[place])
        name = 2 * slot + place + 1 if place < 2 else 100 + 4 * slot + place
        bar.voices[str(name)] = sounds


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


def _loose(
    chords: Sequence[Chord],
    length: Fraction,
    middle_y: float,
    space: float,
    gaps: dict[int, list[Fraction]],
) -> list[list[Chord]] | None:
    """Voices of which a short one is made whole by unprinted rests; None when that is not so."""
    found = voices(chords, length, middle_y, loose=True, space=space)
    if found is None:
        return None
    reference = next((group for group in found if _total(group) == length), None)
    if reference is None:
        reference = timeline(found, space, length)
    if reference is None:
        return None
    plans: dict[int, list[Fraction]] = {}
    for place, group in enumerate(found):
        if _total(group) == length:
            continue
        plan = _gaps(group, reference, length, space)
        if plan is None:
            return None
        plans[place] = plan
    gaps.update(plans)
    return found


def _total(group: Sequence[Chord]) -> Fraction:
    return sum((chord.length for chord in group), Fraction(0))


def _pieces(length: Fraction) -> list[Fraction]:
    """A length as the fewest plain or dotted note lengths that add up to it."""
    found: list[Fraction] = []
    options = sorted(
        {Fraction(1, 2**k) * (2 - Fraction(1, 2**d)) for k in range(6) for d in range(3)},
        reverse=True,
    )
    while length > 0:
        fit = next((o for o in options if o <= length), None)
        if fit is None:
            break
        found.append(fit)
        length -= fit
    return found


def _onset(x: float, reference: Sequence[Chord], space: float) -> Fraction:
    """When a chord at ``x`` begins, by the chords of a voice that fills the bar."""
    spots: list[tuple[float, Fraction]] = []
    now = Fraction(0)
    for chord in reference:
        spots.append((chord.x, now))
        now += chord.length
    spots.append((float("inf"), now))
    for (left, begin), (right, end) in pairwise(spots):
        if abs(x - left) <= 0.5 * space:
            return begin
        if left < x < right and right != float("inf"):
            share = Fraction((x - left) / (right - left)).limit_denominator(64)
            return begin + (end - begin) * share
    return spots[-2][1] if len(spots) > 1 else Fraction(0)


def _under_way(voice: Sequence[Chord]) -> list[Chord]:
    """The notes and rests of a voice that come after the first note of a beam, up to its last."""
    spans: dict[int, tuple[int, int]] = {}
    for place, chord in enumerate(voice):
        if chord.group >= 0:
            spans[chord.group] = (spans.get(chord.group, (place, place))[0], place)
    return [chord for first, last in spans.values() for chord in voice[first + 1 : last + 1]]


def _in_columns(voices: Sequence[Sequence[Chord]], space: float) -> dict[int, list[Fraction]]:
    """The unprinted time before each chord of voices that do not add up, and after the last.

    Notes of two voices in one place begin together, when the later of the two is due. A note
    whose own voice has had nothing since the place before it follows the shortest note there.
    The notes of a beam follow one another with nothing between, whatever stands beside them.
    """
    placed = sorted(
        ((chord.x, number, chord) for number, voice in enumerate(voices) for chord in voice),
        key=lambda each: each[:2],
    )
    now = [Fraction(0)] * len(voices)
    gaps: list[list[Fraction]] = [[] for _voice in voices]
    bound = {id(chord) for voice in voices for chord in _under_way(voice)}
    last = Fraction(-1)
    while placed:
        edge = placed[0][0] + 0.5 * space
        column = [each for each in placed if each[0] <= edge]
        placed = placed[len(column) :]
        due = max(now[number] for _x, number, _chord in column)
        inside = [now[number] for _x, number, chord in column if id(chord) in bound]
        if inside:
            due = max(inside)
        elif due <= last:
            due = min((end for end in now if end > last), default=due)
        last = due
        for _x, number, chord in column:
            gap = max(due - now[number], Fraction(0))
            if 32 % gap.denominator:
                gap = Fraction(0)  # a wait of part of a tuplet: no rest says so
            gaps[number].append(gap)
            now[number] += gap + chord.length
    return {
        number: [*before, Fraction(int((max(now) - now[number]) * 32), 32)]
        for number, before in enumerate(gaps)
        if any(before) or now[number] < max(now)
    }


def _gaps(
    group: Sequence[Chord], reference: Sequence[Chord], length: Fraction, space: float
) -> list[Fraction] | None:
    """The unprinted time before each chord of a short voice, and after its last.

    None when the chords do not fit in the bar by the time the other voice gives them.
    """
    found: list[Fraction] = []
    now = Fraction(0)
    for chord in group:
        due = Fraction(round(_onset(chord.x, reference, space) * 32), 32)
        due = max(due, now)  # a voice's next chord cannot begin before the last one ends
        found.append(due - now)
        now = due + chord.length
    if now > length:
        return None
    found.append(length - now)
    return found


def _with_hidden_rests(
    group: Sequence[Chord], sounds: list[partwise.Sounding], gaps: Sequence[Fraction]
) -> list[partwise.Sounding]:
    """A voice that stops short of the bar, with its unprinted rests put back where they fall."""
    made: list[partwise.Sounding] = []
    notes = iter(sounds)
    for gap in gaps[: len(group)]:
        made.extend(_hidden(gap))
        while True:
            sound = next(notes)
            made.append(sound)
            if not sound.grace:
                break
    made.extend(notes)
    made.extend(_hidden(gaps[-1]))
    return made


def _hidden(length: Fraction) -> list[partwise.Sounding]:
    return [partwise.Sounding(length=piece, hidden=True) for piece in _pieces(length)]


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
            before.voices["1"] = _hidden(measure - state.short)  # an empty bar makes room
            state.cut = measure - state.short
        whole = state.cut is not None and state.cut + state.short == measure
        bar.continues = whole and (not state.closed or bar.repeat_start)
    if bar.new_line and bar.repeat_start and before.repeat_end:
        before.style = "heavy-heavy"


def _bar_length(bar: partwise.Bar) -> Fraction:
    """How long a bar is: its longest voice."""
    voices = [[s.length for s in voice if not s.grace] for voice in bar.voices.values()]
    return max((sum(lengths, Fraction(0)) for lengths in voices), default=Fraction(0))
