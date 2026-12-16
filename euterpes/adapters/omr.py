"""homr, the free engine that reads printed music, run in a process of its own on this computer.

homr is not part of Euterpes: it is a separate program, under its own licence (AGPL 3), that
Euterpes' packages carry beside it, with the three models it reads with
(``tools/fetch_engines.py``). Euterpes runs :mod:`euterpes.omr_worker` beside itself, without a
shell, follows the file it writes how far it is in, and reads the MusicXML it writes. A process
of its own gives back the memory the models take when it ends, and can be ended to stop it.
Nothing leaves the computer.

A PDF is drawn first, a picture to a page (:mod:`euterpes.adapters.omr_pages`); the pages homr
can read are joined one after the other, and a page it cannot, a title page or a page of words,
is left out.
"""

from __future__ import annotations

import contextlib
import importlib.util
import logging
import os
import shutil
import signal
import subprocess
import sys
import time
from collections.abc import Sequence
from pathlib import Path

from euterpes.adapters.omr_pages import draw_pages
from euterpes.core.ports import RecognitionError, Watch
from euterpes.core.text import N_
from euterpes.omr_worker import (
    INK_SWITCH,
    NOTHING_READ,
    WORD_MODELS,
    found_no_music,
    has_models,
    sweep_stale,
)

log = logging.getLogger(__name__)

TIMEOUT_SECONDS = 600
"""How long one page may take before the reading is given up."""

WORKER_SWITCH = "--read-music"
"""What tells the packaged command line to be the worker (``packaging/cli_launcher.py``)."""

NOTED = ("words not ", "hairpins not ", "pedal not ")
"""How the worker's lines begin that say what it left unread or unwritten on a page it read."""


class HomrEngine:
    """An ``OmrEngine`` that runs homr with the models that come with Euterpes."""

    name = "homr"

    def __init__(self, shipped: Path | None = None) -> None:
        """Use the models in ``shipped / "homr"``: the folder of what comes with Euterpes."""
        self._models = None if shipped is None else shipped / "homr"

    def models(self) -> Path | None:
        """The folder of homr's models, or None when one of them is missing."""
        folder = self._models
        if folder is None or not has_models(folder):
            return None
        return folder

    def available(self) -> bool:
        """Whether homr and its models are here."""
        if self.models() is None:
            return False
        return getattr(sys, "frozen", False) or importlib.util.find_spec("homr") is not None

    def recognise(self, page: Path, out_dir: Path, watch: Watch | None = None) -> Path:
        """Read a picture, or each page of a PDF, and return the MusicXML file homr wrote.

        Raises:
            RuntimeError: If homr is missing, fails, takes too long, finds no music, or was
                asked to stop.
        """
        models = self.models()
        if models is None:
            raise RecognitionError(N_("homr's models are missing"))
        watch = watch or Watch()
        sweep_stale(keep=out_dir)
        out_dir.mkdir(parents=True, exist_ok=True)
        if page.suffix.lower() == ".pdf":
            try:
                pictures = [path for _, path in sorted(draw_pages(page, out_dir / "pages").items())]
            except (ImportError, OSError, RuntimeError, ValueError) as error:
                raise RecognitionError(
                    N_("the PDF could not be drawn: {error}"), error=str(error)
                ) from error
        else:
            pictures = [out_dir / f"page{page.suffix.lower()}"]
            shutil.copyfile(page, pictures[0])  # homr writes beside the picture: not beside yours
        output = out_dir / "read.musicxml"
        progress = out_dir / "progress.txt"
        command = [*worker_command(), str(models), str(progress), str(output)]
        code, said = _run([*command, *map(str, pictures)], progress, watch, len(pictures))
        for line in said:  # what was left unread on a page that was read, before it is deleted
            if any(line.startswith(what) for what in NOTED):
                log.info("homr: %s", line)
        if code != 0 or not output.is_file():
            _log_tail(progress.with_name("homr.log"), code)
            raise found_no_music(said, f"exit code {code}")
        return output


