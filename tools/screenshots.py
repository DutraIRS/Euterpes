"""Render screenshots of the real program, offscreen, for the website and the docs.

Run with:  python tools/screenshots.py [output-folder]

Every page is captured in the light and the dark theme. Settings and data go to a temporary
folder, so your own preferences and library are untouched, and no sound is made.
"""

from __future__ import annotations

import json
import math
import os
import shutil
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
TMP = Path(tempfile.mkdtemp(prefix="euterpes-shots-"))
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
os.environ.setdefault("QT_QPA_FONTDIR", str(Path(os.environ.get("WINDIR", "C:/Windows")) / "Fonts"))
os.environ["EUTERPES_SETTINGS_FILE"] = str(TMP / "settings.ini")
os.environ["LOCALAPPDATA"] = str(TMP / "local")

from PySide6.QtCore import QEventLoop, QThreadPool, QTimer  # noqa: E402
from PySide6.QtWidgets import QApplication  # noqa: E402

from euterpes import settings  # noqa: E402
from euterpes.core.frames import PitchFrame  # noqa: E402
from euterpes.core.library import LibraryPiece  # noqa: E402
from euterpes.core.practice import Verdict  # noqa: E402
from euterpes.core.tuning import frequency_of  # noqa: E402
from euterpes.paths import resource_path  # noqa: E402
from euterpes.services.library import Library  # noqa: E402
from euterpes.ui import theme  # noqa: E402

SIZE = (1440, 900)
PIECE = "mozart-menuet-kv-2"
"""The piece shown on the Write and Practise pages."""


def settle(app: QApplication, ms: int = 300) -> None:
    """Let layouts, timers and background work finish before a picture is taken."""
    for _ in range(2):
        QThreadPool.globalInstance().waitForDone(20000)
        loop = QEventLoop()
        QTimer.singleShot(ms, loop.quit)
        loop.exec()
        app.processEvents()


def demo_library() -> Path:
    """A library holding the pieces Euterpes ships, their text only, in folders by era."""
    from euterpes.ui.library_seed import _manifest_entries

    root = TMP / "Library"
    library = Library(root)
    for entry in _manifest_entries():
        piece = LibraryPiece.from_mapping(entry)
        source = Path(resource_path("library_seed", piece.slug, f"{piece.slug}.ly"))
        library.add_piece(piece, {"ly": source}, under=str(entry.get("era", "")))
    return root


def demo_sessions() -> None:
    """A fortnight of tuning sessions for the tuner's history chart."""
    sessions = [
        {
            "date": f"2026-11-{day:02d}",
            "readings": 400,
            "minutes": 4 + day % 4,
            "mean_cents": -3 + day * 0.15,
            "spread_cents": 9 - day * 0.4,
            "in_tune_share": min(0.38 + day * 0.035, 0.92),
            "drift_per_minute": -2 + day * 0.1,
        }
        for day in range(1, 15)
    ]
    settings.put(settings.TUNER_SESSIONS, json.dumps(sessions))
    settings.put(settings.TUNER_INSTRUMENT, "violin")


def shoot(app: QApplication, out: Path, mode: str) -> None:
    """Every page of one window in one theme."""
    from euterpes.adapters.clock import SystemClock
    from euterpes.dsp.synth import AdditiveSynth
    from euterpes.services.player import Player
    from euterpes.services.session import Session
    from euterpes.ui.main_window import WRITE, MainWindow
    from euterpes.ui.nav_rail import COMPOSITION, LIBRARY, METRONOME, PRACTISE, TUNER
    from euterpes.ui.score_view import load_music_font

    settings.put(settings.THEME, mode)
    theme.apply_theme(app, mode)
    text = Path(resource_path("library_seed", PIECE, f"{PIECE}.ly")).read_text(encoding="utf-8")
    window = MainWindow(Session(text), Player(SystemClock(), AdditiveSynth()), load_music_font())
    window.resize(*SIZE)
    window.show()
    settle(app, 600)

    events = [e for e in window._document.score.events() if e.notes]
    window._view.note_pressed.emit(events[5].id, 0)
    window._note_clicked(events[5].id)
    window._palette.set_value(2)
    settle(app)
    window.grab().save(str(out / f"write-{mode}.png"))

    window.show_page(PRACTISE)
    verdicts = [Verdict.CORRECT] * 9 + [Verdict.LATE, Verdict.CORRECT, Verdict.WRONG]
    window._view.set_marks({e.id: v for e, v in zip(events, verdicts, strict=False)})
    window._view.set_cursor(events[len(verdicts)].onset)
    settle(app)
    window.grab().save(str(out / f"practise-{mode}.png"))
    window._view.set_marks({})
    window._view.set_cursor(None)

    window.show_page(TUNER)
    tuner = window._tuner
    tuner.choose(69)
    tuner.set_listening(True)
    for index in range(240):
        cents = 6 * math.sin(index / 18) - index / 80
        tuner.show_frame(PitchFrame(index * 0.05, frequency_of(69 + cents / 100), 0.4))
    tuner._show_log()
    settle(app)
    window.grab().save(str(out / f"tuner-{mode}.png"))
    tuner.set_listening(False)

    pages = ((METRONOME, "metronome"), (COMPOSITION, "composition"), (LIBRARY, "library"))
    for page, name in pages:
        window.show_page(page)
        settle(app)
        window.grab().save(str(out / f"{name}-{mode}.png"))

    window.show_page(WRITE)
    window.tutorial.begin()
    settle(app)
    window.grab().save(str(out / f"tutorial-{mode}.png"))
    window.tutorial.hide()

    window._session.set_text(window._session._saved)
    window.close()
    settle(app, 100)


def main() -> None:
    """Write every screenshot."""
    out = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "website" / "assets" / "screenshots"
    out.mkdir(parents=True, exist_ok=True)
    app = QApplication(sys.argv[:1])
    settings.put(settings.LIBRARY_PATH, str(demo_library()))
    settings.put(settings.LIBRARY_AUDIO, 99)  # no audio to render for the pictures
    settings.put(settings.TUTORIAL_STATE, "declined")
    settings.put(settings.UPDATE_CHECK, False)
    demo_sessions()
    for mode in ("light", "dark"):
        shoot(app, out, mode)
    shutil.rmtree(TMP, ignore_errors=True)
    print("Screenshots written to", out)


if __name__ == "__main__":
    main()
