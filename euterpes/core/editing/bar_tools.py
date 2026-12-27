"""The Bar tools: choosing whole bars on the staff, and inserting, copying and moving them.

Shared by the desktop's staff editor and the Android app's (ADR 9 §6, ADR 11), with the ⊕ signs
that show on the bar lines while a Bar tool is armed.
"""

from __future__ import annotations

from collections.abc import Callable, Iterable, Sequence
from dataclasses import dataclass
from fractions import Fraction

from euterpes.core.engraving import Layout, Place
from euterpes.core.lilypond import Document
from euterpes.core.lilypond.bar_edits import (
    clear_bars,
    delete_bars,
    duplicate_bars,
    insert_bar,
    move_bars,
)
from euterpes.core.lilypond.editing import TextEdit
from euterpes.core.model import Bar
from euterpes.core.text import N_

CLICK_A_BAR = N_("Click inside a bar to select it")
ONE_BAR = N_("Bar {number} of {count}: Ins adds, Ctrl+D copies, Del removes, Alt+arrows move")
SOME_BARS = N_("Bars {first} to {last}: Ctrl+D copies, Del removes, Alt+arrows move")
NO_BAR = N_("Click a bar with a Bar tool first, or select a note in it")

RADIUS = 0.8
"""The radius of a ⊕, in staff spaces."""
ABOVE = 2.0
"""How far above a staff's top line the middle of its ⊕ stands, in staff spaces."""
REACH = 0.3
"""How far outside its circle a click still finds a ⊕, in staff spaces."""


@dataclass(frozen=True, slots=True)
class BarHost:
    """What the Bar tools ask of the staff editor.

    Attributes:
        document: Gives the score's text as it was last read.
        say: Tells which bars are chosen now and what can be done with them.
        refuse: Says why a click or a command did nothing.
        chosen: Gives the selected events.
        choose: Selects these events.
        apply: Makes an edit and reads the score again; None when it was refused.
        edited: Says an edit was made.
        translate: Puts a message in the player's language, or the interface's own words.
    """

    document: Callable[[], Document]
    say: Callable[[str], None]
    refuse: Callable[[str], None]
    chosen: Callable[[], list[int]]
    choose: Callable[[list[int]], None]
    apply: Callable[..., TextEdit | None]
    edited: Callable[[], None]
    translate: Callable[[str], str] = str


