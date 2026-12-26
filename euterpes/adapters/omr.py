"""homr, the free engine that reads printed music, run in a process of its own on this computer.

homr is not part of Euterpes: it is a separate program, under its own licence (AGPL 3), that
Euterpes' packages carry beside it, with the models it reads with
(``tools/fetch_engines.py``). Euterpes runs :mod:`euterpes.omr_worker` beside itself, without a
shell, follows the file it writes how far it is in, and reads the MusicXML it writes. A process
of its own gives back the memory the models take when it ends, and can be ended to stop it.
Nothing leaves the computer.

A PDF is drawn first, a picture to a page, and the pages of a TIFF file are taken apart
(:mod:`euterpes.adapters.omr_pages`); the pages homr can read are joined one after the other, and
a page it cannot, a title page or a page of words, is left out.
"""

from __future__ import annotations

import contextlib
import importlib.util
import logging
import os
import re
import shutil
import signal
import subprocess
import sys
import tempfile
import time
from collections.abc import Sequence
from pathlib import Path
from typing import BinaryIO

from euterpes.adapters.omr_pages import draw_pages
from euterpes.adapters.omr_parallel import merged, threads_each, unfinished, worker_count
from euterpes.core.ports import RecognitionError, Watch
from euterpes.core.text import N_
from euterpes.omr_staves import THREADS_VARIABLE
from euterpes.omr_worker import (
    INK_SWITCH,
    JOIN_SWITCH,
    NOTHING_READ,
    PAGES_SWITCH,
    PART_SWITCH,
    WORD_MODELS,
    found_no_music,
    has_models,
    left_out_of,
    picture_result,
    sweep_stale,
)

log = logging.getLogger(__name__)

TIMEOUT_SECONDS = 600
"""How long one page may take before the reading is given up."""

WORKER_SWITCH = "--read-music"
"""What tells the packaged command line to be the worker (``packaging/cli_launcher.py``)."""

_FAILED = re.compile(r"failed (.+?): ")
"""How the worker's line begins that says why nothing was read from a picture, by its name."""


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
        kind = page.suffix.lower()
        if kind == ".pdf":
            try:
                drawn = draw_pages(page, out_dir / "pages")
            except (ImportError, OSError, RuntimeError, ValueError) as error:
                log.warning("the pages of %s could not be drawn: %s", page.name, error)
                raise RecognitionError(
                    N_("{name} could not be drawn as a picture"), name=page.name
                ) from error
            pictures = [path for _, path in sorted(drawn.items())]
        elif kind in (".tif", ".tiff"):
            pictures = _parted(page, out_dir, watch)
        else:
            pictures = [out_dir / f"page{page.suffix.lower()}"]
            shutil.copyfile(page, pictures[0])  # homr writes beside the picture: not beside yours
        output = out_dir / "read.musicxml"
        progress = out_dir / "progress.txt"
        workers = worker_count(len(pictures))
        if workers > 1:
            code, said = _run_shared(models, output, pictures, workers, watch)
        else:
            command = [*worker_command(), str(models), str(progress), str(output)]
            code, said = _run([*command, *map(str, pictures)], progress, watch, len(pictures))
        for line in said:  # what was left unread on a page, before it is deleted
            log.info("homr: %s", line)
        if code != 0 or not output.is_file():
            _log_tail(progress.with_name("homr.log"), code)
            raise found_no_music(said, f"exit code {code}")
        failed = {found[1] for line in said if (found := _FAILED.match(line))}
        watch.unread += [n for n, picture in enumerate(pictures, 1) if picture.name in failed]
        watch.left_out += left_out_of(said, [picture.name for picture in pictures])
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


def _parted(book: Path, out_dir: Path, watch: Watch) -> list[Path]:
    """The pages of a TIFF file as pictures in the ``pages`` of ``out_dir``, in their order.

    A worker takes the file apart, as a worker reads every other picture: this program opens none.

    Raises:
        RuntimeError: If the worker cannot be started, takes too long, was asked to stop, or
            finds no picture in the file.
    """
    folder, progress = out_dir / "pages", out_dir / "parting.txt"
    code, _said = _run(
        [*worker_command(), PAGES_SWITCH, str(book), str(folder)], progress, watch, 1
    )
    pictures = sorted(folder.glob("page*.png"), key=lambda picture: int(picture.stem[4:]))
    if code != 0 or not pictures:
        log.warning("the pages of %s could not be taken apart", book.name)
        _log_tail(progress.with_name("homr.log"), code)
        raise RecognitionError(N_("{name} could not be drawn as a picture"), name=book.name)
    return pictures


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
        process = _start(command, output)
        began = time.monotonic()
        try:
            while process.poll() is None:
                time.sleep(0.2)
                _heard(progress, watch)
                if watch.stopped.is_set():
                    raise RecognitionError(N_("the reading was stopped"))
                if time.monotonic() - began > TIMEOUT_SECONDS * pages:
                    raise RecognitionError(N_("homr did not finish: it took too long"))
        except BaseException:  # whatever ends the following of it: no worker is left running
            _end(process)
            raise
    return process.returncode, _heard(progress, watch)


