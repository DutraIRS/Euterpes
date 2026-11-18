"""Run LilyPond, if the user has it, to set a score in print-quality notation.

LilyPond is optional and is never downloaded or run unless the user has installed it. It is run
without a shell, with a time limit, in a temporary folder that is always removed, in its safe
mode (``-dsafe``), and the score text goes in through a file in that folder. Nothing is written
anywhere else: the caller gets the pages as bytes and decides what to do with them.
"""

from __future__ import annotations

import contextlib
import os
import re
import shutil
import signal
import subprocess
import sys
import tempfile
from collections.abc import Iterator
from pathlib import Path

from euterpes.core.engraved import (
    MAX_OUTPUT_CHARS,
    MAX_PAGE_BYTES,
    MAX_PAGES,
    EngravingError,
    parse_problems,
)

EXECUTABLE = "lilypond.exe" if os.name == "nt" else "lilypond"
"""The name of the program, as found in a folder."""

SOURCE_NAME = "score.ly"
"""What the score is called for LilyPond, so its messages point at a name the user can place."""

FORMS = ("pdf", "svg", "png")
PNG_DPI = 144
ENVIRONMENT_VARIABLE = "EUTERPES_LILYPOND_PATH"
"""A place to look when the options hold none; for scripts and tests."""

_INSTALL_PATTERNS = (
    "LilyPond*/bin/" + EXECUTABLE,
    "LilyPond*/*/bin/" + EXECUTABLE,
    "LilyPond*/usr/bin/" + EXECUTABLE,
)
_FOLDER_PATTERNS = (EXECUTABLE, "bin/" + EXECUTABLE, "usr/bin/" + EXECUTABLE)


def _version(path: Path) -> tuple[int, ...]:
    return tuple(int(part) for part in re.findall(r"\d+", str(path)))


def _in_folder(folder: Path) -> Path | None:
    for pattern in _FOLDER_PATTERNS:
        if (folder / pattern).is_file():
            return folder / pattern
    return None


def _installed() -> Iterator[Path]:
    """The newest LilyPond in each of the usual Windows install places."""
    for name, tail in (
        ("ProgramFiles", ""),
        ("ProgramW6432", ""),
        ("ProgramFiles(x86)", ""),
        ("LOCALAPPDATA", "Programs"),
    ):
        root = os.environ.get(name)
        if not root:
            continue
        place = Path(root) / tail
        found = {p for pattern in _INSTALL_PATTERNS for p in place.glob(pattern) if p.is_file()}
        if found:
            yield max(found, key=_version)


def find_lilypond(override: str = "") -> Path | None:
    """Look for LilyPond: the chosen file or folder first, then PATH, then the usual places.

    A chosen folder may hold the program itself, or a ``bin`` folder that does.
    """
    chosen = override.strip() or os.environ.get(ENVIRONMENT_VARIABLE, "").strip()
    if chosen:
        path = Path(chosen).expanduser()
        if path.is_file():
            return path
        if path.is_dir() and (inside := _in_folder(path)):
            return inside
        if override.strip():
            return None  # the user pointed somewhere: do not quietly use another program
    on_path = shutil.which("lilypond")
    if on_path:
        return Path(on_path)
    return next(_installed(), None)


def _kill(process: subprocess.Popen[bytes]) -> None:
    """Stop LilyPond and whatever it started (Ghostscript), so nothing keeps running."""
    if sys.platform == "win32":
        with contextlib.suppress(OSError, subprocess.SubprocessError):
            subprocess.run(
                ["taskkill", "/PID", str(process.pid), "/T", "/F"],
                capture_output=True,
                timeout=15,
                check=False,
            )
    else:
        with contextlib.suppress(OSError):
            os.killpg(process.pid, signal.SIGKILL)
    process.kill()


def _page_order(path: Path) -> tuple[int, str]:
    numbers = re.findall(r"\d+", path.stem)
    return (int(numbers[-1]) if numbers else 0, path.name)


