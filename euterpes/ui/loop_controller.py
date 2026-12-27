"""Connects the loop box, the Loop button and the score to the player's loop.

Which bars repeat, in the order a person would try it: switched on with notes selected, the
Loop button repeats the bars those notes are in; otherwise the bars last chosen, by Alt and a
drag over the score or in the Practice panel. Either way the bars are shaded on the score.
"""

from __future__ import annotations

from collections.abc import Callable, Sequence
from fractions import Fraction

from PySide6.QtCore import QObject

from euterpes import settings
from euterpes.core.looping import LoopRegion, Ramp, bars_region
from euterpes.core.model import Bar, Score
from euterpes.i18n import _
from euterpes.services.player import Player
from euterpes.ui.loop_box import CHOOSING_TIP, LoopBox
from euterpes.ui.score_view import ScoreView
from euterpes.ui.transport_bar import TransportBar


class LoopController(QObject):
    """Repeats the bars chosen in the loop box, or with Alt on the score, while playing."""

    def __init__(
        self,
        box: LoopBox,
        player: Player,
        view: ScoreView,
        bar: TransportBar,
        selection: Callable[[], Sequence[Fraction]] = tuple,
    ) -> None:
        super().__init__(box)
        self._selection = selection
        """The written positions of the selected notes, whose bars the Loop button repeats."""
        self._box = box
        self._player = player
        self._view = view
        self._bar = bar
        self._bars: Sequence[Bar] = ()
        self._applied: tuple[LoopRegion | None, Ramp | None] | None = None
        box.changed.connect(self.apply)
        bar.loop_toggled.connect(self._switched)
        view.bars_chosen.connect(self._chosen)

    def set_score(self, score: Score) -> None:
        """A new reading of the text: offer its bar numbers, and keep the loop where it fits."""
        self._bars = score.bars
        numbers = [bar.number for bar in score.bars]
        if numbers:
            self._box.set_bar_range(min(numbers), max(numbers))
        self.apply()

    def apply(self) -> None:
        """Give the player the loop the box describes, and shade it on the score."""
        region = bars_region(self._bars, *self._box.bars) if self._box.enabled else None
        ramp = self._box.ramp if region is not None else None
        self._bar.show_loop(self._box.enabled, "" if region is None else self._words())
        self._view.set_loop(
            None if region is None else region.start, None if region is None else region.end
        )
        if (region, ramp) != self._applied:
            self._applied = (region, ramp)
            self._player.set_loop(region, ramp)

    def _words(self) -> str:
        """Which bars repeat, for the Loop button to say."""
        first, last = sorted(self._box.bars)
        if first == last:
            return _("Bar {number}").format(number=first)
        return _("Bars {first} to {last}").format(first=first, last=last)

    def _chosen(self, first: int, last: int) -> None:
        """Bars chosen on the score, by index: repeat them."""
        settings.put(settings.LOOP_TOLD, True)  # whoever does it need not be told how
        self._repeat(self._bars[first].number, self._bars[last].number)

    def _repeat(self, first: int, last: int) -> None:
        """Repeat the bars from one number to another."""
        self._box.set_bars(first, last)
        self._box.set_enabled(True)
        self.apply()

    def loop_from(self, position: Fraction) -> None:
        """Repeat from the bar here: to the loop's end when it is later, else to the last bar."""
        after = [bar.number for bar in self._bars if bar.end > position]
        if after:
            end = max(self._box.bars) if self._box.enabled else 0
            self._repeat(after[0], end if end >= after[0] else max(after))

    def loop_to(self, position: Fraction) -> None:
        """Repeat up to the bar here: from the loop's start when it is earlier, else the first."""
        until = [bar.number for bar in self._bars if bar.start <= position]
        if until:
            start = min(self._box.bars)
            looped = self._box.enabled and start <= until[-1]
            self._repeat(start if looped else min(until), until[-1])

    def _switched(self, on: bool) -> None:
        """The Loop button: switched on, it repeats the bars of the selected notes, if any."""
        if on:
            self._choose_selected_bars()
        self._box.set_enabled(on)
        if on and not settings.get(settings.LOOP_TOLD):
            told = self._view.tell_at_loop(_(CHOOSING_TIP))
            settings.put(settings.LOOP_TOLD, told)

    def _choose_selected_bars(self) -> None:
        onsets = list(self._selection())
        found = [i for i, bar in enumerate(self._bars) for o in onsets if bar.start <= o < bar.end]
        if found:
            self._box.set_bars(self._bars[min(found)].number, self._bars[max(found)].number)
