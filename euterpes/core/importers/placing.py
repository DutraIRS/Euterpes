r"""Where a file's layout puts each line of music and its notes, as a LilyPond file says it.

A MusicXML layout places a line by its first staff's top line, so far below the top margin.
LilyPond's ``line-break-system-details`` places it by the top of its ink, whatever stands over
the staff: a high note, a fingering, a word. How far the ink reaches over the staff is known
once the line is engraved: so the score is laid out once, each line's reach measured, and the
``Y-offset`` set that puts the staff where the layout asks, exactly as Euterpes engraves it.

What is engraved later is the LilyPond file the score is written to, not the score as read:
the file spells a second voice only in the bars that have one, so the stems of the others
fall as the pitches say, and a file that places its lines sets its words at LilyPond's size.
So the score is written and read back before it is laid out, with every placed line marked
as placed, and the reach is the file's.

The notes are given by where each is along its line; the file gives one place for each moment
at which something begins (``\euterpes-places``), so those of a moment are told as one.
"""

from __future__ import annotations

from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass, field, replace
from fractions import Fraction
from itertools import pairwise

from euterpes.core.bars import folded
from euterpes.core.duration import Duration
from euterpes.core.engraving import LayoutOptions, layout_score, metrics
from euterpes.core.engraving.analysis import analyse, barline_middle
from euterpes.core.engraving.letters import width_of
from euterpes.core.engraving.notation import notehead, rest_glyph
from euterpes.core.engraving.planning import at_line_end
from euterpes.core.importers.lyric_room import with_lyric_room
from euterpes.core.importers.script_places import (
    PrintedMark,
    with_dynamics_moved,
    with_marks_moved,
)
from euterpes.core.importers.tempo_places import PrintedTempo, with_tempos_moved
from euterpes.core.importers.word_places import with_words_moved
from euterpes.core.importers.writing import write_score
from euterpes.core.lilypond import parse
from euterpes.core.model import Bar, Event, EventKind, Score
from euterpes.core.page_scale import staff_space_mm

type Columns = tuple[tuple[float, ...], ...]
"""Where the notes of a line stand, bar by bar, as :class:`~euterpes.core.model.SystemPlace`
has them."""

DEFAULT_WIDTH = 120.0
"""The room for a line of music, in staff spaces, when the file sets no sheet."""


SAME_PLACE = 0.3
"""How far apart the middles of heads that stand over one another are at most, in staff spaces."""


@dataclass(frozen=True, slots=True)
class Printed:
    """Where a file has the lines and the notes of its score on the page.

    Attributes:
        staff_tops: How many staff spaces below the top margin the top line of the first staff of
            a line stands, by the position the line begins at.
        notes: How far from the left end of its line's staff lines the middle of a note's heads
            or of a rest is, in staff spaces, by the event's id.
        sung: How far under the middle of its staff the first verse of a note stands, in staff
            spaces, by the event's id.
        tempos: The tempo marks it says the place of, by the position they are at.
        marks: Where the articulations, the ornaments and the fingerings of a note are, by the
            event's id.
    """

    staff_tops: Mapping[Fraction, float]
    notes: Mapping[int, float]
    sung: Mapping[int, float] = field(default_factory=dict)
    tempos: Mapping[Fraction, PrintedTempo] = field(default_factory=dict)
    marks: Mapping[int, Sequence[PrintedMark]] = field(default_factory=dict)


def half_width(rest: bool, duration: Duration) -> float:
    """How far the middle of a note's head, or of a rest, is from its left, in staff spaces.

    A MusicXML file places it by its left, and Euterpes and LilyPond's files here by its middle.
    """
    return metrics.box((rest_glyph if rest else notehead)(duration)).width / 2


def placed_as_printed(score: Score, printed: Printed) -> Score:
    """The score with each placed line's ``Y-offset`` fitted to where its staff is asked.

    It is set to put the staff there as Euterpes engraves the line, with the line's notes where
    they are printed. A line the layout does not place keeps its place as given.
    """
    written = _as_written(score, printed.staff_tops)
    score = _with_bar_lines(score, written)
    staff_tops = printed.staff_tops
    if not staff_tops or not score.system_places or not score.bars:
        return score
    columns = _columns(score, written, printed.notes)
    score = _with_columns(score, columns)
    written = _on_the_lines_of(written, score)
    score = with_lyric_room(score, written, printed.sung, line_width(score))
    written = replace(written, lyric_look=score.lyric_look)
    layout = layout_score(written, LayoutOptions(width=line_width(score), text_width=width_of))
    score = with_words_moved(score, written, layout)
    score = with_tempos_moved(score, printed.tempos, layout)
    score = with_marks_moved(score, written, printed.marks, layout)
    score = with_dynamics_moved(score, written, layout)
    # A beam across two staves, its stems and marks do not count for where a line stands.
    reaches = {
        system.start: system.staff_tops[0]
        - (system.top if system.skyline is None else system.skyline[0])
        for system in layout.systems
        if system.staff_tops
    }
    places = tuple(
        replace(place, y_offset=round(staff_tops[place.position] - reaches[place.position], 2))
        if place.position in staff_tops and place.position in reaches
        else place
        for place in score.system_places
    )
    return replace(score, system_places=places)


def lefts_of(events: Iterable[Event], middles: Mapping[int, float]) -> dict[int, float]:
    """Where the left of each note's head, or of a rest, is, of those whose middle is known."""
    return {
        event.id: middles[event.id] - half_width(event.kind is not EventKind.NOTE, event.duration)
        for event in events
        if event.id in middles
    }


