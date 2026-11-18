"""Connects the loop box, the Loop button and the score to the player's loop."""

from __future__ import annotations

from collections.abc import Sequence

from PySide6.QtCore import QObject

from euterpes.core.looping import LoopRegion, Ramp, bars_region
from euterpes.core.model import Bar, Score
from euterpes.services.player import Player
from euterpes.ui.loop_box import LoopBox
from euterpes.ui.score_view import ScoreView
from euterpes.ui.transport_bar import TransportBar


class LoopController(QObject):
    """Repeats the bars chosen in the loop box, or with Alt on the score, while playing."""

    def __init__(self, box: LoopBox, player: Player, view: ScoreView, bar: TransportBar) -> None:
        super().__init__(box)
        self._box = box
        self._player = player
        self._view = view
        self._bar = bar
        self._bars: Sequence[Bar] = ()
        self._applied: tuple[LoopRegion | None, Ramp | None] | None = None
        box.changed.connect(self.apply)
        bar.loop_toggled.connect(box.set_enabled)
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
        self._bar.show_loop(self._box.enabled)
        self._view.set_loop(
            None if region is None else region.start, None if region is None else region.end
        )
        if (region, ramp) != self._applied:
            self._applied = (region, ramp)
            self._player.set_loop(region, ramp)

    def _chosen(self, first: int, last: int) -> None:
        """Bars chosen on the score, by index: repeat them."""
        self._box.set_bars(self._bars[first].number, self._bars[last].number)
        self._box.set_enabled(True)
        self.apply()
