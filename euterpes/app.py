"""The composition root: the one place that picks concrete adapters and wires them.

``main()`` is the entry point of ``python -m euterpes`` and of the packaged program.
``--self-test`` checks, without showing a window, that every part imports and works; the build
runs it on the packaged program.
"""

from __future__ import annotations

import logging
import os
import sys
import threading
from logging.handlers import RotatingFileHandler
from pathlib import Path

from euterpes import APP_ID, APP_NAME, ORG_NAME, __version__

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
    """The sound card, the synthesiser, the master volume, the clock and the tuner's tone.

    Without a sound card, everything plays silently.
    """
    from euterpes.adapters.audio import PortAudioOutput, SilentOutput
    from euterpes.adapters.clock import StreamClock
    from euterpes.dsp.switching import SwitchingSynth, SwitchingTone
    from euterpes.dsp.synth import AdditiveSynth
    from euterpes.dsp.tone import ReferenceTone, mix
    from euterpes.dsp.volume import MasterVolume
    from euterpes.ui import soundfonts

    output = PortAudioOutput()
    synth = SwitchingSynth(AdditiveSynth(output.sample_rate))
    tone = SwitchingTone(ReferenceTone(output.sample_rate))
    soundfonts.on_change(lambda: soundfonts.apply(synth, tone))
    soundfonts.apply(synth, tone)  # the user's own soundfont, if one is chosen and readable
    volume = MasterVolume(mix(synth.render, tone.render))
    try:
        output.start(volume.render)
    except (RuntimeError, OSError, ImportError):
        log.warning("No sound output; playing silently", exc_info=True)
        output = SilentOutput()
    return output, synth, volume, StreamClock(output), tone


def _devices(clock):  # type: ignore[no-untyped-def]
    """The microphone, the MIDI keyboards and the importer's engines, opened only when used."""
    from euterpes.adapters.audio import PortAudioInput
    from euterpes.adapters.midi import MidoInput
    from euterpes.adapters.omr import AudiverisEngine
    from euterpes.adapters.pdf_pages import PdfiumAttachments
    from euterpes.adapters.sound_files import SoundFiles
    from euterpes.dsp.pitch import YinTracker
    from euterpes.paths import engines_dir
    from euterpes.services.importing import Importer
    from euterpes.services.listening import Listener

    microphone = PortAudioInput()
    listener = Listener(microphone, YinTracker(microphone.sample_rate), clock)
    engine = AudiverisEngine(shipped=engines_dir())
    importer = Importer(engine, PdfiumAttachments(), SoundFiles())
    return listener, MidoInput(), importer


def _theme(app) -> None:  # type: ignore[no-untyped-def]
    from euterpes import settings
    from euterpes.ui import field_polish, wheel_guard
    from euterpes.ui.theme import apply_theme

    apply_theme(app, settings.get(settings.THEME))
    wheel_guard.install(app)
    field_polish.install(app)


def _application():  # type: ignore[no-untyped-def]
    """The Qt application, named and with its icon."""
    from PySide6.QtGui import QIcon
    from PySide6.QtWidgets import QApplication

    from euterpes.paths import resource_path
    from euterpes.ui.theme import kde_file_dialogs

    with kde_file_dialogs():
        app = QApplication(sys.argv[:1])
    app.setApplicationName(APP_NAME)
    app.setOrganizationName(ORG_NAME)
    app.setApplicationVersion(__version__)
    app.setDesktopFileName(APP_ID)  # Linux: the window belongs to its desktop entry
    app.setWindowIcon(QIcon(str(resource_path("icon.ico"))))
    return app


def _outside(output, synth, volume, clock, tone):  # type: ignore[no-untyped-def]
    """What the window uses from outside the interface: the real devices and engines."""
    from euterpes import settings
    from euterpes.adapters.lilypond import LilyPondAdapter
    from euterpes.adapters.mp3 import LameEncoder
    from euterpes.adapters.pdf_pages import PdfiumPages
    from euterpes.adapters.updates import available_update
    from euterpes.adapters.video import FfmpegEncoder
    from euterpes.paths import local_data_dir
    from euterpes.services.progress import Progress
    from euterpes.ui.window_parts import Outside

    listener, midi, importer = _devices(clock)
    return Outside(
        update_check=available_update,
        listener=listener,
        midi=midi,
        volume=volume,
        tone=tone,
        track=synth,
        video=FfmpegEncoder(),
        importer=importer,
        mp3=LameEncoder(),
        progress=Progress(local_data_dir()),
        engraver=LilyPondAdapter(settings.get(settings.LILYPOND_PATH)),
        output_latency=output.latency,
        pdf_pages=PdfiumPages(),
    )


