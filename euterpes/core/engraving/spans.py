"""What stretches over several notes: hairpins, octave signs, trill lines and voltas."""

from __future__ import annotations

from bisect import bisect_right
from fractions import Fraction

from euterpes.core.engraving import metrics
from euterpes.core.engraving.analysis import Placed, positions
from euterpes.core.engraving.canvas import THIN_LINE, Canvas
from euterpes.core.engraving.marks import dynamic_glyphs, dynamic_width
from euterpes.core.engraving.notation import y_of
from euterpes.core.engraving.primitives import Anchor, Glyph, Line, Text, TextStyle
from euterpes.core.model import Event

DASH, DASH_GAP = 0.8, 0.5
"""The dashes of a line after words: a dashed crescendo, an octave sign."""
OTTAVA_SIGNS = {1: "8va", 2: "15ma", -1: "8vb", -2: "15mb"}
OTTAVA_CLEAR = 2.4
"""How far an octave sign's line stays from the staff and the notes it covers."""

HAIRPIN_HALF = 0.65
"""Half the opening of a crescendo or decrescendo, in staff spaces."""

TRILL_RISE = 1.6
"""How far above the highest note or the staff a trill line sits, in staff spaces."""
TRILL_WAVE = 0.35
"""The length of each stroke of a trill line's wave, in staff spaces."""
TRILL_DEPTH = 0.3
"""How far each stroke of the wave climbs or falls."""

SLIDE_LINE = 0.16
"""The thickness of a glissando's line."""


def _one_sign_per_staff(runs: list[list[Placed]]) -> list[list[Placed]]:
    """Octave-sign runs with those of one staff and shift that overlap made into one.

    An octave sign belongs to its staff, so every voice in it carries it; one bracket is drawn, as
    LilyPond does, and not one for each voice.
    """
    merged: list[list[Placed]] = []
    for run in sorted(runs, key=lambda r: (r[0].staff.number, r[0].event.ottava, r[0].event.onset)):
        last = merged[-1] if merged else None
        if (
            last is not None
            and last[0].staff.number == run[0].staff.number
            and last[0].event.ottava == run[0].event.ottava
            and run[0].event.onset <= max(member.event.onset for member in last)
        ):
            last.extend(run)
            last.sort(key=lambda member: member.event.onset)
        else:
            merged.append(run)
    return merged


def _ends_by_staff(placed: list[Placed]) -> dict[int, list[Placed]]:
    """The events that end a hairpin, by staff, each staff's in the order of their onsets."""
    ending: dict[int, list[Placed]] = {}
    for item in sorted(placed, key=lambda each: each.event.onset):
        if item.event.hairpin_end:
            ending.setdefault(item.staff.number, []).append(item)
    return ending


def _closing(item: Placed, ending: list[Placed]) -> Placed | None:
    """Where a hairpin begun at ``item`` ends, among its staff's ends sorted by onset.

    Its own voice's, the first in time; another voice's only when it has none.
    """
    first = bisect_right(ending, item.event.onset, key=lambda each: each.event.onset)
    later = ending[first:]
    return next((each for each in later if each.voice is item.voice), None) or next(
        iter(later), None
    )


def _hairpin_words(event: Event) -> str:
    """The words a hairpin is drawn as; empty for one drawn as two lines."""
    if not event.hairpin_text:
        return ""
    return event.hairpin_words or ("cresc." if event.hairpin_start == "cresc" else "dim.")


