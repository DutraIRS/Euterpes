"""Audiveris, the free engine that reads printed music, run as a program on this computer.

Audiveris is not part of Euterpes: it is a separate program, under its own licence (AGPL 3),
that Euterpes' packages carry beside it. Euterpes finds that one, or one installed, runs it on
one file at a time without a shell, follows what it says to know how far it is, and reads the
MusicXML it writes. Nothing leaves the computer.

The pages of a file are read side by side, which about halves the time. Audiveris 5.7 now and
then fails on a page that way; what it saved is given back to it, and it reads the pages left over
one at a time. If a page still crashes it (it does, on some scans), or a page it cannot
use keeps it from writing anything, the file is read again a picture to a page: see
:mod:`euterpes.adapters.omr_pages`. A picture whose staff lines stand too close for
Audiveris to find, a screenshot or a cut-out from a book, is drawn again bigger and
binarised at two sizes, read at both side by side, and the reading whose bars add up more
often kept; a larger picture that fails is drawn again the same way: see
:mod:`euterpes.adapters.omr_rescue`.
"""

from __future__ import annotations

import contextlib
import logging
import os
import re
import shutil
import signal
import subprocess
import sys
import threading
import time
from collections import deque
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from euterpes.adapters.omr_pages import PAGE_DPI, PAGE_SCALES, draw_pages, join_pages
from euterpes.adapters.omr_repair import repaired, repaired_archive
from euterpes.adapters.omr_rescue import is_small, rescues
from euterpes.core.importers.musicxml import bars_adding_up
from euterpes.core.ports import Watch

log = logging.getLogger(__name__)

TIMEOUT_SECONDS = 600
"""How long one page may take before it is given up."""

_STEPS = 20
"""The steps Audiveris takes on each page, each of which it names as it starts."""

_PAGES = re.compile(r"\b(\d+) sheets? in ")
_STEP = re.compile(r"\[(?P<sheet>[^\]]*)\].*\bStepMonitoring\b[^|]*\|\s*(?P<step>[A-Z_]+)")
_NO_WORDS = ("Missing support for", "languages: eng in legacy mode")
"""What Audiveris says when it has no data to read words with."""


def _candidates() -> list[Path]:
    """The places Audiveris is usually installed, besides the PATH."""
    roots = [os.environ.get(name) for name in ("ProgramFiles", "ProgramFiles(x86)", "LOCALAPPDATA")]
    found = []
    for root in filter(None, roots):
        for relative in ("Audiveris/Audiveris.exe", "Audiveris/bin/Audiveris.bat"):
            found.append(Path(root) / relative)
    found += [Path("/opt/audiveris/bin/Audiveris"), Path("/usr/bin/audiveris")]
    return found


PAGE_WORKERS = 2
"""How many pages are read at once when a file is read a page at a time."""

SWITCHES = ("smallHeads", "smallBeams")
"""What Audiveris reads only when asked; without these, grace notes come out wrong."""

SIDE_BY_SIDE = (
    "org.audiveris.omr.sheet.Book.processAllStubsInParallel",
    "org.audiveris.omr.util.OmrExecutors.useParallelism",
)
"""The settings that make Audiveris read the pages of a file at the same time."""


