"""The loop box: which bars repeat, and whether each pass starts slower and speeds up.

Only widgets and settings: the loop controller turns the choices into a loop of the player.
"""

from __future__ import annotations

from PySide6.QtCore import Signal
from PySide6.QtWidgets import QCheckBox, QGridLayout, QLabel, QSpinBox, QWidget

from euterpes import settings
from euterpes.core.looping import MAX_PERCENT, MIN_PERCENT, Ramp
from euterpes.i18n import N_, _

MAX_STEP = 25
"""The most per cent a pass may be faster than the one before."""

CHOOSING_TIP = N_("Alt and drag over the bars of the score to choose them")


class LoopBox(QWidget):
    """Choices for repeating bars, remembered between sessions."""

    changed = Signal()
    """Any choice changed."""

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._on = QCheckBox(_("Repeat bars"))
        self._from = QSpinBox()
        self._to = QSpinBox()
        self._slower = QCheckBox(_("Start slower, then speed up"))
        self._start = QSpinBox()
        self._step = QSpinBox()
        self._build()
        self.restore()
        self._connect()

    def _build(self) -> None:
        self._on.setToolTip(_(CHOOSING_TIP))
        for box in (self._from, self._to):
            box.setRange(0, 9999)
        self._start.setRange(MIN_PERCENT, MAX_PERCENT)
        self._start.setSingleStep(5)
        self._start.setSuffix(" %")
        self._step.setRange(0, MAX_STEP)
        self._step.setSuffix(" %")
        grid = QGridLayout(self)
        grid.setContentsMargins(0, 0, 0, 0)
        grid.addWidget(self._on, 0, 0, 1, 4)
        grid.addWidget(QLabel(_("From bar")), 1, 0)
        grid.addWidget(self._from, 1, 1)
        grid.addWidget(QLabel(_("to")), 1, 2)
        grid.addWidget(self._to, 1, 3)
        grid.addWidget(self._slower, 2, 0, 1, 4)
        grid.addWidget(QLabel(_("Begin at")), 3, 0)
        grid.addWidget(self._start, 3, 1)
        grid.addWidget(QLabel(_("Faster by")), 4, 0)
        grid.addWidget(self._step, 4, 1)
        grid.addWidget(QLabel(_("each time")), 4, 2, 1, 2)

    def restore(self) -> None:
        """Show the choices as the settings hold them, as when Options changed them."""
        self._on.setChecked(settings.get(settings.LOOP_ON))
        self._slower.setChecked(settings.get(settings.LOOP_SLOWER))
        self._start.setValue(settings.get(settings.LOOP_START_PERCENT))
        self._step.setValue(settings.get(settings.LOOP_STEP_PERCENT))
        self._from.setValue(settings.get(settings.LOOP_FROM))
        self._to.setValue(settings.get(settings.LOOP_TO))
        self._show_ramp()

    def _connect(self) -> None:
        self._on.toggled.connect(lambda on: self._remember(settings.LOOP_ON, on))
        self._from.valueChanged.connect(lambda n: self._remember(settings.LOOP_FROM, n))
        self._to.valueChanged.connect(lambda n: self._remember(settings.LOOP_TO, n))
        self._slower.toggled.connect(self._ramp_toggled)
        self._start.valueChanged.connect(lambda n: self._remember(settings.LOOP_START_PERCENT, n))
        self._step.valueChanged.connect(lambda n: self._remember(settings.LOOP_STEP_PERCENT, n))

    def _remember(self, key: str, value: object) -> None:
        settings.put(key, value)
        self.changed.emit()

    def _ramp_toggled(self, on: bool) -> None:
        self._show_ramp()
        self._remember(settings.LOOP_SLOWER, on)

    def _show_ramp(self) -> None:
        for box in (self._start, self._step):
            box.setEnabled(self._slower.isChecked())

    # Choices -----------------------------------------------------------------------------

    @property
    def enabled(self) -> bool:
        """Whether the bars repeat."""
        return self._on.isChecked()

    def set_enabled(self, enabled: bool) -> None:
        """Repeat the bars, or stop repeating."""
        self._on.setChecked(enabled)

    @property
    def bars(self) -> tuple[int, int]:
        """The numbers of the first and the last bar to repeat."""
        return self._from.value(), self._to.value()

    def set_bars(self, first: int, last: int) -> None:
        """Choose the bars to repeat, by their printed numbers."""
        self._from.setValue(first)
        self._to.setValue(last)

    def set_bar_range(self, lowest: int, highest: int) -> None:
        """Offer the bar numbers of the score; choices outside it are brought inside."""
        for box in (self._from, self._to):
            box.blockSignals(True)
            box.setRange(lowest, max(lowest, highest))
            box.blockSignals(False)

    @property
    def ramp(self) -> Ramp | None:
        """How each pass speeds up, or None to keep the tempo."""
        if not self._slower.isChecked():
            return None
        return Ramp(self._start.value(), self._step.value())
