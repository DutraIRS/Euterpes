"""Audiveris, the free engine that reads printed music, run as a program on this computer.

Audiveris is not part of Euterpes: it is a separate program, under its own licence, that the
user may install. Euterpes looks for it, runs it on one page at a time without a shell, and
reads the MusicXML it writes. Nothing leaves the computer.
"""

from __future__ import annotations

import os
import shutil
import subprocess
from pathlib import Path

TIMEOUT_SECONDS = 600
"""How long one page may take before it is given up."""


def _candidates() -> list[Path]:
    """The places Audiveris is usually installed, besides the PATH."""
    roots = [os.environ.get(name) for name in ("ProgramFiles", "ProgramFiles(x86)", "LOCALAPPDATA")]
    found = []
    for root in filter(None, roots):
        for relative in ("Audiveris/Audiveris.exe", "Audiveris/bin/Audiveris.bat"):
            found.append(Path(root) / relative)
    found += [Path("/opt/audiveris/bin/Audiveris"), Path("/usr/bin/audiveris")]
    return found


SWITCHES = ("smallHeads", "smallBeams")
"""What Audiveris reads only when asked; without these, grace notes come out wrong."""


class AudiverisEngine:
    """An ``OmrEngine`` that runs Audiveris in batch mode."""

    name = "Audiveris"

    def __init__(self, executable: Path | None = None) -> None:
        self._executable = executable

    def find(self) -> Path | None:
        """The Audiveris program, or None when it is not installed."""
        if self._executable is not None:
            return self._executable if self._executable.exists() else None
        for name in ("audiveris", "Audiveris"):
            on_path = shutil.which(name)
            if on_path:
                return Path(on_path)
        return next((path for path in _candidates() if path.exists()), None)

    def available(self) -> bool:
        """Whether Audiveris is installed."""
        return self.find() is not None

    def recognise(self, page: Path, out_dir: Path) -> Path:
        """Read one page and return the MusicXML file Audiveris wrote.

        Raises:
            RuntimeError: If Audiveris is missing, fails, takes too long or writes no music.
        """
        program = self.find()
        if program is None:
            raise RuntimeError("Audiveris is not installed")
        command = [str(program), "-batch"]
        for name in SWITCHES:
            command += ["-constant", f"org.audiveris.omr.sheet.ProcessingSwitches.{name}=true"]
        command += ["-export", "-output", str(out_dir), "--", str(page)]
        try:
            finished = subprocess.run(
                command, capture_output=True, timeout=TIMEOUT_SECONDS, check=False
            )
        except (OSError, subprocess.TimeoutExpired) as error:
            raise RuntimeError(f"Audiveris did not finish: {error}") from error
        written = sorted(out_dir.rglob("*.mxl")) + sorted(out_dir.rglob("*.musicxml"))
        if not written:
            detail = finished.stderr.decode(errors="replace").strip().splitlines()[-1:] or [""]
            raise RuntimeError(f"Audiveris found no music ({finished.returncode}) {detail[0]}")
        return written[0]
