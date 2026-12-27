"""How the score is shown: its zoom, pages or scroll, paper and spacing, cursor and colours."""

from __future__ import annotations

from collections.abc import Callable

from PySide6.QtCore import QObject, QPointF, Qt, QTimer
from PySide6.QtWidgets import QWidget

from euterpes import settings
from euterpes.i18n import _
from euterpes.ui import burst_effects, names, papers
from euterpes.ui.export_controller import title_gaps
from euterpes.ui.window_parts import Parts
from euterpes.ui.window_ribbon import WindowRibbon

SHEET_FILL = 0.92
"""The share of the view a fitted sheet's width takes, leaving a rim on each side."""


class ScoreDisplay(QObject):
    """Keeps the score view as the settings and the ribbon's View tab say."""

    def __init__(self, window: QWidget, parts: Parts, ribbon: WindowRibbon) -> None:
        super().__init__(window)
        self._view = parts.view
        self._scroll = parts.scroll
        self._bar = parts.bar
        self._tuner = parts.tuner
        self._keyboard = parts.keyboard
        self._ribbon = ribbon
        self.fitting = False
        """Whether the zoom follows the window so a sheet fits, until zoomed by hand."""
        self.zoom_elsewhere: Callable[[float], bool] = lambda _factor: False
        """Zooms what stands in the score's place, a game of the Practice page; False if none."""

    def listen(self) -> None:
        """Take what the view and the bar ask."""
        self._view.zoom_requested.connect(self.zoom)
        self._view.page_changed.connect(self.update_page_label)
        self._view.physical_scale_changed.connect(self.refit)
        self._scroll.verticalScrollBar().valueChanged.connect(self.update_page_label)
        self._bar.constant_speed_toggled.connect(self.set_constant_speed)
        self._wheel = QTimer(self._view)
        self._wheel.setSingleShot(True)
        self._wheel.setInterval(120)
        self._wheel.timeout.connect(self.settle)
        self._pending = 1.0
        self._held: QPointF | None = None

    def restore(self) -> None:
        """Show the score as it was last shown."""
        constant = settings.get(settings.CONSTANT_SPEED)
        self._bar.show_constant_speed(constant)
        self._view.set_constant_speed(constant)
        self._view.set_zoom(settings.get(settings.SCORE_ZOOM))
        names.refresh()
        self.apply_effect_palette()
        self.apply_cursor_style()
        self.apply_reading_aids()
        self._view.set_page_size(*self.paper_spaces())
        self.spacing_changed()
        self._apply_page_layout()
        if settings.get(settings.SCORE_PAGE_MODE):
            self._view.set_page_mode(True)
        if settings.get(settings.SCORE_FOLLOW):
            self._view.set_follow_mode(True)
        self._show_page_tools(self._view.page_mode)

    def apply_preferences(self) -> None:
        """Show what Options changed of how the score is shown."""
        if settings.get(settings.SCORE_PAGE_MODE) != self._view.page_mode:
            self.set_page_mode(settings.get(settings.SCORE_PAGE_MODE))
        if settings.get(settings.SCORE_FOLLOW) != self._view.follow_mode:
            self.set_follow_mode(settings.get(settings.SCORE_FOLLOW))
        constant = settings.get(settings.CONSTANT_SPEED)
        self.set_constant_speed(constant)
        self._bar.show_constant_speed(constant)
        self._apply_page_layout()  # Options has the paper's turn too

    # Zoom ---------------------------------------------------------------------------------------

    def zoom(self, factor: float, point: QPointF | None = None) -> None:
        """Gather a wheel's bursts and lay the score out once, at the zoom they reach.

        One step of the wheel relays the whole engraving, so a burst of steps laid out
        once per step and a wheel felt slow. The last zoom of a quiet moment applies.
        A game shown in the score's place is zoomed instead.

        Args:
            factor: How much larger the score gets.
            point: What stays where it is, a point of the view; the middle without one.
        """
        if self.zoom_elsewhere(factor):
            return
        self.fitting = False
        self._pending *= factor
        self._held = point
        self._wheel.start()

    def settle(self) -> None:
        """Apply the zoom a wheel burst asked for."""
        if self._pending == 1.0:
            return
        self._view.zoom_at(self._view.zoom * self._pending, self._held)
        self._pending = 1.0
        settings.put(settings.SCORE_ZOOM, self._view.zoom)

    def follow_the_window(self) -> None:
        """Fit a sheet to the window from now on, unless a zoom has been chosen."""
        self.fitting = not settings.has(settings.SCORE_ZOOM)
        self.refit()

    def refit(self) -> None:
        """Fit the sheet again once the window has its new size, while the zoom follows it."""
        if self.fitting:
            QTimer.singleShot(0, self.fit_sheet)

    def fit_sheet(self) -> None:
        """Zoom so the width of a sheet of the chosen paper fits the view."""
        width, _height = self._view.physical_sheet()
        bar = self._scroll.verticalScrollBar()
        # The sheets are taller than the view, so leave room for the scroll bar they bring.
        room = self._scroll.viewport().width() - (0 if bar.isVisible() else bar.sizeHint().width())
        width *= self._view.pages_together  # a spread's two sheets share the view's width
        if width > 0 and room > 0:
            self._view.set_zoom(room * SHEET_FILL / width)  # within the view's own limits

    def fit_lines(self) -> bool:
        """Zoom so the lines of a page fill the view's width; keep the zoom, as one made by hand.

        Returns:
            Whether anything could be fitted: False where the lines fill the width already.
        """
        if self.zoom_elsewhere(1.0):
            return True
        self.settle()
        if not self._view.fit_lines():
            return False
        self.fitting = False
        settings.put(settings.SCORE_ZOOM, self._view.zoom)
        return True

    # Pages, scroll and follow -------------------------------------------------------------------

    def show_as(self, key: str) -> None:
        """Show the score on pages, as one scroll, or on one line that follows the music."""
        if key == "pages":
            self.set_page_mode(True)
        elif key == "follow":
            self.set_follow_mode(True)
        else:
            self.set_page_mode(False)
            self.set_follow_mode(False)

    def toggle_page_mode(self) -> None:
        """Show the score one page at a time, or as one long scroll again."""
        self.set_page_mode(not self._view.page_mode)

    def toggle_page_layout(self, key: str) -> None:
        """Turn two pages side by side, or the sheet's landscape turn, on or off; keep it."""
        settings.put(key, not settings.get(key))
        self._apply_page_layout()
        self.refit()

    def _apply_page_layout(self) -> None:
        """Give the view what the settings say of two pages and the paper's turn.

        The ribbon's toggles are checked to match.
        """
        self._view.set_pages_together(2 if settings.get(settings.SCORE_TWO_PAGES) else 1)
        self.page_size_changed(0)
        for key, button in self._ribbon.layout_buttons.items():
            button.setChecked(bool(settings.get(key)))

    def toggle_follow_mode(self) -> None:
        """Hold the cursor still on one line and move the bars, or scroll as usual."""
        self.set_follow_mode(not self._view.follow_mode)

    def set_page_mode(self, enabled: bool) -> None:
        """Switch page mode on or off, keep the two modes apart, and remember the choice."""
        if enabled:
            self.set_follow_mode(False)
        self._view.set_page_mode(enabled)
        self._show_page_tools(enabled)
        settings.put(settings.SCORE_PAGE_MODE, enabled)

    def set_follow_mode(self, enabled: bool) -> None:
        """Switch follow mode on or off, keep the two modes apart, and remember the choice."""
        if enabled:
            self.set_page_mode(False)
        self._view.set_follow_mode(enabled)
        self._show_page_tools(self._view.page_mode)
        settings.put(settings.SCORE_FOLLOW, enabled)

    def _show_page_tools(self, shown: bool) -> None:
        """The page arrows and their counter belong to page mode alone; mark the mode shown."""
        self._ribbon.page_group.setVisible(shown)
        mode = "pages" if shown else "follow" if self._view.follow_mode else "scroll"
        self._ribbon.show_buttons[mode].setChecked(True)
        self.update_page_label()

    def update_page_label(self) -> None:
        """Say which page of how many is shown, in page mode."""
        if self._view.page_mode and self._view.page_count > 0:
            label = self._ribbon.page_label
            # Room for three digits on each side, so the neighbours never shift as pages turn.
            widest = _("Page {page} of {count}").format(page=888, count=888)
            label.setMinimumWidth(label.fontMetrics().horizontalAdvance(widest))
            label.setAlignment(Qt.AlignmentFlag.AlignCenter)
            label.setText(
                _("Page {page} of {count}").format(
                    page=self._view.page + 1, count=self._view.page_count
                )
            )

    # Paper and spacing --------------------------------------------------------------------------

    def paper_spaces(self) -> tuple[float, float]:
        """The chosen paper's size in staff spaces; zeros when the pages fit the window."""
        paper = papers.chosen_paper(
            settings.get(settings.SCORE_PAPER),
            settings.get(settings.SCORE_PAPER_LANDSCAPE),
            settings.get(settings.SCORE_PAPER_WIDTH),
            settings.get(settings.SCORE_PAPER_HEIGHT),
        )
        if paper is None or paper is papers.FIT:
            return 0.0, 0.0
        return paper.staff_spaces()

    def page_size_changed(self, _value: int) -> None:
        """A paper was chosen in the options: give its size to the view at once."""
        self._view.set_page_size(*self.paper_spaces())

    def spacing_changed(self, _value: object = None) -> None:
        """The page margin or the room between lines or staves was chosen: lay out again."""
        self._view.set_layout_spacing(
            settings.get(settings.SCORE_MARGIN),
            settings.get(settings.SCORE_LINE_SPACE),
            settings.get(settings.SCORE_STAFF_SPACE),
            title_gaps(),
            settings.get(settings.SCORE_PAGE_SCALE),
            settings.get(settings.SCORE_REPEAT_INSTRUMENT_NAMES),
        )

    def set_constant_speed(self, enabled: bool) -> None:
        """Space the notes by time or as an engraver does, and remember it."""
        self._view.set_constant_speed(enabled)
        settings.put(settings.CONSTANT_SPEED, enabled)

    # Names, colours and the cursor --------------------------------------------------------------

    def note_names_changed(self) -> None:
        """Show the notes in the naming system Options chose: the tuner, the keys, the lists."""
        self._tuner.refresh_names()
        self._keyboard.update()  # the C of each octave, now Do under Solfège
        self._view.update()

    def apply_effect_palette(self) -> None:
        """Colour the particles of the practice effects as Options says."""
        name = str(settings.get(settings.PRACTICE_EFFECT_PALETTE))
        if name == "custom":
            colours = [settings.effect_colour(key) for key in settings.EFFECT_COLOUR_DEFAULTS]
        else:
            colours = list(burst_effects.PALETTES.get(name, ()))  # rainbow has none
        burst_effects.use_palette(colours)

    def apply_reading_aids(self) -> None:
        """Colour the notes as Options says: sharps and flats, and notes by their names."""
        self._view.set_reading_aids(
            settings.get(settings.NOTES_COLOUR_ACCIDENTALS),
            settings.get(settings.NOTES_COLOUR_NAMES),
        )

    def apply_cursor_style(self) -> None:
        """Show the cursor as Options says, in playback and in practice alike."""
        self._view.set_cursor_style(
            settings.get(settings.PRACTICE_CURSOR_STYLE),
            settings.get(settings.PRACTICE_CURSOR_EMOJI),
            settings.get(settings.PRACTICE_CURSOR_SIZE),
        )
