"""What the score shows while you practice, each part a switch of its own.

- **Shadow:** the notes you played, drawn faintly on the staff at the pitch and the moment
  you played them, so early, late and wrong notes can be seen against the music.
- **Pulse:** the notes at the playback cursor swell and shrink once as it reaches them; the
  chord the music waits for breathes gently until it is played.
- **Bars:** after each note head a bar as long as the note lasts, as in a piano roll, ending
  where the note ends on the line.
- **Effects:** as in a rhythm game, a note you hit bursts: a halo, a glow, sparks, stars,
  hearts or fireworks, as chosen in Options (:mod:`euterpes.ui.burst_effects` paints them).
  The halo and glow take the colour of how the note went (:mod:`euterpes.ui.verdicts`); the
  particles shine in every colour. A wrong or missed note does not burst; its
  colour says it. Calm motion, one switch on the Accessibility page of Options, stops the
  pulse, the breathing, the shake and every burst.

The maths is in small pure functions so it can be tested without a window; :class:`PracticeDisplay`
holds the switches and the notes, and paints.
"""

from __future__ import annotations

import math
import time
from bisect import bisect_right
from collections.abc import Callable, Iterable, Mapping
from dataclasses import replace
from fractions import Fraction
from typing import NamedTuple

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QPainter, QPen

from euterpes import settings
from euterpes.core.engraving import Layout
from euterpes.core.engraving.metrics import Box
from euterpes.core.engraving.played import PlayedPlaces, bar_end, nearest_staff, spell_midi
from euterpes.core.model import Event, EventKind, Score, Staff
from euterpes.core.practice import Judgement, Verdict
from euterpes.services.practice import Played
from euterpes.ui import theme, verdicts
from euterpes.ui.burst_effects import lifetime

PULSE_SECONDS = 0.35
"""How long the current note takes to swell and shrink."""

PULSE_GROWTH = 0.7
"""How much bigger a head gets at the top of its pulse: 0.7 means 70 % bigger."""

SHAKE_GROWTH = 0.5
"""How much bigger a shaken note gets at its largest."""

SHAKE_REACH = 0.35
"""How far a shaken note is first pushed sideways, in staff spaces."""

SHAKES = 4
"""How many times a shaken note goes from side to side."""

BREATH_SECONDS = 0.9
"""The period of the awaited chord's gentle breathing."""

BREATH_GROWTH = 0.25
BAR_HEIGHT = 0.5
"""The thickness of the played-note bar, in staff spaces."""

STAFF_REACH = 12.0
"""How far above or below a note, in staff spaces, a later note is still on its staff."""

CORNER = 0.22
"""The rounding of a written duration bar's corners, as a share of its thickness."""

RING = 0.85
"""Half the width of the ring drawn around a played note, in staff spaces."""

BURST_SECONDS = 0.7
"""How long the effects of a note you hit last."""

_BURSTING = frozenset({Verdict.CORRECT, Verdict.EARLY, Verdict.LATE})
"""The verdicts whose notes burst; the others do not burst, their colour says it."""


def _meeting(columns: _Columns, box: Box, event: Event, ends: float) -> float:
    """Where a written duration bar ends: on the left edge of the bar that follows it.

    The bar stops exactly where the next note's bar begins, so the two share one border with
    no gap and no overlap. With no note following nearby (a rest, the end of a line), the end
    the layout gives stands.
    """
    middle = box.middle
    lefts = [
        left
        for left, other_middle in columns.starts.get(event.end, ())
        if left > columns.left[event.id] and abs(other_middle - middle) < STAFF_REACH
    ]
    return min(lefts) if lefts else ends


class _Columns:
    """Where each chord's bars begin, and which chords begin at each moment, on one layout."""

    def __init__(self, layout: Layout, events: Mapping[int, Event]) -> None:
        self.left: dict[int, float] = {}
        middles: dict[int, float] = {}
        for box, event_id, note in layout.targets:
            if note is not None:
                self.left[event_id] = min(box.left, self.left.get(event_id, box.left))
                middles[event_id] = box.middle
        self.starts: dict[Fraction, list[tuple[float, float]]] = {}
        for event_id, left in self.left.items():
            event = events.get(event_id)
            if event is not None:
                self.starts.setdefault(event.onset, []).append((left, middles[event_id]))


