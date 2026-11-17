"""The composition root: the one place that picks concrete adapters and wires them.

``main()`` is the entry point of ``python -m euterpes`` and of the packaged program.
``--self-test`` checks, without showing a window, that every part imports and works; the build
runs it on the packaged program.
"""

from __future__ import annotations

import logging
import os
import sys
from logging.handlers import RotatingFileHandler
from pathlib import Path

from euterpes import APP_NAME, ORG_NAME, __version__

log = logging.getLogger("euterpes")


def _configure_logging() -> None:
    from euterpes.paths import ensure_dir, logs_dir

    try:
        handler: logging.Handler = RotatingFileHandler(
            ensure_dir(logs_dir()) / "euterpes.log",
            maxBytes=1_000_000,
            backupCount=3,
            encoding="utf-8",
        )
    except OSError:
        handler = logging.StreamHandler()
    handler.setFormatter(logging.Formatter("%(asctime)s %(levelname)s %(name)s: %(message)s"))
    root = logging.getLogger()
    root.setLevel(logging.INFO)
    root.addHandler(handler)


def _sound():  # type: ignore[no-untyped-def]
    """The sound card, the synthesiser and the clock they share; silence if there is no card."""
    from euterpes.adapters.audio import PortAudioOutput, SilentOutput
    from euterpes.adapters.clock import StreamClock
    from euterpes.dsp.synth import AdditiveSynth

    output = PortAudioOutput()
    synth = AdditiveSynth(output.sample_rate)
    try:
        output.start(synth.render)
    except (RuntimeError, OSError, ImportError):
        log.warning("No sound output; playing silently", exc_info=True)
        output = SilentOutput()
    return output, synth, StreamClock(output)


def _theme(app) -> None:  # type: ignore[no-untyped-def]
    from PySide6.QtCore import Qt

    from euterpes import settings
    from euterpes.ui.theme import apply_theme

    choice = settings.get(settings.THEME)
    if choice == "system":
        dark = app.styleHints().colorScheme() == Qt.ColorScheme.Dark
        choice = "dark" if dark else "light"
    apply_theme(app, choice)


def main(argv: list[str] | None = None) -> int:
    """Start the program, or run the self-test with ``--self-test``. Returns the exit code."""
    args = sys.argv[1:] if argv is None else argv
    if "--self-test" in args:
        return self_test()
    _configure_logging()
    from PySide6.QtGui import QIcon
    from PySide6.QtWidgets import QApplication

    from euterpes import i18n, settings
    from euterpes.paths import resource_path
    from euterpes.services.player import Player
    from euterpes.services.session import Session
    from euterpes.ui.main_window import MainWindow, welcome_text
    from euterpes.ui.score_view import load_music_font

    app = QApplication(sys.argv[:1])
    app.setApplicationName(APP_NAME)
    app.setOrganizationName(ORG_NAME)
    app.setApplicationVersion(__version__)
    app.setWindowIcon(QIcon(str(resource_path("icon.ico"))))
    _theme(app)
    i18n.install(app, settings.get(settings.UI_LANGUAGE))
    output, synth, clock = _sound()
    window = MainWindow(Session(welcome_text()), Player(clock, synth), load_music_font())
    path = next((arg for arg in args if not arg.startswith("-")), None)
    if path:
        window.open_path(Path(path))
    window.show()
    code = app.exec()
    output.stop()
    return code


def self_test() -> int:
    """Check every layer without a window on screen or a sound card. 0 means all is well."""
    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    from PySide6.QtGui import QImage
    from PySide6.QtWidgets import QApplication

    from euterpes.adapters.clock import SystemClock
    from euterpes.dsp.synth import AdditiveSynth
    from euterpes.services.player import Player
    from euterpes.services.session import Session
    from euterpes.ui.main_window import MainWindow, welcome_text
    from euterpes.ui.score_view import load_music_font

    app = QApplication.instance() or QApplication(["euterpes", "-platform", "offscreen"])
    session = Session(welcome_text())
    if not session.document.score.staves:
        print("self-test failed: the welcome score has no staves", file=sys.stderr)
        return 1
    synth = AdditiveSynth()
    player = Player(SystemClock(), synth)
    window = MainWindow(session, player, load_music_font())
    window.resize(1200, 800)
    player.play()
    player.tick()
    synth.render(1024)
    image = QImage(1200, 800, QImage.Format.Format_ARGB32)
    window.render(image)
    player.stop()
    window.close()
    del app
    print(f"{APP_NAME} {__version__} self-test OK")
    return 0