class BarTools:
    """Whole bars as a selection: of every staff, or of the one a "this staff" tool chose.

    Attributes:
        scope: The staff a bar selection is scoped to; -1 every staff; None when the
            selection is not one of bars.
    """

    def __init__(self, host: BarHost) -> None:
        self._host = host
        self.scope: int | None = None
        self._range = (0, 0)
        """The first and last bar of a bar selection, while ``scope`` says there is one."""
        self._anchor = 0
        """The bar a plain click chose, which a Shift-click reaches out from."""

    def forget(self) -> None:
        """The selection is no longer one of bars."""
        self.scope = None

    def follow(self) -> None:
        """Take the bars chosen as those their notes are in now, in a text changed elsewhere."""
        scope, self.scope = self.scope, None
        bars = self.chosen()
        if scope is None or bars is None or scope >= len(self._host.document().score.staves):
            return
        self.scope, self._range = scope, bars
        self._anchor = min(max(self._anchor, bars[0]), bars[1])

    # Choosing ---------------------------------------------------------------------------------

    def chosen(self) -> tuple[int, int] | None:
        """The first and last bar (indices) chosen, or holding the selected notes; or None."""
        selected = self._host.chosen()
        if self.scope is not None and selected:
            return self._range
        score = self._host.document().score
        onsets = [e.onset for e in score.events() if e.id in set(selected)]
        found = [i for i, bar in enumerate(score.bars) for o in onsets if bar.start <= o < bar.end]
        return (min(found), max(found)) if found else None

    def select_of(self, event_id: int, this_staff: bool, reach: bool = False) -> None:
        """An armed Bar tool clicked a note: its bar is selected (ADR 9 §6, 'Read')."""
        events = self._host.document().score.events()
        event = next((e for e in events if e.id == event_id), None)
        if event is None:
            return
        index = self._bar_at(event.onset)
        if index is not None:
            self.pick(index, self._staff_index_of(event_id) if this_staff else None, reach)

    def select_at(self, place: Place, this_staff: bool, reach: bool = False) -> None:
        """An armed Bar tool clicked a bar's empty space: the bar is selected, tinted."""
        index = self._bar_at(place.position)
        if index is None:
            self._host.refuse(self._host.translate(CLICK_A_BAR))
            return
        self.pick(index, place.staff if this_staff else None, reach)

    def _staff(self) -> int | None:
        """The one staff a bar selection is scoped to; None for every staff."""
        return None if self.scope is None or self.scope < 0 else self.scope

    def _bar_at(self, position: Fraction) -> int | None:
        """The index of the bar holding a written position."""
        bars = self._host.document().score.bars
        return next((i for i, bar in enumerate(bars) if bar.start <= position < bar.end), None)

    def pick(self, index: int, staff: int | None, reach: bool) -> None:
        """Choose a bar; with ``reach`` (Shift), every bar from the one chosen first to it.

        A reach keeps the staff the first click chose.
        """
        if reach and self.scope is not None:
            staff = self._staff()
            first, last = sorted((self._anchor, index))
        else:
            self._anchor = first = last = index
        self._select(first, last, staff)

    def _select(self, first: int, last: int, staff: int | None) -> None:
        """Select the events of some bars — one staff's when scoped — and say what can be done."""
        score = self._host.document().score
        begin, end = score.bars[first].start, score.bars[last].end
        events = [e for e in score.events() if begin <= e.onset < end]
        if staff is not None and staff < len(score.staves):
            mine = {e.id for voice in score.staves[staff].voices for e in voice.events}
            events = [e for e in events if e.id in mine]
        self._host.choose([e.id for e in events])
        self.scope = -1 if staff is None else staff
        self._range = (first, last)
        self._host.say(self.words())

    def words(self) -> str:
        """Which bars are chosen and what can be done with them; empty when none are."""
        bars = self._host.document().score.bars
        first, last = self._range
        if self.scope is None or last >= len(bars):
            return ""
        if first == last:
            return self._host.translate(ONE_BAR).format(number=bars[first].number, count=len(bars))
        return self._host.translate(SOME_BARS).format(
            first=bars[first].number, last=bars[last].number
        )

    def _staff_index_of(self, event_id: int) -> int | None:
        """The index of the staff holding an event, for a this-staff bar selection."""
        score = self._host.document().score
        return next(
            (
                index
                for index, staff in enumerate(score.staves)
                if any(event_id == e.id for voice in staff.voices for e in voice.events)
            ),
            None,
        )

    # Changing ---------------------------------------------------------------------------------

    def act(self, action: str) -> None:
        """Do something to whole bars.

        ``action`` is ``insert``, ``append``, ``duplicate``, ``delete``, ``clear``, ``left``
        or ``right``. It works on the bars of the selection: on one staff when the
        "this staff" Bar tool chose them, otherwise on every staff. The bars worked on
        stay selected.
        """
        scope = self._staff()
        bars = self.chosen()
        if action == "append":
            count = len(self._host.document().score.bars)
            self._edit((count, count), scope, insert_bar, count, scope)
            return
        if bars is None:
            self._host.refuse(self._host.translate(NO_BAR))
            return
        if action in _ON_CHOSEN_BARS:
            _ON_CHOSEN_BARS[action](self, *bars, scope)

    def move_to(self, to: int) -> None:
        """Move the chosen bars so that the first of them becomes the bar at index ``to``."""
        bars = self.chosen()
        if bars is None:
            return
        first, last = bars
        scope = self._staff()
        self._edit((to, to + last - first), scope, move_bars, first, last, to, scope)

    def insert_at(self, index: int, staff: int | None) -> None:
        """A ⊕ was clicked: an empty bar there, on its staff or on every staff."""
        self._edit((index, index), staff, insert_bar, index, staff)

    def dropped(self, source: int, target: int, staff: int | None) -> None:
        """A bar was dragged onto another: it, or the bars chosen with it, moves there.

        ``staff`` is the one a bar not yet chosen is dragged on, None for every staff.
        """
        chosen = self.chosen() if self.scope is not None else None
        if chosen is None or not chosen[0] <= source <= chosen[1]:
            self.pick(source, staff, reach=False)
            chosen = (source, source)
        first, last = chosen
        room = len(self._host.document().score.bars) - (last - first + 1)
        to = max(0, min(first + target - source, room))
        if to != first:
            self.move_to(to)

    def _insert_before(self, first: int, _last: int, scope: int | None) -> None:
        self._edit((first, first), scope, insert_bar, first, scope)

    def _duplicate(self, first: int, last: int, scope: int | None) -> None:
        copies = (last + 1, 2 * last - first + 1)
        self._edit(copies, scope, duplicate_bars, first, last, scope)

    def _empty(self, first: int, last: int, scope: int | None) -> None:
        self._edit((first, last), scope, clear_bars, first, last, scope)

    def _take_out(self, first: int, last: int, scope: int | None) -> None:
        self._edit((first, first), scope, delete_bars, first, last, scope)

    def _edit(
        self,
        then: tuple[int, int],
        scope: int | None,
        make: Callable[..., TextEdit],
        *arguments: object,
    ) -> None:
        """Make an edit of whole bars, then select the bars ``then``: first and last index."""
        if self._host.apply(make, *arguments) is None:
            return
        count = len(self._host.document().score.bars)
        if count:
            first, last = (max(0, min(index, count - 1)) for index in then)
            self._select(first, last, scope)
        self._host.edited()


