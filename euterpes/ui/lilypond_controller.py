"""The window's LilyPond entries: engraved PDF, PNG and SVG, and the print preview.

The entries sit in the Export menu and appear only when LilyPond is found; the menu looks again
each time it opens, so installing LilyPond or choosing its place in Options shows them at once.
Engraving and writing run on a worker thread, and files are written only where the user chose.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from hashlib import sha256
from pathlib import Path

from PySide6.QtCore import QObject
from PySide6.QtGui import QAction
from PySide6.QtWidgets import QMenu, QMessageBox, QWidget

from euterpes import APP_NAME
from euterpes.core.engraved import EngravingError, offset_at, runs_code
from euterpes.core.ports import Engraver
from euterpes.i18n import N_, _, n_
from euterpes.ui import export_checks
from euterpes.ui.background import run_in_background
from euterpes.ui.editor import LilyPondEditor
from euterpes.ui.engraving_errors import EngravingErrorDialog
from euterpes.ui.lilypond_preview import PreviewDialog
from euterpes.ui.score_painter import image_folders

FORMS = {
    "pdf": (N_("Export as PDF with LilyPond"), "PDF (*.pdf)", ".pdf"),
    "png": (N_("Export as PNG with LilyPond"), "PNG (*.png)", ".png"),
    "svg": (N_("Export as SVG with LilyPond"), "SVG (*.svg)", ".svg"),
}
"""Each engraved export by form: its menu text, file filter and suffix."""


class _NotWrittenError(Exception):
    """The score was engraved, and its pages could not be written."""


def _write_pages(pages: tuple[bytes, ...], path: Path, text: str) -> list[Path]:
    """Write the pages: one file as chosen, or one per page named after it. Returns the files.

    Each keeps a copy of the score, as the window's own exports do, when Options asks. Safe to
    run on a worker thread.

    Raises:
        OSError: If a file cannot be written.
    """
    targets = [path]
    if len(pages) > 1:
        targets = [
            path.with_name(f"{path.stem}-{n}{path.suffix}") for n in range(1, len(pages) + 1)
        ]
    for target, page in zip(targets, pages, strict=True):
        target.write_bytes(page)
        export_checks.carry(target, text)
    return targets


@dataclass(frozen=True, slots=True)
class ExportPlace:
    """What the controller asks of the window it exports for.

    Attributes:
        flash: Shows a short message.
        suggest: Gives the path first offered for a file of this suffix.
        remember: Keeps the folder of a file just written.
        reveal: Shows the text, before a place in it is selected.
    """

    flash: Callable[[str], None]
    suggest: Callable[[str], str]
    remember: Callable[[Path], None]
    reveal: Callable[[], None]
    has_annotations: Callable[[], bool] = lambda: False


class LilyPondController(QObject):
    """Engraves the score text with LilyPond for exporting and previewing."""

    def __init__(
        self,
        window: QWidget,
        engraver: Engraver | None,
        editor: LilyPondEditor,
        place: ExportPlace,
    ) -> None:
        super().__init__(window)
        self._window = window
        self.engraver = engraver
        self._editor = editor
        self._flash = place.flash
        self._suggest = place.suggest
        self._remember = place.remember
        self._reveal = place.reveal
        self._has_annotations = place.has_annotations
        self._busy = False
        self._allowed: set[str] = set()
        self._actions: list[QAction] = []
        self.error_dialog: EngravingErrorDialog | None = None
        self.preview_dialog: PreviewDialog | None = None

    def add_to(self, menu: QMenu) -> None:
        """Add the entries to the Export menu, shown only while LilyPond is found."""
        self._actions.append(menu.addSeparator())
        for form, (title, _pattern, _suffix) in FORMS.items():
            action = menu.addAction(_(title) + "…")
            action.triggered.connect(lambda _checked=False, form=form: self.export(form))
            self._actions.append(action)
        preview = menu.addAction(_("Print preview with LilyPond…"))
        preview.triggered.connect(lambda _checked=False: self.preview())
        self._actions.append(preview)
        menu.aboutToShow.connect(self.refresh)
        self.refresh()

    @property
    def found(self) -> bool:
        """Whether LilyPond can be run."""
        return self.engraver is not None and self.engraver.available()

    def refresh(self) -> None:
        """Show the entries if LilyPond is found, hide them if not."""
        found = self.found
        for action in self._actions:
            action.setVisible(found)

    def _confirmed(self, text: str) -> bool:
        """Ask before LilyPond reads other files or runs code written in the score."""
        digest = sha256(text.encode("utf-8")).hexdigest()
        if not runs_code(text) or digest in self._allowed:
            return True
        answer = QMessageBox.question(
            self._window,
            APP_NAME,
            _(
                "This score includes other files or Scheme code, which LilyPond runs as a "
                "program, with the same access to this computer as you. LilyPond has had no "
                "safe mode since version 2.23.12, so only go on if you wrote this score or "
                "trust where it came from. Engrave it?"
            ),
        )
        if answer != QMessageBox.StandardButton.Yes:
            return False
        self._allowed.add(digest)
        return True

    def _ready(self) -> bool:
        if not self.found:
            self.refresh()
            QMessageBox.information(
                self._window,
                APP_NAME,
                _("LilyPond was not found. Choose where it is in Options, or install it."),
            )
            return False
        if self._busy:
            self._flash(_("LilyPond is still engraving: please wait."))
            return False
        return True

    def _confirm_annotations(self) -> bool:
        if not self._has_annotations():
            return True
        answer = QMessageBox.question(
            self._window,
            APP_NAME,
            _(
                "LilyPond does not include these annotations. Use the regular PDF, PNG or SVG "
                "export to include them. Continue without annotations?"
            ),
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
        )
        return answer == QMessageBox.StandardButton.Yes

    def export(self, form: str) -> None:
        """Ask where, then engrave the score with LilyPond and write it there."""
        title, pattern, suffix = FORMS[form]
        if not self._ready():
            return
        if not self._confirm_annotations():
            return
        text = self._editor.toPlainText()
        if not self._confirmed(text):
            return
        path = export_checks.ask_save_path(
            self._window, _(title), self._suggest(suffix), pattern, suffix
        )
        if path is None:
            return
        engraver = self.engraver
        assert engraver is not None  # _ready found it
        self._busy = True
        self._flash(
            _("Engraving {name} with LilyPond: this can take a minute…").format(name=path.name)
        )
        folders = tuple(image_folders)  # the score's own folder: pictures beside it

        def work() -> list[Path]:
            pages = engraver.engrave(text, form, folders=folders)
            # Written here, not once the window hears of it: quitting meanwhile ends the
            # window's event loop, but the program still waits for its worker threads.
            try:
                return _write_pages(pages, path, text)
            except OSError as error:
                raise _NotWrittenError(str(error)) from error

        run_in_background(work, lambda result: self._finished(result, path))

    def _finished(self, result: object, path: Path) -> None:
        self._busy = False
        if isinstance(result, EngravingError):
            self.show_error(result)
        elif isinstance(result, _NotWrittenError):
            QMessageBox.warning(
                self._window,
                APP_NAME,
                _("Could not write {name}: {error}").format(name=path.name, error=result),
            )
        elif isinstance(result, Exception):
            QMessageBox.warning(self._window, APP_NAME, str(result))
        else:
            self._written(result, path)  # type: ignore[arg-type]

    def _written(self, targets: list[Path], path: Path) -> None:
        """Say which files were written, and keep their folder."""
        self._remember(path)
        if len(targets) > 1:
            saved = n_(
                "Saved {count} page as {name}, …", "Saved {count} pages as {name}, …", len(targets)
            )
            self._flash(saved.format(count=len(targets), name=targets[0].name))
        else:
            self._flash(_("Saved {name}").format(name=path.name))

    def show_error(self, error: EngravingError) -> None:
        """Show what LilyPond said, with a way to the line it points at."""
        dialog = EngravingErrorDialog(error, self._window)
        dialog.go_to.connect(lambda line, column: self.go_to(line, column - 1))
        self.error_dialog = dialog
        dialog.show()

    def go_to(self, line: int, column: int) -> None:
        """Select the place in the text at a line (from 1) and column (from 0)."""
        self._reveal()
        offset = offset_at(self._editor.toPlainText(), line, column)
        self._editor.select_span(offset, offset)
        self._editor.setFocus()

    def preview(self) -> None:
        """Open the print preview of the score as LilyPond engraves it."""
        if not self._ready():
            return
        if not self._confirm_annotations():
            return
        text = self._editor.toPlainText()
        if not self._confirmed(text):
            return
        engraver = self.engraver
        assert engraver is not None  # _ready found it
        dialog = PreviewDialog(text, engraver, self.go_to, self._window)
        dialog.failed.connect(self._preview_failed)
        self.preview_dialog = dialog
        dialog.show()

    def _preview_failed(self, error: object) -> None:
        if isinstance(error, EngravingError):
            self.show_error(error)
        else:
            QMessageBox.warning(self._window, APP_NAME, str(error))