def _with_bar_lines(score: Score, written: Score) -> Score:
    """The score with the bar lines its file has, each where it begins.

    A layout tells the middle of a bar line, or of the lines of a double bar or a repeat sign.
    """
    bars = folded(written)[0].bars
    places = []
    for place, until in zip(score.system_places, _line_ends(score), strict=True):
        own = [bar for bar in bars if place.position <= bar.start < until]
        if place.bar_edges and len(own) == len(place.bar_edges):
            kinds = [*(bar.barline for bar in own[:-1]), at_line_end(own[-1].barline)]
            begun = tuple(
                round(edge - barline_middle(kind), 2)
                for kind, edge in zip(kinds, place.bar_edges, strict=True)
            )
            place = replace(place, bar_edges=begun)
        places.append(place)
    return replace(score, system_places=tuple(places))


def _line_ends(score: Score) -> list[Fraction]:
    """Where each placed line of music ends: where the next begins, or the score ends."""
    starts = [place.position for place in score.system_places]
    return [*starts[1:], score.length][: len(starts)]


def _with_columns(score: Score, columns: Mapping[Fraction, Columns]) -> Score:
    """The score with the notes of each line at the places given."""
    places = (replace(p, columns=columns.get(p.position, ())) for p in score.system_places)
    return replace(score, system_places=tuple(places))


def _on_the_lines_of(written: Score, score: Score) -> Score:
    """The score as its file reads back, with the bar lines and the notes where the score has."""
    given = {place.position: place for place in score.system_places}
    places = tuple(
        replace(place, columns=own.columns, bar_edges=own.bar_edges)
        for place in written.system_places
        if (own := given.get(place.position, place))
    )
    return replace(written, system_places=places)


def _columns(score: Score, written: Score, notes: Mapping[int, float]) -> dict[Fraction, Columns]:
    """Where the notes of each line stand, bar by bar, by the position the line begins at.

    ``written`` is the score as its file reads back: a bar has a place for each moment at which
    something begins in that. A moment nothing printed tells the place of, as a silence that is
    not shown, is as far between the two around it as it is in time; a bar with nothing told has
    none.
    """
    told = _middles(score, notes)
    if not told:
        return {}
    found = {}
    written = folded(written)[0]
    moments = analyse(written).columns
    for place, end in zip(score.system_places, _line_ends(score), strict=True):
        own = [bar for bar in written.bars if place.position <= bar.start < end]
        if len(own) != len(place.bar_edges):
            continue
        bars, left = [], 0.0
        for bar, edge in zip(own, place.bar_edges, strict=True):
            onsets = [column.onset for column in moments[bar.index]]
            bars.append(_filled(onsets, told, (left, edge), bar))
            left = edge
        if any(bars):
            found[place.position] = tuple(bars)
    return found


def _middles(score: Score, notes: Mapping[int, float]) -> dict[Fraction, float]:
    """Where the notes of each moment stand: where the most of them do, or the leftmost."""
    along: dict[Fraction, list[float]] = {}
    for staff in score.staves:
        for voice in staff.voices:
            for event in voice.events:
                if event.id in notes and not event.grace:
                    along.setdefault(event.onset, []).append(notes[event.id])
    return {
        onset: max(sorted(xs), key=lambda x: sum(abs(x - other) <= SAME_PLACE for other in xs))
        for onset, xs in along.items()
    }


def _filled(
    onsets: list[Fraction], told: Mapping[Fraction, float], edges: tuple[float, float], bar: Bar
) -> tuple[float, ...]:
    """A bar's places, one for each moment; none where they are not told in order."""
    known = [(at, told[at]) for at in onsets if at in told]
    xs = [edges[0], *(x for _at, x in known), edges[1]]
    if not known or any(a >= b for a, b in pairwise(xs)):
        return ()
    ends = [(bar.start, min(edges[0] + 1.0, known[0][1])), *known, (bar.end, edges[1])]
    found = []
    for at in onsets:
        after = next(index for index, (when, _x) in enumerate(ends) if index and when >= at)
        (since, left), (until, right) = ends[after - 1], ends[after]
        share = 1.0 if until == since else float((at - since) / (until - since))
        found.append(round(left + share * (right - left), 1))
    return tuple(found) if all(a < b for a, b in pairwise(found)) else ()


def _as_written(score: Score, staff_tops: Mapping[Fraction, float]) -> Score:
    """The score as its LilyPond file reads back, each line to be placed marked as placed.

    The ``Y-offset`` given is a stand-in: the lines fall where they fall, and only the reach
    of each over its staff is measured. The score itself is kept when its file cannot be read.
    """
    marked = replace(
        score,
        system_places=tuple(
            replace(place, y_offset=0.0) if place.position in staff_tops else place
            for place in score.system_places
        ),
    )
    try:
        read = parse(write_score(marked)).score
    except Exception:  # a score the writer cannot spell is measured as it is
        return marked
    return read if read.bars and read.length == score.length else marked


def line_width(score: Score) -> float:
    """The room for a line of music on the file's sheet, in staff spaces."""
    if score.paper_mm is None or score.margins_mm is None:
        return DEFAULT_WIDTH
    width = score.paper_mm[0] - score.margins_mm[2] - score.margins_mm[3]
    space = staff_space_mm(score)
    return width / space if width > 0 and space > 0 else DEFAULT_WIDTH
