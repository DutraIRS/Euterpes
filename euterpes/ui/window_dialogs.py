"""The windows the main window opens: Options, titles, transposing, recordings."""

from __future__ import annotations

import os
from collections.abc import Callable
from fractions import Fraction
from typing import TYPE_CHECKING

from PySide6.QtCore import QObject
from PySide6.QtWidgets import QApplication, QDialog, QInputDialog, QMessageBox

from euterpes import APP_NAME, __version__, i18n, settings
from euterpes.adapters.lilypond import LilyPondAdapter
from euterpes.core.lilypond.header_edits import TITLE_FIELDS, set_titles
from euterpes.core.pitch import Key
from euterpes.i18n import _
from euterpes.ui import scale
from euterpes.ui.editor import problem_text
from euterpes.ui.nav_rail import WRITE
from euterpes.ui.problem_dialog import ProblemDialog
from euterpes.ui.replay import ReplayOutputs, ReplayWindow
from euterpes.ui.settings_dialog import OptionsDialog
from euterpes.ui.titles_dialog import TitlesDialog
from euterpes.ui.transpose_dialog import TransposeDialog
from euterpes.ui.window_parts import Host, Outside, Parts

if TYPE_CHECKING:
    from euterpes.ui.main_window import MainWindow

HOMR_NOTICE = "Uses homr (https://github.com/liebharc/homr), licensed under AGPL-3.0"
"""The words homr's licence asks a program that uses it to show, so not translated."""