class AudiverisEngine:
    """An ``OmrEngine`` that runs Audiveris in batch mode."""

    name = "Audiveris"

    def __init__(self, executable: Path | None = None, shipped: Path | None = None) -> None:
        """Use ``executable``, or the Audiveris under ``shipped``, or one installed.

        ``shipped`` is the folder of what comes with Euterpes (``tools/fetch_engines.py``):
        ``audiveris`` and ``tessdata``, the data it reads words with.
        """
        self._executable = executable
        self._shipped = shipped

    def find(self) -> Path | None:
        """The Audiveris program, or None when there is none."""
        if self._executable is not None:
            return self._executable if self._executable.exists() else None
        if self._shipped is not None:  # the version Euterpes was tried with, first
            for relative in ("audiveris/Audiveris.exe", "audiveris/bin/Audiveris"):
                if (self._shipped / relative).exists():
                    return self._shipped / relative
        for name in ("audiveris", "Audiveris"):
            on_path = shutil.which(name)
            if on_path:
                return Path(on_path)
        return next((path for path in _candidates() if path.exists()), None)

    def available(self) -> bool:
        """Whether Audiveris is installed."""
        return self.find() is not None

    def recognise(self, page: Path, out_dir: Path, watch: Watch | None = None) -> Path:
        """Read a file of pages and return the MusicXML file Audiveris wrote.

        Raises:
            RuntimeError: If Audiveris is missing, fails, takes too long, writes no music, or
                was asked to stop.
        """
        program = self.find()
        if program is None:
            raise RuntimeError("Audiveris is not installed")
        watch = watch or Watch()
        picture = page.suffix.lower() != ".pdf"
        if picture and is_small(page):
            # Audiveris finds no staff in it as it is: straight to the drawings it can read.
            found = self._best_rescue(program, page, out_dir, watch)
            if found is not None:
                return _with_notes_put_back(found)
            picture = False  # drawn again already: what is left is to try it as it is
        reading = _Reading(watch, self._environment())
        code = reading.run(_command(program, page, out_dir, SIDE_BY_SIDE))
        saved = sorted(out_dir.rglob("*.omr"))
        if not _written(out_dir) and saved:
            code = reading.run(_command(program, saved[0], out_dir))
        if not _written(out_dir) and saved:
            # What was saved will not do: all of it again, a page at a time.
            code = reading.run(_command(program, page, out_dir / "again"))
        written = _written(out_dir)
        if (reading.crashed or not written) and page.suffix.lower() == ".pdf":
            joined = self._page_by_page(program, page, out_dir / "pages", watch)
            if joined is not None:
                return joined
        if not written and picture:
            found = self._best_rescue(program, page, out_dir, watch)
            written = [found] if found is not None else []
        if not written:
            detail = reading.last[-1] if reading.last else ""
            raise RuntimeError(f"Audiveris found no music ({code}) {detail}")
        return _with_notes_put_back(written[0])

    def _page_by_page(self, program: Path, pdf: Path, out_dir: Path, watch: Watch) -> Path | None:
        """Read a PDF a page at a time, as pictures, and join what could be read.

        A page that fails is drawn again at another size, which Audiveris takes differently.
        Returns the joined MusicXML file, or None when no page could be read.
        """
        try:
            pictures = draw_pages(pdf, out_dir)
        except (ImportError, OSError, RuntimeError, ValueError):
            return None
        environment = self._environment()
        finished = 0
        lock = threading.Lock()

        def read_one(number: int) -> Path | None:
            nonlocal finished
            found: list[Path] = []
            for scale in PAGE_SCALES:
                if watch.stopped.is_set():
                    break
                picture = pictures[number]
                if scale != 1.0:
                    picture = draw_pages(pdf, out_dir / f"x{scale}", PAGE_DPI * scale, number)[
                        number
                    ]
                folder = out_dir / f"page{number}-{scale}"
                own = Watch()  # its progress is not the whole file's
                own.stopped = watch.stopped
                _Reading(own, environment).run(_command(program, picture, folder))
                watch.words_unread = watch.words_unread or own.words_unread
                found = _written(folder)
                if found:
                    break
            with lock:
                finished += 1
                watch.reached(min(finished / len(pictures), 0.99))
            return found[0] if found else None

        with ThreadPoolExecutor(max_workers=PAGE_WORKERS) as pool:
            results = list(pool.map(read_one, sorted(pictures)))
        files = [path for path in results if path is not None]
        return join_pages(files, out_dir / "joined.musicxml") if files else None

    def _best_rescue(self, program: Path, page: Path, out_dir: Path, watch: Watch) -> Path | None:
        """Read a picture drawn again at each size worth trying, side by side; the best reading.

        Audiveris reads a small picture differently at each size, now missing a dot, now a
        beam; the reading kept is the one whose bars add up most often, then the one with
        more bars. Returns None when no drawing could be made or read.

        Raises:
            RuntimeError: If the reading was stopped.
        """
        drawn = _rescues(page, out_dir)
        if not drawn:
            return None
        environment = self._environment()
        shares = [0.0] * len(drawn)

        def read_one(index: int) -> Path | None:
            def heard(share: float) -> None:
                shares[index] = share
                watch.reached(min(sum(shares) / len(shares), 0.99))

            own = Watch(heard)
            own.stopped = watch.stopped
            folder = out_dir / drawn[index].stem
            try:
                _Reading(own, environment).run(_command(program, drawn[index], folder))
            except RuntimeError:
                if watch.stopped.is_set():
                    raise
                return None  # this size failed; the other may not have
            watch.words_unread = watch.words_unread or own.words_unread
            found = _written(folder)
            return found[0] if found else None

        with ThreadPoolExecutor(max_workers=len(drawn)) as pool:
            found = [path for path in pool.map(read_one, range(len(drawn))) if path is not None]
        return max(found, key=_bars_adding_up, default=None)

    def _environment(self) -> dict[str, str] | None:
        """The program's environment: pointed at the shipped text data, when there is some.

        Audiveris needs Tesseract's data with both its engines, which what other programs
        install often lacks, so the shipped data goes before what the system names.
        """
        extra = {}
        data = None if self._shipped is None else self._shipped / "tessdata"
        if data is not None and (data / "eng.traineddata").exists():
            extra["TESSDATA_PREFIX"] = str(data)
        home = os.environ.get("HOME")
        if os.environ.get("SNAP") and home:
            # Java asks the system for the user's home, which a snap may not write in.
            extra["JAVA_TOOL_OPTIONS"] = f"-Duser.home={home}"
            for name, folder in (("CONFIG", ".config"), ("CACHE", ".cache")):
                extra[f"XDG_{name}_HOME"] = f"{home}/{folder}"
            extra["XDG_DATA_HOME"] = f"{home}/.local/share"
        return {**os.environ, **extra} if extra else None


