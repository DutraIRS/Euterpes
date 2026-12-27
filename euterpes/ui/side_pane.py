"""The panes that fold away: the one at the left of the score, and the piano under it.

:class:`SidePane` owns the divide beside the score, with its sash and folding tab. It holds one
panel for each use (the text of the score, the practice settings), shows the one in use, and
keeps for each whether it is open and how wide it was left. :class:`PianoFold` does the same
for the piano, which folds down behind a strip.
"""

from __future__ import annotations

from dataclasses import dataclass

from PySide6.QtCore import QObject, Qt, Signal
from PySide6.QtWidgets import QSplitter, QVBoxLayout, QWidget

from euterpes import settings
from euterpes.ui.text_ribbon import CollapseButton, FoldStrip, PanelSash

NARROWEST_SCORE = 200
"""The least width left to the score when the pane takes its width, in pixels."""


@dataclass(frozen=True, slots=True)
class Panel:
    """What the pane may hold.

    Attributes:
        widget: The panel itself.
        open_key: The setting that says whether it is open.
        width_key: The setting that keeps its width.
        words: What the folding tab says: to hide it, to show it, and a tooltip for each,
            or None to use the words.
        minimum: The least useful width, instead of the widget's size hint.
    """

    widget: QWidget
    open_key: str
    width_key: str
    words: tuple[str, str, str | None, str | None]
    minimum: int = 0


class SidePane(QObject):
    """The pane at the left of the score, one panel at a time, behind a sash and a tab."""

    folded = Signal(str, bool)
    """A panel was opened or folded away: its name, and whether it is open."""
    settled = Signal()
    """The pane has come to a width, which leaves what is beside it more room or less."""

    def __init__(self, beside: QWidget, column: QVBoxLayout) -> None:
        """Put the pane and ``beside`` it, side by side, into ``column``."""
        super().__init__(column.parentWidget())
        self.left = QWidget()
        self._holder = QVBoxLayout(self.left)
        self._holder.setContentsMargins(0, 0, 0, 0)
        self._holder.setSpacing(0)
        self.splitter = QSplitter(Qt.Orientation.Horizontal)
        self.splitter.addWidget(self.left)
        self.splitter.addWidget(beside)
        self.splitter.setStretchFactor(0, 0)
        self.splitter.setStretchFactor(1, 1)
        self.splitter.setSizes([380, 900])
        self.splitter.setCollapsible(0, True)
        self.splitter.setCollapsible(1, False)
        column.addWidget(self.splitter, 1)
        # The sash is made after the splitter joins a layout: a widget whose parent is not
        # settled would be swallowed by the splitter as an extra pane.
        self.sash = PanelSash(self.splitter)
        self.tab = CollapseButton(self.sash)
        self._panels: dict[str, Panel] = {}
        self._current = ""
        self.splitter.splitterMoved.connect(lambda _pos, _index: self._moving(self._width()))
        self.sash.drag_finished.connect(self.resized)
        self.tab.clicked.connect(self.toggle)

    def add_panel(self, name: str, panel: Panel) -> None:
        """Give the pane another panel, not yet shown."""
        self._panels[name] = panel
        self._holder.addWidget(panel.widget)
        panel.widget.setVisible(False)

    def show(self, name: str) -> None:
        """Make a panel the pane's, open or folded as it was left."""
        self._current = name
        self.sync()

    def is_open(self, name: str = "") -> bool:
        """Whether a panel, by default the one in use, is open."""
        panel = self._panels[name or self._current]
        return bool(settings.get(panel.open_key))

    def set_open(self, name: str, shown: bool) -> None:
        """Open a panel or fold it away, keeping the width it had."""
        panel = self._panels[name]
        changed = shown != self.is_open(name)
        width = self._width()
        if not shown and name == self._current and width >= self.floor():
            settings.put(panel.width_key, width)  # to come back at this width
        settings.put(panel.open_key, shown)
        self.sync()
        if changed:
            self.folded.emit(name, shown)

    def toggle(self) -> None:
        """Fold the panel in use away, or bring it back."""
        self.set_open(self._current, not self.is_open())

    def floor(self, name: str = "") -> int:
        """The least useful width of the pane among the panels it holds."""
        if name or self._current:
            panel = self._panels[name or self._current]
            return panel.minimum or max(
                panel.widget.minimumSizeHint().width(), panel.widget.minimumWidth()
            )
        return max(self.floor(panel) for panel in self._panels)

    def narrow(self) -> None:
        """Start every panel at the least width."""
        for name, panel in self._panels.items():
            settings.put(panel.width_key, self.floor(name))
        self.left.setMinimumWidth(self.floor())

    def sync(self) -> None:
        """Show the panel in use at the width it was left at, or fold the pane."""
        if not self._current:
            return
        shown = self.is_open()
        for name, panel in self._panels.items():
            panel.widget.setVisible(name == self._current and shown)
        self.left.setVisible(shown)
        current = self._panels[self._current]
        self.tab.set_words(*current.words)
        self.tab.set_text_shown(shown)
        if shown:
            self._widen(current)
        self.settled.emit()

    def _widen(self, panel: Panel) -> None:
        """Give an open panel the width it was left at."""
        sizes = self.splitter.sizes()
        if len(sizes) < 2:
            return
        floor = self.floor()
        self.left.setMinimumWidth(floor)
        width = max(int(settings.get(panel.width_key)), floor)
        if abs(sizes[0] - width) > 2:
            self.splitter.setSizes([width, max(sum(sizes) - width, NARROWEST_SCORE)])

    def resized(self, width: int) -> None:
        """Remember the pane's width, or fold it when it was dragged shut."""
        if width == 0 and self.is_open():
            self.set_open(self._current, False)
        elif width >= self.floor():
            settings.put(self._panels[self._current].width_key, width)
            self.settled.emit()

    def _moving(self, width: int) -> None:
        """Remember useful widths while dragging; only a finished drag may fold the pane."""
        if width >= self.floor():
            settings.put(self._panels[self._current].width_key, width)

    def _width(self) -> int:
        sizes = self.splitter.sizes()
        return sizes[0] if sizes else 0


class PianoFold(QWidget):
    """The piano with the strip over it that it folds down behind, and the strip's tab."""

    def __init__(self, keyboard: QWidget, words: tuple[str, str]) -> None:
        super().__init__()
        self.keyboard = keyboard
        self._words = words
        under = QVBoxLayout(self)
        under.setContentsMargins(0, 0, 0, 0)
        under.setSpacing(0)
        self.strip = FoldStrip()
        under.addWidget(self.strip)
        under.addWidget(keyboard)
        self.tab: CollapseButton | None = None

    def add_tab(self, page: QWidget) -> None:
        """Stand the folding tab on ``page``, above the strip: the fold is too thin to hold it.

        Call once the fold is in the page's layout.
        """
        self.tab = CollapseButton(self.strip, page, lying=True, end="end", words=self._words)
        self.tab.clicked.connect(self.toggle)
        self.restore()

    def toggle(self) -> None:
        """Send the piano down, or bring it back."""
        self.set_open(self.keyboard.isHidden())

    def set_open(self, shown: bool) -> None:
        """Show the piano or fold it down behind its strip, and remember it."""
        settings.put(settings.PRACTICE_PIANO, shown)
        self.keyboard.setVisible(shown)
        if self.tab is not None:
            self.tab.set_text_shown(shown)

    def restore(self) -> None:
        """Lay the piano out as it was left."""
        self.set_open(bool(settings.get(settings.PRACTICE_PIANO)))