class Dialogs(QObject):
    """Opens the window's dialogs and does what is chosen in them."""

    def __init__(
        self,
        window: MainWindow,
        host: Host,
        outside: Outside,
        parts: Parts,
        music_font: str,
        latency: Callable[[], float],
    ) -> None:
        super().__init__(window)
        self._window = window
        self._host = host
        self._outside = outside
        self._parts = parts
        self._music_font = music_font
        self._latency = latency
        self._problem: ProblemDialog | None = None

    def titles(self) -> None:
        """Ask for the title, the subtitle and the composer, and write them as one Undo step."""
        score = self._host.document().score
        fields = {name: score.header_field(name) for name in TITLE_FIELDS}
        dialog = TitlesDialog(fields, self._window)
        chosen = dialog.exec()
        dialog.deleteLater()  # freed when this is over, not kept as long as the window
        if chosen != QDialog.DialogCode.Accepted:
            return
        edit = set_titles(self._parts.editor.toPlainText(), dialog.values())
        if edit is not None:
            self._parts.editor.apply_edit(edit, _("Titles"))
            self._host.reread()

    def transpose(self) -> None:
        """Ask how to transpose, then transpose the selected notes or the whole score."""
        score = self._host.document().score
        current = score.staves[0].key_at(Fraction(0)) if score.staves else Key(0)
        staff_editor = self._parts.staff_editor
        dialog = TransposeDialog(current, bool(staff_editor.chosen), self._window)
        chosen = dialog.exec()
        dialog.deleteLater()
        if chosen == QDialog.DialogCode.Accepted:
            staff_editor.transpose(dialog.interval(), dialog.whole_score())

    def options(self) -> None:
        """Open the options."""
        window, parts = self._window, self._parts
        lilypond = window.files.lilypond
        found = lilypond.engraver
        dialog = OptionsDialog(
            window,
            found if isinstance(found, LilyPondAdapter) else None,
            parts.editor,
            device_latency=self._latency(),
            microphones=self._microphones(),
        )
        self._follow(dialog)
        dialog.hold()  # changes wait for Apply or OK; Cancel forgets them
        dialog.exec()
        dialog.release()  # however it closed: changes are kept at once again
        restarting = self._offer_new_language() or self._offer_new_scale()
        if restarting:
            return  # the program starts again: nothing of this one is kept
        window.apply_preferences()
        lilypond.refresh()
        parts.tuner.refresh_sounds()  # a soundfont added, switched or removed
        # Freed once closed, but a download under way goes on and ends in this window.
        downloads = dialog.sound.downloads
        if downloads.busy:
            downloads.ended.connect(dialog.deleteLater)
        else:
            dialog.deleteLater()

    def _offer_new_language(self) -> bool:
        """Offer to start again if the language chosen is not the one in use.

        Every word of the interface is set when its window is made, so a language is used from the
        next start. Returns whether the program is now starting again.
        """
        from PySide6.QtCore import QLocale

        chosen = i18n.resolve(settings.get(settings.UI_LANGUAGE), QLocale.system().name())
        if chosen == i18n.language():
            return False
        restart = QMessageBox.StandardButton.Yes
        answer = QMessageBox.question(
            self._window,
            APP_NAME,
            _("The new language is used from the next start. Start Euterpes again now?"),
            restart | QMessageBox.StandardButton.No,
        )
        if answer == restart:
            self._window.restart()
        return self._window.restarting

    def _offer_new_scale(self) -> bool:
        """Offer to start again if the size of the program chosen is not the one in use.

        Like the language, the size is put on Qt as the application is made, so it is used
        from the next start. A scale set in the environment wins, and then this choice does
        nothing, so it asks nothing. The size in use is the one the program started with.
        """
        if os.environ.get("QT_SCALE_FACTOR"):
            return False
        restart = QMessageBox.StandardButton.Yes
        if settings.get(settings.UI_SCALE) == scale.in_use():
            return False
        answer = QMessageBox.question(
            self._window,
            APP_NAME,
            _("The new size is used from the next start. Start Euterpes again now?"),
            restart | QMessageBox.StandardButton.No,
        )
        if answer == restart:
            self._window.restart()
        return self._window.restarting

    def _follow(self, dialog: OptionsDialog) -> None:
        """Show what is chosen in the options, on Apply or OK (the dialog's ``later``)."""
        window, parts, display = self._window, self._parts, self._window.display
        on_apply = dialog.later
        dialog.picture_delay_changed.connect(on_apply(window.apply_picture_delay))
        dialog.theme_changed.connect(on_apply(window.set_theme))
        dialog.score_theme_changed.connect(on_apply(window.set_score_theme))
        dialog.font_size_changed.connect(on_apply(parts.editor.set_font_size))
        page_size = on_apply(display.page_size_changed)
        dialog.paper.currentIndexChanged.connect(page_size)
        dialog.paper_width.valueChanged.connect(page_size)
        dialog.paper_height.valueChanged.connect(page_size)
        dialog.landscape.toggled.connect(page_size)
        dialog.spacing_changed.connect(on_apply(display.spacing_changed))
        dialog.page_dress_changed.connect(on_apply(parts.view.refresh_page_dress))
        dialog.cursor_changed.connect(on_apply(display.apply_cursor_style))
        dialog.note_colours_changed.connect(on_apply(display.apply_reading_aids))
        dialog.note_names_changed.connect(on_apply(display.note_names_changed))
        dialog.note_names_changed.connect(on_apply(parts.palette.refresh_icons))  # Key tonics
        dialog.effects_changed.connect(on_apply(parts.practice.refresh_display))
        dialog.effects_changed.connect(on_apply(display.apply_effect_palette))
        dialog.motion_changed.connect(on_apply(parts.practice.refresh_display))
        dialog.motion_changed.connect(on_apply(display.apply_cursor_style))
        dialog.verdicts_changed.connect(on_apply(parts.practice.refresh_display))
        # Choosing where the library lives is a button that moves it there and then.
        dialog.library_requested.connect(parts.library.choose_location)

    def go_to_bar(self, playing_from: Fraction) -> None:
        """Ask for a bar by its number and go there, in the text and on the score."""
        score = self._host.document().score
        if not score.bars or self._parts.staff_editor.locked:
            return
        numbers = [bar.number for bar in score.bars]
        first, last = min(numbers), max(numbers)
        here = score.bar_at(playing_from)
        number, accepted = QInputDialog.getInt(
            self._window,
            _("Go to bar"),
            _("Bar, from {first} to {last}:").format(first=first, last=last),
            here.number if here is not None else first,
            first,
            last,
        )
        if accepted:
            # Numbers set by hand may skip one: the bar after the gap is then the nearest.
            self._window.show_bar(next(bar for bar in score.bars if bar.number >= number))

    def next_problem(self, back: bool = False) -> None:
        """Select the next problem after the text cursor, from the top after the last one.

        Args:
            back: Go the other way: to the one before, from the end before the first one.
        """
        editor = self._parts.editor
        problems = editor.problems
        if not problems:
            return
        cursor = editor.textCursor()
        if back:
            here = editor.offset(cursor.selectionStart())
            before = [item for item in problems if item.span.start < here]
            found = (before or problems)[-1]
        else:
            here = editor.offset(cursor.selectionEnd())
            found = next((item for item in problems if item.span.start >= here), problems[0])
        self._window.show_page(WRITE)
        editor.select_span(found.span.start, max(found.span.end, found.span.start + 1))
        editor.setFocus()
        self._host.flash(problem_text(found))
        cursor = editor.textCursor()
        cursor.setPosition(cursor.selectionStart())
        block = cursor.block()
        if self._problem is None:
            self._problem = ProblemDialog(self.next_problem, self._window)
        self._problem.explain(
            problems.index(found) + 1,
            len(problems),
            block.blockNumber() + 1,
            problem_text(found),
            block.text(),
        )

    def recordings_window(self) -> ReplayWindow:
        """The window of recorded practice runs."""
        outside = self._outside
        outputs = ReplayOutputs(outside.track, outside.mp3, outside.video)
        return ReplayWindow(self._parts.takes, self._music_font, outputs, self._window)

    def recordings(self) -> None:
        """Watch, hear and export the recorded runs."""
        self._parts.practice.stop()
        self._window.stop_playing()
        window = self._window.recordings_window()
        window.exec()
        window.deleteLater()

    def _microphones(self) -> list[str]:
        listener = self._outside.listener
        return [] if listener is None else listener.microphones()

    def about(self) -> None:
        """Say what the program is, with a way to support it."""
        box = QMessageBox(self._window)
        box.setWindowTitle(_("About {name}").format(name=APP_NAME))
        box.setIconPixmap(QApplication.windowIcon().pixmap(64, 64))
        box.setText(f"<b>{APP_NAME} {__version__}</b>")
        box.setInformativeText(
            _("Write, hear and practice music.")
            + "\n"
            + _("Free and public domain (Unlicense). Your music stays on this computer.")
            + "\n\n"
            + HOMR_NOTICE
        )
        donate = box.addButton(_("Donate on Ko-fi"), QMessageBox.ButtonRole.ActionRole)
        box.addButton(QMessageBox.StandardButton.Close)
        box.exec()
        box.deleteLater()
        if box.clickedButton() is donate:
            self._window.donate()