class InkReader:
    """A ``HandwritingReader``: RapidOCR with the word models that come with homr's.

    It runs in the worker's process, so what it loads is freed when the words are read.
    """

    def __init__(self, shipped: Path | None = None) -> None:
        """Use the models in ``shipped / "homr"``: the folder of what comes with Euterpes."""
        self._models = None if shipped is None else shipped / "homr"

    def available(self) -> bool:
        """Whether the reader and its models are here."""
        folder = self._models
        if folder is None or not all((folder / name).is_file() for name in WORD_MODELS):
            return False
        return getattr(sys, "frozen", False) or importlib.util.find_spec("rapidocr") is not None

    def read(self, lines: Sequence[Path]) -> str:
        """The words in the pictures, each of one line of writing, joined by line breaks.

        Raises:
            RecognitionError: If the reader is missing, fails or takes too long.
        """
        if self._models is None or not self.available():
            raise RecognitionError(N_("the handwriting reader is missing"))
        output = lines[0].with_name("read.txt")
        command = [*worker_command(), INK_SWITCH, str(self._models), str(output)]
        progress = lines[0].with_name("progress.txt")
        code, _said = _run([*command, *map(str, lines)], progress, Watch(), len(lines))
        if code != 0 or not output.is_file():
            _log_tail(progress.with_name("homr.log"), code)
            raise RecognitionError(N_("the handwriting could not be read"))
        return output.read_text(encoding="utf-8").strip()


def worker_command() -> list[str]:
    """The command that starts :mod:`euterpes.omr_worker`: from the package, or the source."""
    if getattr(sys, "frozen", False):
        folder = Path(sys.executable).resolve().parent
        name = "euterpes-cli.exe" if sys.platform == "win32" else "euterpes-cli"
        return [str(folder / name), WORKER_SWITCH]
    return [sys.executable, "-m", "euterpes.omr_worker"]


def _environment() -> dict[str, str]:
    """This program's environment, with the source tree on the worker's path."""
    source = str(Path(__file__).resolve().parent.parent.parent)
    known = os.environ.get("PYTHONPATH")
    return {**os.environ, "PYTHONPATH": source + (os.pathsep + known if known else "")}


def _run(command: list[str], progress: Path, watch: Watch, pages: int) -> tuple[int, list[str]]:
    """Run the worker to its end, following its progress. Returns its exit code and lines.

    Raises:
        RuntimeError: If it cannot be started, takes too long, or was asked to stop.
    """
    if watch.stopped.is_set():
        raise RecognitionError(N_("the reading was stopped"))
    log_file = progress.with_name("homr.log")
    with log_file.open("wb") as output:
        try:
            process = subprocess.Popen(
                command,
                stdin=subprocess.DEVNULL,
                stdout=output,
                stderr=subprocess.STDOUT,
                env=None if getattr(sys, "frozen", False) else _environment(),
                creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
                start_new_session=sys.platform != "win32",  # so it can be ended with its child
            )
        except OSError as error:
            raise RecognitionError(N_("homr did not start: {error}"), error=str(error)) from error
        began = time.monotonic()
        while process.poll() is None:
            time.sleep(0.2)
            _heard(progress, watch)
            if watch.stopped.is_set():
                _end(process)
                raise RecognitionError(N_("the reading was stopped"))
            if time.monotonic() - began > TIMEOUT_SECONDS * pages:
                _end(process)
                raise RecognitionError(N_("homr did not finish: it took too long"))
    return process.returncode, _heard(progress, watch)


def _log_tail(log_file: Path, code: int) -> None:
    """Log the end of what the worker printed, a traceback where it broke, before it is deleted."""
    try:
        tail = log_file.read_text(encoding="utf-8", errors="replace").strip().splitlines()
    except OSError:
        return
    if code == NOTHING_READ:  # homr's own account of the pages it could not read
        log.info("homr read no page: %s", "\n".join(tail[-10:]))
    else:
        log.warning("homr failed (exit code %s): %s", code, "\n".join(tail[-20:]))


def _heard(progress: Path, watch: Watch) -> list[str]:
    """The lines the worker wrote so far, the last share it gave passed on to ``watch``."""
    try:
        lines = progress.read_text(encoding="utf-8").splitlines()
    except OSError:
        return []
    for line in reversed(lines):
        with contextlib.suppress(ValueError):
            watch.reached(min(float(line), 0.99))
            break
    return lines


def _end(process: subprocess.Popen) -> None:
    """End the worker and anything it started."""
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
    process.wait()