def _report_errors(window) -> None:  # type: ignore[no-untyped-def]
    """Show what goes wrong, on any thread, in the window's own dialog."""
    from euterpes.ui.error_dialog import ErrorReporter

    reporter = ErrorReporter(window)
    sys.excepthook = reporter.hook
    threading.excepthook = lambda failure: (
        reporter.hook(failure.exc_type, failure.exc_value, failure.exc_traceback)
        if failure.exc_value is not None
        else None
    )


def _follow_theme(app, window) -> None:  # type: ignore[no-untyped-def]
    """Re-theme the window when the desktop switches between light and dark."""
    from PySide6.QtCore import QTimer

    from euterpes import settings
    from euterpes.ui.theme import watch_gnome_dark_style

    def follow_the_desktop() -> None:
        if settings.get(settings.THEME) == "system":
            window.set_theme("system")  # the desktop switched between light and dark

    # Qt and (on GNOME) the settings portal both announce a switch, the portal twice: one
    # re-theme for them all.
    theme_switch = QTimer(window, singleShot=True, interval=150)
    theme_switch.timeout.connect(follow_the_desktop)
    app.styleHints().colorSchemeChanged.connect(lambda *_args: theme_switch.start())
    watch_gnome_dark_style(theme_switch.start, window)


def main(argv: list[str] | None = None) -> int:
    """Start the program, or run the self-test with ``--self-test``. Returns the exit code."""
    args = sys.argv[1:] if argv is None else argv
    if "--self-test" in args:
        return self_test()
    _configure_logging()
    from PySide6.QtCore import QTimer

    from euterpes import i18n, settings
    from euterpes.services.player import Player
    from euterpes.services.session import Session
    from euterpes.ui.main_window import MainWindow, welcome_text
    from euterpes.ui.score_view import load_music_font
    from euterpes.ui.single_instance import listen, message_from_args, send_to_running

    app = _application()
    if send_to_running(message_from_args(args)):
        return 0  # the running window opens the file and comes forward
    _theme(app)
    i18n.install(app, settings.get(settings.UI_LANGUAGE))
    output, synth, volume, clock, tone = _sound()
    outside = _outside(output, synth, volume, clock, tone)
    window = MainWindow(Session(welcome_text()), Player(clock, synth), load_music_font(), outside)
    listen(window, window.handle_launch)
    _report_errors(window)
    path = next((arg for arg in args if not arg.startswith("-")), None)
    if path:
        window.open_path(Path(path))
    else:
        window.reopen_last_piece()
    _follow_theme(app, window)
    window.show_fitted()
    window.tutorial.start_up()
    window.offer_library_setup()
    QTimer.singleShot(4000, window.check_for_updates)
    code = app.exec()
    outside.listener.stop()
    outside.midi.close()
    output.stop()
    return code


def self_test() -> int:
    """Check every layer without a window on screen or a sound card. 0 means all is well."""
    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    from PySide6.QtGui import QImage
    from PySide6.QtWidgets import QApplication

    from euterpes.adapters.clock import SystemClock
    from euterpes.adapters.pdf_pages import PdfiumPages
    from euterpes.dsp.synth import AdditiveSynth
    from euterpes.paths import resource_path
    from euterpes.services.player import Player
    from euterpes.services.session import Session
    from euterpes.ui.main_window import MainWindow, welcome_text
    from euterpes.ui.score_view import load_music_font

    app = QApplication.instance() or QApplication(["euterpes", "-platform", "offscreen"])
    session = Session(welcome_text())
    if not session.document.score.staves:
        print("self-test failed: the welcome score has no staves", file=sys.stderr)
        return 1
    pdf = Path(resource_path("library_seed", "seikilos-epitaph", "seikilos-epitaph.pdf"))
    if not PdfiumPages().render(pdf, 100, 1):
        print("self-test failed: the library's PDF preview drew no page", file=sys.stderr)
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
