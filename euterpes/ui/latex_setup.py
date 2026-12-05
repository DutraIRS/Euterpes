"""Making sure a LaTeX program is there for a text block, offering to fetch a small one.

Nothing is downloaded unless the user says yes, and everything else in the program works
without it.
"""

from __future__ import annotations

from PySide6.QtCore import QEventLoop
from PySide6.QtWidgets import QMessageBox, QProgressDialog, QWidget

from euterpes.adapters.downloads import DownloadCancelledError
from euterpes.i18n import _
from euterpes.ui.background import run_in_background
from euterpes.ui.latex_compiler import TECTONIC_MEGABYTES, can_offer, fetch_tectonic, find_compiler


def ensure_compiler(parent: QWidget) -> bool:
    """Whether a LaTeX program is there now, asking about fetching one when there is none."""
    if find_compiler() is not None:
        return True
    title = _("LaTeX text block")
    if not can_offer():
        QMessageBox.information(
            parent,
            title,
            _(
                "A LaTeX block needs a LaTeX program (such as pdflatex), and none was found. "
                "Install one, or name it in Options."
            ),
        )
        return False
    answer = QMessageBox.question(
        parent,
        title,
        _(
            "A LaTeX block needs a LaTeX program, and none was found. Download a small one "
            "(Tectonic, about {megabytes} MB) now? It is fetched from its pinned address and "
            "checked before it is kept. The first time you use a block it also fetches the TeX "
            "packages it needs from the internet. Nothing is downloaded unless you say yes."
        ).format(megabytes=TECTONIC_MEGABYTES),
    )
    if answer != QMessageBox.StandardButton.Yes:
        return False
    return _fetch(parent, title)


def _fetch(parent: QWidget, title: str) -> bool:
    dialog = QProgressDialog(_("Downloading Tectonic…"), _("Cancel"), 0, 0, parent)
    dialog.setWindowTitle(title)
    dialog.setMinimumDuration(0)
    cancelled = False

    def cancel() -> None:
        nonlocal cancelled
        cancelled = True

    dialog.canceled.connect(cancel)
    loop = QEventLoop()
    outcome: list[object] = []

    def finished(result: object) -> None:
        outcome.append(result)
        loop.quit()

    run_in_background(lambda: fetch_tectonic(cancelled=lambda: cancelled), finished)
    dialog.show()
    loop.exec()
    dialog.close()
    result = outcome[0] if outcome else None
    if isinstance(result, DownloadCancelledError):
        return False
    if isinstance(result, Exception):
        QMessageBox.warning(
            parent, title, _("Could not download it: {reason}").format(reason=result)
        )
        return False
    return find_compiler() is not None