def _start(
    command: list[str], output: BinaryIO, extra: dict[str, str] | None = None
) -> subprocess.Popen[bytes]:
    """Start a worker, its printing going to ``output``, with ``extra`` added to its environment.

    Raises:
        RuntimeError: If it cannot be started.
    """
    environment = None if getattr(sys, "frozen", False) else _environment()
    if extra:
        environment = {**(environment or os.environ), **extra}
    try:
        return subprocess.Popen(
            command,
            stdin=subprocess.DEVNULL,
            stdout=output,
            stderr=subprocess.STDOUT,
            env=environment,
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
            start_new_session=sys.platform != "win32",  # so it can be ended with its child
        )
    except OSError as error:
        raise RecognitionError(N_("homr did not start: {error}"), error=str(error)) from error


def _run_shared(
    models: Path, output: Path, pictures: list[Path], workers: int, watch: Watch
) -> tuple[int, list[str]]:
    """Read the pages with several workers at once, then join what they wrote.

    Each worker takes the next page no other has, and tells its progress in a file of its own;
    the pages are joined, in their order, as one worker joins them. The pages a worker was at
    when it broke, for want of memory as a rule, are read once more, each by a worker of its
    own and one at a time. Returns the exit code of the join and the lines the workers said.

    Raises:
        RuntimeError: If one cannot be started, they take too long, or were asked to stop.
    """
    if watch.stopped.is_set():
        raise RecognitionError(N_("the reading was stopped"))
    folder = output.parent
    claims = Path(tempfile.mkdtemp(prefix="claims-", dir=folder))  # none of a reading before
    command = [*worker_command(), PART_SWITCH, str(models)]
    names = [str(picture) for picture in pictures]
    threads = {THREADS_VARIABLE: str(threads_each(workers))}
    progresses = [folder / f"progress{number}.txt" for number in range(workers)]
    logs = [progress.with_name(f"homr{number}.log") for number, progress in enumerate(progresses)]
    processes: list[subprocess.Popen[bytes]] = []
    with contextlib.ExitStack() as files:
        try:
            for progress, log_file in zip(progresses, logs, strict=True):
                output_file = files.enter_context(log_file.open("wb"))
                processes.append(
                    _start([*command, str(progress), str(claims), *names], output_file, threads)
                )
            _wait_for_all(processes, progresses, watch, len(pictures))
        except BaseException:
            for process in processes:
                _end(process)
            raise
    for process, log_file in zip(processes, logs, strict=True):
        if process.returncode != 0:
            _log_tail(log_file, process.returncode)
    for page in unfinished(progresses, len(pictures)):
        (claims / str(page)).unlink(missing_ok=True)
        progresses.append(folder / f"again{page}.txt")
        _run([*command, str(progresses[-1]), str(claims), *names], progresses[-1], watch, 1)
    said, _share = merged(progresses, len(pictures))
    for page in unfinished(progresses, len(pictures)):
        picture_result(names[page]).unlink(missing_ok=True)  # what there is of it is half a page
        said.append(f"failed {pictures[page].name}: its reader broke down")
    joining = folder / "join.txt"
    join = [*worker_command(), JOIN_SWITCH, str(models), str(output), *names]
    code, _joined = _run(join, joining, Watch(), 1)
    return code, said


def _wait_for_all(
    processes: list[subprocess.Popen[bytes]], progresses: list[Path], watch: Watch, pages: int
) -> None:
    """Wait for every worker to end, passing on how far they are together to ``watch``.

    Raises:
        RuntimeError: If they were asked to stop, or take too long.
    """
    began = time.monotonic()
    while any(process.poll() is None for process in processes):
        time.sleep(0.2)
        watch.reached(min(merged(progresses, pages)[1], 0.99))
        if watch.stopped.is_set():
            raise RecognitionError(N_("the reading was stopped"))
        if time.monotonic() - began > TIMEOUT_SECONDS * pages:
            raise RecognitionError(N_("homr did not finish: it took too long"))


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
    """What the worker said so far, the last share it gave passed on to ``watch``.

    The file is read while the worker writes it, so its last letter may be half there.
    """
    try:
        lines = progress.read_text(encoding="utf-8", errors="replace").splitlines()
    except OSError:
        return []
    said, share = [], None
    for line in lines:
        try:
            share = float(line)
        except ValueError:
            said.append(line)
    if share is not None:
        watch.reached(min(share, 0.99))
    return said


def _end(process: subprocess.Popen[bytes]) -> None:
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