class SpanDrawer:
    """Draws the spans of one line of music, after its notes and their marks."""

    def __init__(self, canvas: Canvas) -> None:
        self._canvas = canvas

    # Hairpins ---------------------------------------------------------------------------------

    def hairpins(self) -> None:
        """Draw each crescendo and decrescendo of this line as two lines that spread."""
        canvas = self._canvas
        ending = _ends_by_staff(canvas.analysis.placed)
        staves = {staff.number for staff in canvas.shown}
        for item in canvas.analysis.placed:
            event = item.event
            if not event.hairpin_start or item.staff.number not in staves:
                continue
            closing = _closing(item, ending.get(item.staff.number, []))
            if closing is None or event.onset >= canvas.end or closing.event.onset < canvas.start:
                continue
            self._hairpin(item, closing.event)

    def _hairpin(self, item: Placed, end: Event) -> None:
        """The part of one hairpin that stands on this line, from ``item`` to ``end``."""
        canvas = self._canvas
        plan, event = canvas.plan, item.event
        opens, closes = event.onset >= canvas.start, end.onset < canvas.end
        left = plan.centres.get(event.onset) if opens else plan.prefix
        right = plan.centres.get(end.onset) if closes else plan.right - 0.4
        if left is None or right is None or (opens and closes and right <= left):
            return
        above = event.hairpin_above
        y = canvas.top(item.staff) + (-2.2 if above else 4.0 + 2.2)
        spread = HAIRPIN_HALF
        gap = 0.7 if closes else 0.0
        if opens and dynamic_glyphs(event.dynamic):  # it starts after its dynamic
            left += dynamic_width(event.dynamic) - 0.2
        if closes and dynamic_glyphs(end.dynamic):
            gap = 1.2
        right = max(right, left + gap + 1.0)
        words = _hairpin_words(event)
        y = self._clearest(left, right - gap, spread, y, -1.0 if above else 1.0)
        if words:
            label = len(canvas.drawn.items)
            right_by, down_by = event.offset("DynamicTextSpanner")
            if opens:
                left -= 0.6
                style = TextStyle.ITALIC
                at = (left + right_by, y + 0.5 + down_by)
                canvas.add(Text(*at, words, canvas.manner.words, Anchor.LEFT, style, event.id))
                left += canvas.words_width(words) + 0.4
            if event.hairpin_line:
                self._dashes(left + right_by, right - gap + right_by, y + down_by, event.id)
            if opens:
                self._remember_word_line(label)
            return
        # How far apart the two lines are at each end, a share of the whole: a hairpin
        # broken between two lines does not come to a point at the break.
        first, last = (0.0 if opens else 1 / 3), (1.0 if closes else 2 / 3)
        if event.hairpin_start != "cresc":  # open at the left, a point at the right
            first, last = (1.0 if opens else 2 / 3), (0.0 if closes else 1 / 3)
        for offset in (-spread, spread):
            canvas.add(
                Line(
                    left,
                    y + offset * first,
                    right - gap,
                    y + offset * last,
                    THIN_LINE,
                    event.id,
                )
            )

    def _clearest(
        self, left: float, right: float, half: float, middle: float, away: float = 1.0
    ) -> float:
        """The height nearest ``middle`` where a hairpin crosses the least ink.

        Positions further from the staff are tried first; there is not always a clear one
        between two staves, and then the one crossing the fewest things is taken.
        """
        heights = [
            middle + away * step * 0.5
            for step in (0, 1, 2, -1, -2, 3, -3, 4, -4, 5, -5, 6, 7, 8, 9, 10, 11, 12)
        ]
        found: list[tuple[int, float]] = []
        for y in heights:
            hits = self._canvas.ink_hits(left, right, y - half - 0.15, y + half + 0.15)
            if not hits:
                return y
            found.append((hits, y))
        return min(found, key=lambda pair: pair[0])[1]

    def _dashes(self, left: float, right: float, y: float, event_id: int) -> None:
        """A dashed horizontal line."""
        while left < right:
            self._canvas.add(Line(left, y, min(left + DASH, right), y, THIN_LINE, event_id))
            left += DASH + DASH_GAP

    def _remember_word_line(self, label: int) -> None:
        drawn = self._canvas.drawn
        drawn.word_lines[label] = tuple(range(label + 1, len(drawn.items)))

    # Octave signs -----------------------------------------------------------------------------

    def ottavas(self) -> None:
        """Draw each octave sign of this line: its words, then a dashed line over its notes."""
        runs: list[list[Placed]] = []
        open_runs: dict[int, list[Placed]] = {}
        for item in self._canvas.placed():
            key = id(item.voice)
            run = open_runs.get(key)
            if run is not None and run[-1].event.ottava != item.event.ottava:
                del open_runs[key]
                run = None
            if item.event.ottava:
                if run is None:
                    run = open_runs[key] = []
                    runs.append(run)
                run.append(item)
        for run in _one_sign_per_staff(runs):
            self._ottava_sign(run)

    def _ottava_sign(self, run: list[Placed]) -> None:
        canvas = self._canvas
        first = run[0]
        shift = first.event.ottava
        top = canvas.top(first.staff)
        heads = [
            y_of(position, top)
            for member in run
            for position in positions(member.event, member.staff)
        ]
        above = shift > 0
        y = min([top, *heads]) - OTTAVA_CLEAR if above else max([top + 4.0, *heads]) + OTTAVA_CLEAR
        left = canvas.plan.centres.get(first.event.onset, canvas.plan.prefix) - 0.8
        right = canvas.plan.centres.get(run[-1].event.onset, left) + 1.0
        words = first.event.ottava_text or OTTAVA_SIGNS[shift]
        end = max(right, left + canvas.words_width(words) + 0.3 + DASH)
        if above:  # over the words and notes already there, not through them
            y = canvas.clear_upwards(left, end, 1.0, 0.8, y)
        label = len(canvas.drawn.items)
        size = canvas.manner.words
        canvas.add(Text(left, y + 0.4, words, size, Anchor.LEFT, TextStyle.ITALIC, first.event.id))
        start = left + canvas.words_width(words) + 0.3
        self._dashes(start, end, y, first.event.id)
        canvas.add(Line(end, y, end, y + (0.8 if above else -0.8), THIN_LINE, first.event.id))
        self._remember_word_line(label)

    # Trill lines ------------------------------------------------------------------------------

    def trills(self) -> None:
        r"""Draw each trill line of this line of music.

        "tr" over the note of ``\startTrillSpan``, then a wavy line that runs to the note of
        ``\stopTrillSpan``, or across the line break and on from the start of the next.
        """
        placed = self._canvas.placed()
        for number, item in enumerate(placed):
            starts = "start" in item.event.trill_span
            if not starts and "stop" not in item.event.trill_span:
                continue
            run = [item]
            if starts:
                for other in placed[number + 1 :]:
                    if other.voice is not item.voice:
                        continue
                    run.append(other)
                    if "stop" in other.event.trill_span:
                        break
                if "stop" not in run[-1].event.trill_span:
                    run.append(item)  # the line goes on to the end of this line
            elif any(
                "start" in o.event.trill_span for o in placed[:number] if o.voice is item.voice
            ):
                continue  # drawn from its start, on this line
            self._trill_line(run, starts)

    def _trill_line(self, run: list[Placed], starts: bool) -> None:
        canvas = self._canvas
        plan = canvas.plan
        first, last = run[0], run[-1]
        top = canvas.top(first.staff)
        heads = [
            y_of(position, top)
            for member in run
            for position in positions(member.event, first.staff)
        ]
        y = min([top, *heads]) - TRILL_RISE
        left = plan.centres.get(first.event.onset, plan.prefix) - 0.6
        reach = plan.centres.get(last.event.onset, plan.right)
        y = canvas.clear_upwards(left, max(reach - 0.8, left + 1.0), 1.2, 0.2, y)
        if starts:
            canvas.add(Glyph(left, y, "ornamentTrill", 1.0, first.event.id))
            left += metrics.advance("ornamentTrill") + 0.2
        else:
            left = plan.prefix  # going on from the line before
        ends = last is not first and "stop" in last.event.trill_span
        right = plan.centres.get(last.event.onset, plan.right) if ends else None
        right = (right - 0.8) if right is not None else plan.right - 0.4
        x, up = left, True
        while x + TRILL_WAVE <= right:
            rise = -TRILL_DEPTH if up else TRILL_DEPTH
            canvas.add(Line(x, y - 0.5, x + TRILL_WAVE, y - 0.5 + rise, THIN_LINE, first.event.id))
            x, up = x + TRILL_WAVE, not up

    # Lines of words ---------------------------------------------------------------------------

    def text_spans(self) -> None:
        r"""Draw each line of words (``poco ritard. - - - -``): its words, then a dashed line."""
        placed = self._canvas.placed()
        for number, item in enumerate(placed):
            begun = [mark for mark in item.event.text_span if mark.startswith("start")]
            if not begun:
                continue
            words = begun[0].partition(":")[2]
            end = next(
                (
                    other
                    for other in placed[number + 1 :]
                    if other.voice is item.voice and "stop" in other.event.text_span
                ),
                None,
            )
            self._words_line(item, end, words)

    def _words_line(self, first: Placed, last: Placed | None, words: str) -> None:
        canvas = self._canvas
        plan = canvas.plan
        top = canvas.top(first.staff)
        heads = [y_of(position, top) for position in positions(first.event, first.staff)]
        y = min([top, *heads]) - OTTAVA_CLEAR
        left = plan.centres.get(first.event.onset, plan.prefix) - 0.6
        reach = plan.centres.get(last.event.onset, plan.right) if last is not None else plan.right
        right = max(reach + 0.4, left + canvas.words_width(words) + 0.3 + DASH)
        y = canvas.clear_upwards(left, right, 1.0, 0.8, y)
        label = len(canvas.drawn.items)
        size = canvas.manner.words
        canvas.add(Text(left, y + 0.4, words, size, Anchor.LEFT, TextStyle.ITALIC, first.event.id))
        self._dashes(left + canvas.words_width(words) + 0.3, right, y, first.event.id)
        canvas.add(Line(right, y, right, y + 0.8, THIN_LINE, first.event.id))
        self._remember_word_line(label)

    # Glissandos -------------------------------------------------------------------------------

    def glissandos(self) -> None:
        """A line from each note of a glissando to the note it slides to.

        A glissando whose next note is on the following line of music runs to the end of this
        one. The notes of a chord slide to those of the next, lowest to lowest.
        """
        placed = self._canvas.placed()
        for number, item in enumerate(placed):
            if "glissando" not in item.event.articulations:
                continue
            following = next(
                (
                    other.event
                    for other in placed[number + 1 :]
                    if other.voice is item.voice and other.event.notes and not other.event.grace
                ),
                None,
            )
            for index in range(len(item.event.notes)):
                self._slide(item.event.id, index, following)

    def _slide(self, event_id: int, note: int, following: Event | None) -> None:
        canvas = self._canvas
        start = canvas.drawn.heads.get((event_id, note))
        if start is None:
            return
        left = start.right + 0.35
        if following is None:
            right, y = canvas.plan.right - 0.4, start.y
        else:
            landing = min(note, len(following.notes) - 1)
            end = canvas.drawn.heads[(following.id, landing)]
            clear = 1.5 if (following.id, landing) in canvas.analysis.shown else 0.35
            right, y = end.left - clear, end.y
        if right > left:
            canvas.add(Line(left, start.y, right, y, SLIDE_LINE, event_id))

    # Voltas -----------------------------------------------------------------------------------

    def voltas(self) -> None:
        """The brackets over the alternative endings."""
        canvas = self._canvas
        y = -3.0
        for volta in canvas.score.voltas:
            if volta.end <= canvas.start or volta.start >= canvas.end:
                continue
            starts_here = volta.start >= canvas.start
            left = self._x_of_bar_start(volta.start) if starts_here else canvas.plan.prefix
            ends_here = volta.end <= canvas.end
            right = self._x_of_bar_end(volta.end) if ends_here else canvas.plan.right
            canvas.add(Line(left, y, right - 0.4, y, 0.16))
            if starts_here:
                canvas.add(Line(left, y, left, y + 1.8, 0.16))
                canvas.add(Text(left + 0.4, y + 1.6, volta.label, 1.5))

    def _x_of_bar_start(self, position: Fraction) -> float:
        plan = self._canvas.plan
        bar = self._canvas.score.bar_at(position)
        return plan.bar_starts.get(bar.index, plan.prefix) if bar else plan.prefix

    def _x_of_bar_end(self, position: Fraction) -> float:
        for bar in self._canvas.bars:
            if bar.end == position:
                return self._canvas.plan.barlines[bar.index]
        return self._canvas.plan.right