class _Bar(NamedTuple):
    """Where the bar of one note head lies on a layout, in staff spaces.

    Attributes:
        event_id: The note's event, whose verdict colours the bar.
        box: The note head: the bar is as thick as the head is high.
        left: Where the bar begins: the left edge of its chord.
        right: Where it ends: where the note ends on its line, or on the bar that follows.
    """

    event_id: int
    box: Box
    left: float
    right: float


def _bars(layout: Layout, events: Mapping[int, Event]) -> list[_Bar]:
    """The bar of every note head of a layout that has room for one, in the order drawn."""
    columns = _Columns(layout, events)
    found = []
    for box, event_id, note in layout.targets:
        event = events.get(event_id)
        if note is None or event is None:
            continue
        ends = bar_end(layout, event)
        if ends is None or ends - box.right < 0.4:
            continue
        right = _meeting(columns, box, event, ends)
        found.append(_Bar(event_id, box, columns.left[event_id], right))
    return found


def chosen_effects() -> set[str]:
    """The practice effects switched on, or the usual ones if none was ever chosen.

    A list of one comes back from some stores as plain text, so it is read as a list.
    """
    if not settings.has(settings.PRACTICE_EFFECTS):
        return set(settings.DEFAULTS[settings.PRACTICE_EFFECTS])
    return set(settings.get_list(settings.PRACTICE_EFFECTS))


def pulse_scale(elapsed: float) -> float:
    """The size of a note head some seconds after the cursor reached it.

    1 when it is not pulsing, up to ``1 + PULSE_GROWTH`` in the middle of the pulse.
    """
    if not 0.0 <= elapsed < PULSE_SECONDS:
        return 1.0
    return 1.0 + PULSE_GROWTH * math.sin(math.pi * elapsed / PULSE_SECONDS)


def shake_at(progress: float) -> tuple[float, float]:
    """The size and sideways push of a shaken note, from 0 (just hit) to 1 (back to normal)."""
    grow = 1.0 + SHAKE_GROWTH * math.sin(math.pi * progress)
    push = SHAKE_REACH * math.sin(2.0 * math.pi * SHAKES * progress) * (1.0 - progress)
    return grow, push


def breath_scale(seconds: float) -> float:
    """The size of the awaited chord's heads at a time: between 1 and ``1 + BREATH_GROWTH``."""
    return 1.0 + BREATH_GROWTH * (1.0 - math.cos(2.0 * math.pi * seconds / BREATH_SECONDS)) / 2.0


