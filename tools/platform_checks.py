"""Do the scriptable part of PLATFORM_CHECKS.md, the same way on every system.

Run with:  python tools/platform_checks.py [--shots-only]

It runs the tests behind each item on the real desktop (windows open and close by themselves:
leave the mouse and keyboard alone until it says it is done), then takes the same pictures on
every system, at 100 % and at 150 % of the desktop's scale. All of it goes to
``platform-check/<system>/`` with a report.md, so two systems can be compared side by side.
Settings and data go to a temporary folder, and no sound is made.
"""

from __future__ import annotations

import os
import platform
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

ITEMS = (
    ("1.2 Tutorial card", ("test_tutorial.py",)),
    ("1.6 Tempo up to 400 %", ("test_transport_tempo.py", "../core/test_scheduler.py")),
    ("1.6 Undo and Redo with the quick tools", ("test_ribbon.py",)),
    ("1.6 One window at a time", ("test_single_instance.py",)),
    ("1.6 Scroll while playing", ("test_scroll_while_playing.py",)),
    ("1.6 The held stick is silent", ("test_pendulum.py", "test_metronome_page.py")),
    ("1.6 Loop the selected bars", ("test_loop.py",)),
    ("1.6 Where a click puts the cursor", ("test_cursor_clicks.py", "test_pointer_states.py")),
    ("1.6 Trills, espressivo and staccato dots", ("../core/engraving/test_marks.py",)),
    ("1.6 Colours of your own", ("test_theme_colours.py", "test_black_theme.py")),
    ("1.6 Drag a note to another beat", ("test_drag_in_time.py",)),
)

BY_HAND = """\
## Still for a person (the script cannot tell)

- Sound by ear: tempo at 400 % even; the held metronome stick silent; looped bars alone heard.
- A touchpad or touch screen: scroll while playing, dragging the stick and a note.
- The pointer's shapes in the desktop's cursor theme; the desktop's own colour picker.
- A `.ly` file double-clicked in the file manager brings the running window forward.
- Dark and light switched in the system's settings while the program runs.
"""


def native() -> str:
    """The Qt platform of the desktop the script runs on."""
    if sys.platform == "win32":
        return "windows"
    return "wayland" if os.environ.get("WAYLAND_DISPLAY") else "xcb"


def system() -> str:
    """A folder name for this system, such as windows or linux-kde."""
    if sys.platform == "win32":
        return "windows"
    desktop = os.environ.get("XDG_CURRENT_DESKTOP", "desktop").split(":")[-1]
    return f"{sys.platform}-{desktop.lower()}"