class LilyPondAdapter:
    """Find LilyPond and run it in temporary folders. Implements the ``Engraver`` port."""

    def __init__(self, override: str = "", timeout: float = 120.0) -> None:
        self._override = override
        self._timeout = timeout
        self._found = find_lilypond(override)

    @property
    def executable(self) -> Path | None:
        """The program found, if any."""
        return self._found

    def configure(self, override: str) -> Path | None:
        """Use a chosen file or folder (empty for none) and look again."""
        self._override = override
        return self.find_again()

    def find_again(self) -> Path | None:
        """Look for the program again, after the user installed it or moved it."""
        self._found = find_lilypond(self._override)
        return self._found

    def available(self) -> bool:
        """Whether LilyPond is installed where it was found."""
        return self._found is not None and self._found.is_file()

    def engrave(self, text: str, form: str, links: bool = False) -> tuple[bytes, ...]:
        """Set the score text as ``pdf`` (one file), or ``svg`` or ``png`` (one per page).

        Raises:
            EngravingError: If LilyPond is missing, runs over its time limit, fails, or makes
                no output or output that is too large.
        """
        if form not in FORMS:
            raise ValueError(f"cannot engrave as {form}")
        if self._found is None or not self._found.is_file():
            raise EngravingError(
                "LilyPond was not found. Choose where it is in Options, or install it."
            )
        with tempfile.TemporaryDirectory(
            prefix="euterpes-lilypond-", ignore_cleanup_errors=True
        ) as temporary:
            folder = Path(temporary)
            source = folder / SOURCE_NAME
            source.write_text(text.replace("\r\n", "\n"), encoding="utf-8", newline="\n")
            output = self._run(self._found, source, form, links)
            return self._collect(folder, form, output)

    def _run(self, program: Path, source: Path, form: str, links: bool) -> str:
        """Run LilyPond on a file and return what it said, failing with it on a bad exit."""
        command = [
            str(program),
            "-dsafe",
            "-dpoint-and-click" if links else "-dno-point-and-click",
            f"--format={form}",
        ]
        if form == "png":
            command.append(f"-dresolution={PNG_DPI}")
        command += ["--output", str(source.with_name("engraved")), str(source)]
        extra: dict[str, object] = {}
        if sys.platform == "win32":
            extra["creationflags"] = subprocess.CREATE_NO_WINDOW
        else:
            extra["start_new_session"] = True
        try:
            process = subprocess.Popen(
                command,
                cwd=source.parent,
                stdin=subprocess.DEVNULL,
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                **extra,  # type: ignore[arg-type]
            )
        except OSError as error:
            raise EngravingError(f"LilyPond could not be started: {error}") from error
        try:
            raw, _ = process.communicate(timeout=self._timeout)
        except subprocess.TimeoutExpired:
            _kill(process)
            process.communicate()
            raise EngravingError(
                f"LilyPond took longer than {self._timeout:g} seconds and was stopped."
            ) from None
        output = self._clean(raw.decode("utf-8", errors="replace"), source.parent)
        if process.returncode:
            raise EngravingError(
                output or f"LilyPond stopped with status {process.returncode}.",
                parse_problems(output, SOURCE_NAME),
                output,
            )
        return output

    @staticmethod
    def _clean(output: str, folder: Path) -> str:
        """The words of LilyPond without our temporary folder in them, and not too many."""
        for form in (str(folder), folder.as_posix()):
            output = output.replace(form + os.sep, "").replace(form + "/", "")
        output = output.strip()
        if len(output) > MAX_OUTPUT_CHARS:
            output = output[:MAX_OUTPUT_CHARS] + "\n…"
        return output

    @staticmethod
    def _collect(folder: Path, form: str, output: str) -> tuple[bytes, ...]:
        """Read the pages LilyPond wrote, within limits."""
        files = sorted(folder.glob(f"engraved*.{form}"), key=_page_order)
        if not files:
            raise EngravingError(f"LilyPond made no {form.upper()} output.\n{output}".strip())
        if len(files) > MAX_PAGES:
            raise EngravingError(f"LilyPond made {len(files)} pages, more than {MAX_PAGES}.")
        for file in files:
            if file.stat().st_size > MAX_PAGE_BYTES:
                raise EngravingError(
                    f"A page made by LilyPond is larger than {MAX_PAGE_BYTES} bytes."
                )
        return tuple(file.read_bytes() for file in files)
