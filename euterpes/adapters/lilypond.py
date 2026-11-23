"""Run LilyPond, if the user has it, to set a score in print-quality notation.

LilyPond is optional and is never downloaded or run unless the user has installed it. It is run
without a shell, with a time limit, in a temporary folder that is always removed, and the score
text goes in through a file in that folder. Nothing is written anywhere else: the caller gets
the pages as bytes and decides what to do with them.

LilyPond's safe mode (``-dsafe``) is asked for only from versions that still have it: 2.23.12
removed it, and later versions stop with an error when asked. The interface asks before it
engraves a score that holds Scheme or reads other files (:func:`euterpes.core.engraved.runs_code`).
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
from collections.abc import Iterator, Sequence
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
    "lilypond-*/bin/" + EXECUTABLE,  # the official Linux download (Linux names are case-sensitive)
)
_FOLDER_PATTERNS = (EXECUTABLE, "bin/" + EXECUTABLE, "usr/bin/" + EXECUTABLE)

SAFE_MODE_REMOVED = (2, 23, 12)
"""The version that dropped LilyPond's safe mode; from it on, ``-dsafe`` is a fatal error."""


def _version(path: Path) -> tuple[int, ...]:
    return tuple(int(part) for part in re.findall(r"\d+", str(path)))


def _no_window() -> dict[str, object]:
    """On Windows, run a console program without flashing a console window."""
    return {"creationflags": subprocess.CREATE_NO_WINDOW} if sys.platform == "win32" else {}


def reported_version(program: Path) -> tuple[int, ...] | None:
    """The version LilyPond reports for itself, such as ``(2, 26, 0)``; None if it says none."""
    try:
        done = subprocess.run(
            [str(program), "--version"],
            stdin=subprocess.DEVNULL,
            capture_output=True,
            timeout=60,
            check=False,
            **_no_window(),  # type: ignore[arg-type]
        )
    except (OSError, subprocess.SubprocessError):
        return None
    said = (done.stdout + done.stderr).decode("utf-8", errors="replace")
    found = re.search(r"GNU LilyPond (\d+)\.(\d+)\.(\d+)", said)
    return tuple(int(part) for part in found.groups()) if found else None


def _in_folder(folder: Path) -> Path | None:
    for pattern in _FOLDER_PATTERNS:
        if (folder / pattern).is_file():
            return folder / pattern
    return None


def _install_places() -> list[Path]:
    """The folders LilyPond is usually installed in, on this system."""
    if sys.platform != "win32":
        return [Path.home(), Path.home() / ".local", Path("/opt")]
    roots = [
        os.environ.get(name, "") for name in ("ProgramFiles", "ProgramW6432", "ProgramFiles(x86)")
    ]
    local = os.environ.get("LOCALAPPDATA")
    return [Path(root) for root in roots if root] + ([Path(local) / "Programs"] if local else [])


def _installed() -> Iterator[Path]:
    """The newest LilyPond in each of the usual install places."""
    for place in _install_places():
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
        self._safe_mode: dict[Path, bool] = {}

    def has_safe_mode(self, program: Path) -> bool:
        """Whether this LilyPond still has its safe mode: only versions before 2.23.12 do.

        Asked of the program once. A program that does not say its version is taken to be a
        recent one, as Euterpes asks for LilyPond 2.24 or later.
        """
        if program not in self._safe_mode:
            version = reported_version(program)
            self._safe_mode[program] = version is not None and version < SAFE_MODE_REMOVED
        return self._safe_mode[program]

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

    def engrave(
        self, text: str, form: str, links: bool = False, folders: Sequence[Path] = ()
    ) -> tuple[bytes, ...]:
        """Set the score text as ``pdf`` (one file), or ``svg`` or ``png`` (one per page).

        LilyPond runs on a copy in a temporary folder, so ``folders`` (the score's own) are
        added to its search path: a picture beside the score is found there.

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
            output = self._run(self._found, source, form, links, folders)
            return self._collect(folder, form, output)

    def _run(
        self, program: Path, source: Path, form: str, links: bool, folders: Sequence[Path] = ()
    ) -> str:
        """Run LilyPond on a file and return what it said, failing with it on a bad exit."""
        command = [str(program)]
        if self.has_safe_mode(program):
            command.append("-dsafe")
        for folder in folders:
            command += ["-I", str(folder.resolve())]  # LilyPond works from our temporary folder
        command += ["-dpoint-and-click" if links else "-dno-point-and-click", f"--format={form}"]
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