class PracticeDisplay:
    """The switches of the practice view, the notes it draws, and how it draws them."""

    def __init__(self, clock: Callable[[], float] = time.monotonic) -> None:
        self._clock = clock
        self.shadow = False
        self.pulse = False
        self.calm = False
        """Calm motion: nothing of this view moves on its own."""
        self.effects: set[str] = set()
        self.bars = False
        self._score: Score | None = None
        self._seconds_at: Callable[[Fraction], float] | None = None
        self._onsets: list[Fraction] = []
        self._at: dict[Fraction, list[int]] = {}
        self._events: dict[int, Event] = {}
        self._played: tuple[Played, ...] = ()
        self._places = PlayedPlaces()
        self._staves: frozenset[int] = frozenset()
        self._bursts: dict[int, tuple[float, Verdict]] = {}
        self._bars_kept: tuple[Layout, list[_Bar]] | None = None
        """The bars of the layout painted last: worked out once for it, not at every paint."""

    @property
    def active(self) -> bool:
        """Whether any part is switched on."""
        return self.shadow or self.pulse or bool(self.effects) or self.bars

    # The effects of a note you hit -------------------------------------------------------

    def hit(self, judgements: Iterable[Judgement]) -> None:
        """Start the chosen effects on every note just played right: in time, or nearly."""
        if self.calm or not self.effects - {"head"}:
            return
        now = self._clock()
        for judgement in judgements:
            if judgement.verdict in _BURSTING and judgement.event_id is not None:
                self._bursts[judgement.event_id] = (now, judgement.verdict)

    def bursts(self) -> list[tuple[int, float, Verdict]]:
        """The notes bursting now: event, progress and verdict. Spent ones go.

        Progress runs from 0 to 1 over :data:`BURST_SECONDS`, and on past 1 while fireworks
        are still in the air. Calm motion bursts nothing.
        """
        if self.calm:
            return []
        now = self._clock()
        live = []
        life = lifetime(self.effects)
        for event_id, (start, verdict) in list(self._bursts.items()):
            progress = (now - start) / BURST_SECONDS
            if 0.0 <= progress < life:
                live.append((event_id, progress, verdict))
            else:
                del self._bursts[event_id]
        return live

    @property
    def holding(self) -> bool:
        """Whether a shadowed key is still held, its bar charging."""
        return self.shadow and any(note.end is None for note in self._played)

    @property
    def bursting(self) -> bool:
        """Whether some note is still bursting, so the view keeps redrawing."""
        return bool(self._bursts)

    def shaking(self) -> list[tuple[int, float, float]]:
        """The whole notes growing and shaking now: event, size and sideways push in spaces."""
        if self.calm or "shake" not in self.effects:
            return []
        now = self._clock()
        found = []
        for event_id, (start, _verdict) in self._bursts.items():
            progress = (now - start) / BURST_SECONDS
            if 0.0 <= progress < 1.0:
                found.append((event_id, *shake_at(progress)))
        return found

    def clear_bursts(self) -> None:
        """Stop every burst, as when a run ends or the page is left."""
        self._bursts.clear()

    def set_score(self, score: Score, seconds_at: Callable[[Fraction], float]) -> None:
        """Take the notes of a score: where each begins, for the pulse and the bars."""
        self._score, self._seconds_at = score, seconds_at
        self._bars_kept = None
        self._events = {}
        self._at = {}
        for event in score.events():
            if event.kind is EventKind.NOTE and not event.grace:
                self._events[event.id] = event
                self._at.setdefault(event.onset, []).append(event.id)
        self._onsets = sorted(self._at)

    def set_played(self, played: Iterable[Played], staves: Iterable[int]) -> None:
        """The notes played so far, each with where it was let go, and the staves practiced."""
        self._played = tuple(played)
        self._staves = frozenset(staves)

    # The pulse ---------------------------------------------------------------------------

    def scales(self, cursor: Fraction | None, awaited: frozenset[int]) -> Mapping[int, float]:
        """How much bigger to draw the heads of some events right now.

        The throb of the note at the cursor, and the awaited chord's breathing. Calm motion
        leaves every head its written size.
        """
        if not self.pulse or self.calm:
            return {}
        found: dict[int, float] = {}
        if cursor is not None and self._onsets and self._seconds_at is not None:
            index = bisect_right(self._onsets, cursor) - 1
            if index >= 0:
                onset = self._onsets[index]
                elapsed = self._seconds_at(cursor) - self._seconds_at(onset)
                grow = pulse_scale(elapsed)
                if grow != 1.0 and "head" in self.effects:
                    found.update(dict.fromkeys(self._at[onset], grow))
        if awaited:
            found.update(dict.fromkeys(awaited, breath_scale(self._clock())))
        return found

    # Painting ----------------------------------------------------------------------------

    def paint(
        self,
        painter: QPainter,
        layout: Layout,
        zoom: float,
        marks: Mapping[int, Verdict],
        shown: tuple[float, float],
        cursor: Fraction | None = None,
        across: tuple[float, float] | None = None,
    ) -> None:
        """Paint the shadow and the bars for what shows between two heights, in pixels.

        A key still held charges its bar up to ``cursor``, where the music is now. ``across``
        is the part of the layout that shows from left to right, in staff spaces: the bars
        wholly outside it are not painted. None paints them all.
        """
        if self.bars:
            self._paint_bars(painter, layout, zoom, marks, shown, across)
        else:
            self._bars_kept = None  # nothing is kept of a layout whose bars do not show
        if self.shadow:
            self._paint_shadow(painter, layout, zoom, cursor)

    def _bars_of(self, layout: Layout) -> list[_Bar]:
        """The bars of a layout: found once for it, and again only for another layout."""
        kept = self._bars_kept
        if kept is None or kept[0] is not layout:
            kept = self._bars_kept = (layout, _bars(layout, self._events))
        return kept[1]

    def _paint_bars(
        self,
        painter: QPainter,
        layout: Layout,
        zoom: float,
        marks: Mapping[int, Verdict],
        shown: tuple[float, float],
        across: tuple[float, float] | None,
    ) -> None:
        current = theme.score_theme()
        painter.setPen(Qt.PenStyle.NoPen)
        top, bottom = shown
        outline = max(zoom * 0.12, 1.5)
        reach = outline / 2 + 1.0  # how far a bar's outline stands out of it, smoothing included
        first = -math.inf if across is None else across[0] * zoom - reach
        last = math.inf if across is None else across[1] * zoom + reach
        for event_id, box, start, ends in self._bars_of(layout):
            if box.bottom * zoom < top or box.top * zoom > bottom:
                continue
            if ends * zoom < first or start * zoom > last:
                continue
            verdict = marks.get(event_id)
            colour = (
                verdicts.verdict_colour(current, verdict)
                if verdict
                else QColor(current.q("accent"))
            )
            middle = box.middle
            height = (box.bottom - box.top) * zoom
            rect = QRectF(
                start * zoom,
                middle * zoom - height / 2,
                (ends - start) * zoom,
                height,
            )
            radius = min(height * CORNER, rect.width() / 2)
            fill = QColor(colour)
            fill.setAlpha(55)
            painter.setPen(QPen(colour, outline))
            painter.setBrush(fill)
            painter.drawRoundedRect(rect, radius, radius)

    def _paint_shadow(
        self, painter: QPainter, layout: Layout, zoom: float, cursor: Fraction | None
    ) -> None:
        """Every played note: a ring larger than a head, and a bar as long as it was held.

        The ring is drawn around the place, not over it, so a note played right still shows
        around the written head it lands on; the colour is the shadow's own. The bar lies at the
        note's own height, over the written duration bar, and grows while the key is held.
        """
        if self._score is None:
            return
        ink = QColor(theme.score_theme().q("shadow"))
        practiced = [s for s in self._score.staves if not self._staves or s.number in self._staves]
        for note in self._played:
            held = note.end is None
            if held and cursor is not None and cursor > note.start:
                note = replace(note, end=cursor)
            self._shadow_note(painter, layout, zoom, practiced, note, held, ink)

    def _shadow_note(
        self,
        painter: QPainter,
        layout: Layout,
        zoom: float,
        staves: list[Staff],
        note: Played,
        held: bool,
        ink: QColor,
    ) -> None:
        place = self._places.place(layout, staves, note.pitch, note.start, note.end, held)
        if place is None:
            return
        y = place.y * zoom
        x = place.x * zoom
        end = place.end
        if end is not None and end - place.x > RING:
            bar = QColor(ink)
            bar.setAlpha(215)
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(bar)
            height = BAR_HEIGHT * zoom
            rect = QRectF(x + RING * zoom, y - height / 2, (end - place.x - RING) * zoom, height)
            painter.drawRoundedRect(rect, height / 2, height / 2)
        fill = QColor(ink)
        fill.setAlpha(70)
        painter.setPen(QPen(ink, max(zoom * 0.14, 1.5)))
        painter.setBrush(fill)
        painter.drawEllipse(QPointF(x, y), RING * zoom, 0.66 * zoom)
        if abs(place.steps) > 5:
            painter.drawLine(QPointF(x - 1.1 * zoom, y), QPointF(x + 1.1 * zoom, y))


__all__ = [
    "BURST_SECONDS",
    "PracticeDisplay",
    "breath_scale",
    "nearest_staff",
    "pulse_scale",
    "shake_at",
    "spell_midi",
]
