"""What the score shows while you practice, each part a switch of its own.

- **Shadow:** the notes you played, drawn faintly on the staff at the pitch and the moment
  you played them, so early, late and wrong notes can be seen against the music.
- **Pulse:** the notes at the playback cursor swell and shrink once as it reaches them; the
  chord the music waits for breathes gently until it is played.
- **Bars:** after each note head a bar as long as the note lasts, as in a piano roll, ending
  where the note ends on the line.
- **Effects:** as in a rhythm game, a note you hit bursts: a halo, a glow, sparks, stars,
  hearts or fireworks, as chosen in Options (:mod:`euterpes.ui.burst_effects` paints them).
  The halo and glow are green when it was right and in time, amber when it was right but early
  or late; the particles shine in every colour. A wrong or missed note does not burst; its
  colour says it.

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

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QPainter, QPen

from euterpes.core.engraving import Layout, System
from euterpes.core.engraving.notation import staff_position, y_of
from euterpes.core.model import Event, EventKind, Score, Staff
from euterpes.core.pitch import Pitch
from euterpes.core.practice import Judgement, Verdict
from euterpes.services.practice import Played
from euterpes.ui import theme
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
"""The thickness of a duration bar, in staff spaces."""

RING = 0.85
"""Half the width of the ring drawn around a played note, in staff spaces."""

BURST_SECONDS = 0.7
"""How long the effects of a note you hit last."""

_BURST_COLOURS = {Verdict.CORRECT: "success", Verdict.EARLY: "warning", Verdict.LATE: "warning"}
"""The colour each verdict bursts in; the others do not burst."""

_SHARP_SPELLING = (
    (0, 0), (0, 1), (1, 0), (1, 1), (2, 0), (3, 0), (3, 1), (4, 0), (4, 1), (5, 0), (5, 1), (6, 0),
)  # fmt: skip

_VERDICT_COLOURS = {
    Verdict.CORRECT: "success",
    Verdict.EARLY: "warning",
    Verdict.LATE: "warning",
    Verdict.WRONG: "danger",
    Verdict.MISSED: "missed",
}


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


def spell_midi(midi: int) -> Pitch:
    """A MIDI number as a pitch, with sharps: enough to place a played note on the staff."""
    step, alter = _SHARP_SPELLING[midi % 12]
    return Pitch(step, alter, midi // 12 - 1)


def nearest_staff(midi: int, staves: Iterable[Staff], position: Fraction) -> Staff | None:
    """The staff a played pitch sits nearest the middle of, in its clef at a moment."""
    pitch = spell_midi(midi)
    return min(
        staves,
        key=lambda staff: abs(staff_position(pitch, staff.clef_at(position))),
        default=None,
    )


class PracticeDisplay:
    """The switches of the practice view, the notes it draws, and how it draws them."""

    def __init__(self, clock: Callable[[], float] = time.monotonic) -> None:
        self._clock = clock
        self.shadow = False
        self.pulse = False
        self.effects: set[str] = set()
        self.bars = False
        self._score: Score | None = None
        self._seconds_at: Callable[[Fraction], float] | None = None
        self._onsets: list[Fraction] = []
        self._at: dict[Fraction, list[int]] = {}
        self._events: dict[int, Event] = {}
        self._played: tuple[Played, ...] = ()
        self._staves: frozenset[int] = frozenset()
        self._bursts: dict[int, tuple[float, str]] = {}

    @property
    def active(self) -> bool:
        """Whether any part is switched on."""
        return self.shadow or self.pulse or bool(self.effects) or self.bars

    # The effects of a note you hit -------------------------------------------------------

    def hit(self, judgements: Iterable[Judgement]) -> None:
        """Start the chosen effects on every note just played right: in time, or nearly."""
        if not self.effects - {"head"}:
            return
        now = self._clock()
        for judgement in judgements:
            role = _BURST_COLOURS.get(judgement.verdict)
            if role is not None and judgement.event_id is not None:
                self._bursts[judgement.event_id] = (now, role)

    def bursts(self) -> list[tuple[int, float, str]]:
        """The notes bursting now: event, progress and colour. Spent ones go.

        Progress runs from 0 to 1 over :data:`BURST_SECONDS`, and on past 1 while fireworks
        are still in the air.
        """
        now = self._clock()
        live = []
        life = lifetime(self.effects)
        for event_id, (start, role) in list(self._bursts.items()):
            progress = (now - start) / BURST_SECONDS
            if 0.0 <= progress < life:
                live.append((event_id, progress, role))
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
        if "shake" not in self.effects:
            return []
        now = self._clock()
        found = []
        for event_id, (start, _role) in self._bursts.items():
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
        """How much bigger to draw the heads of some events right now."""
        if not self.pulse:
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
        top: float,
        bottom: float,
        cursor: Fraction | None = None,
    ) -> None:
        """Paint the shadow and the bars for what shows between two heights, in pixels.

        A key still held charges its bar up to ``cursor``, where the music is now.
        """
        if self.bars:
            self._paint_bars(painter, layout, zoom, marks, top, bottom)
        if self.shadow:
            self._paint_shadow(painter, layout, zoom, cursor)

    def _paint_bars(
        self,
        painter: QPainter,
        layout: Layout,
        zoom: float,
        marks: Mapping[int, Verdict],
        top: float,
        bottom: float,
    ) -> None:
        current = theme.score_theme()
        painter.setPen(Qt.PenStyle.NoPen)
        for box, event_id, note in layout.targets:
            event = self._events.get(event_id)
            if note is None or event is None or box.bottom * zoom < top or box.top * zoom > bottom:
                continue
            ends = self._bar_end(layout, event)
            if ends is None or ends - box.right < 0.4:
                continue
            verdict = marks.get(event_id)
            colour = QColor(current.q(_VERDICT_COLOURS[verdict] if verdict else "accent"))
            colour.setAlpha(120)
            painter.setBrush(colour)
            middle = (box.top + box.bottom) / 2
            rect = QRectF(
                box.right * zoom,
                (middle - BAR_HEIGHT / 2) * zoom,
                (ends - box.right) * zoom,
                BAR_HEIGHT * zoom,
            )
            painter.drawRoundedRect(rect, rect.height() / 2, rect.height() / 2)

    @staticmethod
    def _bar_end(layout: Layout, event: Event) -> float | None:
        """Where a note ends on its line, in staff spaces: at the next column, or the line's end."""
        index = layout.system_of(event.onset)
        if index is None:
            return None
        system = layout.systems[index]
        if event.end >= system.end:
            return system.stops[-1].x - 0.8
        place = layout.cursor(event.end)
        return None if place is None else place.x - 0.5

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
            if note.end is None and cursor is not None and cursor > note.start:
                note = replace(note, end=cursor)
            self._shadow_note(painter, layout, zoom, practiced, note, ink)

    def _shadow_note(
        self,
        painter: QPainter,
        layout: Layout,
        zoom: float,
        staves: list[Staff],
        note: Played,
        ink: QColor,
    ) -> None:
        position = note.start
        index = layout.system_of(position)
        place = layout.cursor(position)
        staff = nearest_staff(note.pitch, staves, position)
        if index is None or place is None or staff is None:
            return
        system = layout.systems[index]
        spot = self._staff_top(system, staff)
        if spot is None:
            return
        steps = staff_position(spell_midi(note.pitch), staff.clef_at(position))
        y = y_of(steps, spot) * zoom
        x = place.x * zoom
        end = self._held_until(layout, note, index)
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
        if abs(steps) > 5:
            painter.drawLine(QPointF(x - 1.1 * zoom, y), QPointF(x + 1.1 * zoom, y))

    @staticmethod
    def _held_until(layout: Layout, note: Played, system: int) -> float | None:
        """Where a played note was let go, in staff spaces on its own line; None if not yet."""
        if note.end is None:
            return None
        line = layout.systems[system]
        if note.end >= line.end:
            return line.stops[-1].x
        place = layout.cursor(note.end)
        return None if place is None else place.x

    @staticmethod
    def _staff_top(system: System, staff: Staff) -> float | None:
        numbers = system.staff_numbers or tuple(range(len(system.staff_tops)))
        return system.staff_tops[numbers.index(staff.number)] if staff.number in numbers else None