def _with_notes_put_back(written: Path) -> Path:
    """The MusicXML file, rewritten with the notes Audiveris left out of it, if it left any.

    They are found in the ``.omr`` book Audiveris saves beside its MusicXML (see
    :mod:`euterpes.adapters.omr_repair`). The file is only rewritten when something was put back.
    """
    book = written.with_suffix(".omr")
    if not book.is_file():
        return written
    try:
        data = written.read_bytes()
        mended = (
            repaired_archive(data, book.read_bytes())
            if written.suffix == ".mxl"
            else repaired(data, book.read_bytes())
        )
        if mended is not None:
            written.write_bytes(mended)
    except (OSError, ValueError):
        log.warning("could not put back the notes Audiveris left out", exc_info=True)
    return written


def _command(program: Path, source: Path, out_dir: Path, settings: tuple[str, ...] = ()) -> list:
    command = [str(program), "-batch"]
    switches = [f"org.audiveris.omr.sheet.ProcessingSwitches.{name}" for name in SWITCHES]
    for name in (*switches, *settings):
        command += ["-constant", f"{name}=true"]
    return [*command, "-export", "-output", str(out_dir), "--", str(source)]


def _written(out_dir: Path) -> list[Path]:
    return sorted(out_dir.rglob("*.mxl")) + sorted(out_dir.rglob("*.musicxml"))


def _rescues(page: Path, out_dir: Path) -> list[Path]:
    """The picture drawn again at sizes Audiveris might read, or nothing at all."""
    try:
        return rescues(page, out_dir / "rescued")
    except (OSError, ValueError):
        return []


def _bars_adding_up(written: Path) -> tuple[float, int]:
    """How often a reading's bars hold just their bar's worth, and how many bars it has."""
    try:
        complete, total = bars_adding_up(written.read_bytes())
    except (OSError, ValueError):
        return 0.0, 0
    return (complete / total if total else 0.0), total


class _Reading:
    """One file being read, over as many runs of the program as it takes."""

    def __init__(self, watch: Watch, environment: dict[str, str] | None = None) -> None:
        self.watch = watch
        self.environment = environment
        self.pages = 1
        self.done: set[tuple[str, str]] = set()
        self.last: deque[str] = deque(maxlen=5)
        """The last lines the program said, for the reason it failed."""
        self.crashed = False
        """Whether it failed in the middle of a page, which another way of reading may not."""

    def run(self, command: list[str]) -> int:
        """Run the program to its end, following it. Returns its exit code.

        Raises:
            RuntimeError: If it cannot be started, takes too long, or was asked to stop.
        """
        self._check_stopped()
        try:
            process = subprocess.Popen(
                command,
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                env=self.environment,
                creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
                start_new_session=sys.platform != "win32",  # so it can be ended with its child
            )
        except OSError as error:
            raise RuntimeError(f"Audiveris did not start: {error}") from error
        ended = threading.Event()
        late = threading.Event()
        guard = threading.Thread(target=self._guard, args=(process, ended, late), daemon=True)
        guard.start()
        try:
            for raw in process.stdout:
                self._heard(raw.decode(errors="replace").strip())
            code = process.wait()
        finally:
            ended.set()
            guard.join()
        self._check_stopped()
        if late.is_set():
            raise RuntimeError("Audiveris did not finish: it took too long")
        return code

    def _check_stopped(self) -> None:
        if self.watch.stopped.is_set():
            raise RuntimeError("the reading was stopped")

    def _guard(self, process: subprocess.Popen, ended: threading.Event, late: threading.Event):
        """End the program if the reading is stopped, or lasts too long for its pages."""
        began = time.monotonic()
        while not ended.wait(0.2):
            if time.monotonic() - began > TIMEOUT_SECONDS * self.pages:
                late.set()
            elif not self.watch.stopped.is_set():
                continue
            _end(process)
            return

    def _heard(self, line: str) -> None:
        """Take in one line the program said."""
        if not line:
            return
        self.last.append(line)
        if "Error in performing" in line or "Could not export since" in line:
            self.crashed = True
        pages = _PAGES.search(line)
        if pages:
            self.pages = max(int(pages.group(1)), 1)
        if any(sign in line for sign in _NO_WORDS):
            self.watch.words_unread = True
        step = _STEP.search(line)
        if step:
            self.done.add((step["sheet"], step["step"]))
            self.watch.reached(min(len(self.done) / (_STEPS * self.pages), 0.99))


def _end(process: subprocess.Popen) -> None:
    """End the program and the Java process it starts."""
    if sys.platform == "win32":
        subprocess.run(
            ["taskkill", "/T", "/F", "/PID", str(process.pid)],
            capture_output=True,
            check=False,
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
        )
    else:
        with contextlib.suppress(ProcessLookupError):
            os.killpg(process.pid, signal.SIGKILL)
    process.kill()