_ON_CHOSEN_BARS: dict[str, Callable[[BarTools, int, int, int | None], None]] = {
    "insert": BarTools._insert_before,
    "duplicate": BarTools._duplicate,
    "clear": BarTools._empty,
    "delete": BarTools._take_out,
    "left": lambda bars, first, _last, _scope: bars.move_to(first - 1),
    "right": lambda bars, first, _last, _scope: bars.move_to(first + 1),
}
"""What each action does to the chosen bars: first, last, and the staff or None."""


# The ⊕ signs ------------------------------------------------------------------------------


@dataclass(frozen=True, slots=True)
class Handle:
    """One ⊕: where it is, the bar a click writes a new one before, and on which staff.

    Attributes:
        system: The line of music it stands on.
        x: Its middle, in the layout's staff spaces.
        y: Its middle.
        index: The bar the new one goes before; the number of bars for the one at the end.
        staff: The only staff that gets the bar, or None for every staff.
    """

    system: int
    x: float
    y: float
    index: int
    staff: int | None


def handles(layout: Layout, bars: Sequence[Bar], per_staff: bool) -> list[Handle]:
    """The ⊕ signs of a layout: above each bar line, once, or once for each staff."""
    found: list[Handle] = []
    for index, system_index, x in layout.barlines([bar.start for bar in bars]):
        system = layout.systems[system_index]
        if per_staff:
            numbers = system.staff_numbers or tuple(range(len(system.staff_tops)))
            found.extend(
                Handle(system_index, x, top - ABOVE, index, number)
                for top, number in zip(system.staff_tops, numbers, strict=True)
            )
        else:
            found.append(Handle(system_index, x, system.staff_tops[0] - ABOVE, index, None))
    return found


def handle_at(
    shown: Iterable[Handle], x: float, y: float, within: float = RADIUS + REACH
) -> Handle | None:
    """The ⊕ nearest a point of the layout and within so far of it, or None."""
    near = [(h, (h.x - x) ** 2 + (h.y - y) ** 2) for h in shown]
    near = [item for item in near if item[1] <= within**2]
    return min(near, key=lambda item: item[1])[0] if near else None