def run_tests() -> list[tuple[str, bool, str]]:
    """Each item's tests on the native platform: the item, whether all passed, pytest's count."""
    results = []
    for item, files in ITEMS:
        paths = [str((ROOT / "tests" / "ui" / name).resolve()) for name in files]
        done = subprocess.run(
            [sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider", *paths],
            cwd=ROOT,
            env={**os.environ, "QT_QPA_PLATFORM": native()},
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            check=False,
            timeout=600,
        )
        lines = done.stdout.strip().splitlines()
        failed = [line for line in lines if line.startswith("FAILED")]
        summary = "; ".join([lines[-1] if lines else done.stderr[-300:], *failed])
        results.append((item, done.returncode == 0, summary))
        print(("ok   " if done.returncode == 0 else "FAIL ") + item, flush=True)
    return results


def shoot(out: Path, percent: str) -> None:
    """Take the pictures at one scale; run in a process of its own, as Qt reads it once."""
    sys.path.insert(0, str(ROOT))
    sys.path.insert(0, str(ROOT / "tools"))
    import screenshots  # sends settings and data to a temporary folder
    from PySide6.QtWidgets import QApplication

    from euterpes import i18n, settings
    from euterpes.adapters.clock import SystemClock
    from euterpes.dsp.synth import AdditiveSynth
    from euterpes.paths import resource_path
    from euterpes.services.player import Player
    from euterpes.services.session import Session
    from euterpes.ui.main_window import MainWindow
    from euterpes.ui.score_view import load_music_font
    from euterpes.ui.theme import apply_theme

    app = QApplication(sys.argv[:1])
    i18n.install(app, "en")
    settings.put(settings.TUTORIAL_STATE, "declined")
    settings.put(settings.UPDATE_CHECK, False)
    screen = app.primaryScreen()
    (out / f"screen-{percent}.txt").write_text(
        f"platform {app.platformName()}, style {app.style().name()}, font {app.font().family()} "
        f"{app.font().pointSizeF()} pt, scale {screen.devicePixelRatio()}, "
        f"screen {screen.availableGeometry().width()}x{screen.availableGeometry().height()}\n",
        encoding="utf-8",
    )
    seed = resource_path("library_seed")
    chopin = (seed / "chopin-nocturne-op-9-no-2" / "chopin-nocturne-op-9-no-2.ly").read_text(
        encoding="utf-8"
    )
    marks = r"{ c''4\espressivo d''-. c'-. e''\startTrillSpan | f''2 g''4\stopTrillSpan r }"

    def window_with(text: str) -> MainWindow:
        window = MainWindow(
            Session(text), Player(SystemClock(), AdditiveSynth()), load_music_font()
        )
        window.resize(1200, 680)
        window.show()
        screenshots.settle(app)
        return window

    def picture(window: MainWindow, name: str) -> None:
        screenshots.settle(app)
        window.grab().save(str(out / f"{name}-{percent}.png"))

    def close(window: MainWindow) -> None:
        window._session.set_text(window._session._saved)
        window.close()

    for mode in ("light", "dark"):
        settings.put(settings.THEME, mode)
        apply_theme(app, mode)
        window = window_with(marks)
        window.set_theme(mode)
        picture(window, f"marks-and-ribbon-{mode}")
        window.ribbon.ribbon.tabs.setCurrentIndex(window.ribbon.ribbon.tabs.count() - 1)
        picture(window, f"view-tab-{mode}")
        window.tutorial.offer()
        picture(window, f"tutorial-{mode}")
        close(window)

    settings.put(settings.THEME, "light")
    apply_theme(app, "light")
    window = window_with(chopin)
    window.set_theme("light")
    score = window._document.score
    bars = score.bars
    chosen = [e.id for e in score.events() if e.notes and bars[6].start <= e.onset < bars[7].end]
    window._staff_editor._choose(chosen)
    window._bar.loop_button.click()
    window._view.set_cursor(bars[6].start)
    rect = window._view.cursor_rect()
    if rect is not None:
        window._view.reveal(rect)
    picture(window, "chopin-bar-7-loop")
    window._bar.loop_button.click()
    close(window)

    settings.put(settings.THEME_COLOUR + "accent", "#2e7d32")
    window = window_with(marks)
    window.set_theme("light")
    picture(window, "own-accent")
    close(window)


def main(argv: list[str]) -> int:
    """Run the tests and take the pictures. Returns 0 when every test passed."""
    out = ROOT / "platform-check" / system()
    out.mkdir(parents=True, exist_ok=True)
    if argv[:1] == ["--shoot"]:
        shoot(out, argv[1])
        return 0
    results = [] if "--shots-only" in argv else run_tests()
    pictures_ok = True
    for percent, factor in (("100", "1"), ("150", "1.5")):
        environment = {**os.environ, "QT_QPA_PLATFORM": native(), "QT_SCALE_FACTOR": factor}
        done = subprocess.run(
            [sys.executable, __file__, "--shoot", percent],
            cwd=ROOT,
            env=environment,
            check=False,
            timeout=300,
        )
        pictures_ok = pictures_ok and done.returncode == 0
    commit = subprocess.run(
        ["git", "log", "-1", "--format=%h %s"],
        cwd=ROOT,
        capture_output=True,
        text=True,
        check=False,
    ).stdout.strip()
    screens = "".join(path.read_text(encoding="utf-8") for path in sorted(out.glob("screen-*.txt")))
    rows = "".join(
        f"| {item} | {'passed' if ok else '**failed**'} | {summary} |\n"
        for item, ok, summary in results
    )
    report = (
        f"# Platform check: {system()}\n\n"
        f"- {platform.platform()}, Python {platform.python_version()}\n"
        f"- Commit: {commit}\n\n"
        f"```\n{screens}```\n\n"
        "## Tests on the real desktop\n\n"
        f"| Item | Result | pytest |\n|---|---|---|\n{rows}\n"
        f"## Pictures\n\n{'Taken' if pictures_ok else '**Failed**'}: "
        f"{len(list(out.glob('*.png')))} in this folder.\n\n{BY_HAND}"
    )
    (out / "report.md").write_text(report, encoding="utf-8")
    print(f"Done. Report: {out / 'report.md'}")
    return 0 if pictures_ok and all(ok for _item, ok, _summary in results) else 1


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
