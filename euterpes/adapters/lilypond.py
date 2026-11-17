"""Run an optional LilyPond executable and return its engraved output."""

from __future__ import annotations

import os
import re
import shutil
import subprocess
import tempfile
from pathlib import Path


class LilyPondError(RuntimeError):
    """LilyPond is missing, timed out, or rejected the source."""


class LilyPondAdapter:
    """Discover LilyPond and invoke it in isolated temporary directories."""

    def __init__(self, executable: str | Path | None = None, timeout: float = 60.0) -> None:
        self._executable = Path(executable) if executable else self._discover()
        self._timeout = timeout

    @property
    def available(self) -> bool:
        """Whether the executable is installed and discoverable."""
        return self._executable is not None and self._executable.is_file()

    @property
    def executable(self) -> Path | None:
        """The executable selected during discovery, if present."""
        return self._executable

    def render_svg(self, source: str) -> tuple[bytes, ...]:
        """Render source text into one or more SVG page payloads."""
        with tempfile.TemporaryDirectory(prefix="euterpes-lilypond-") as temporary:
            directory = Path(temporary)
            input_file = directory / "score.ly"
            prefix = directory / "engraved"
            input_file.write_text(source, encoding="utf-8")
            self._run(input_file, prefix, "svg", directory)
            pages = sorted(directory.glob("engraved*.svg"), key=_page_number)
            if not pages:
                raise LilyPondError("LilyPond produced no SVG pages.")
            return tuple(page.read_bytes() for page in pages)

    def export_pdf(self, source: str, destination: str) -> None:
        """Render source text as a PDF at the destination path."""
        target = Path(destination)
        target.parent.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(prefix="euterpes-lilypond-") as temporary:
            directory = Path(temporary)
            input_file = directory / "score.ly"
            prefix = directory / "engraved"
            input_file.write_text(source, encoding="utf-8")
            self._run(input_file, prefix, "pdf", directory)
            generated = prefix.with_suffix(".pdf")
            if not generated.is_file():
                raise LilyPondError("LilyPond produced no PDF file.")
            shutil.copyfile(generated, target)

    def _run(self, source: Path, prefix: Path, output_format: str, cwd: Path) -> None:
        """Run LilyPond and report its diagnostics on failure."""
        if not self.available:
            raise LilyPondError(
                "LilyPond was not found. Add its bin folder to PATH and restart Euterpes."
            )
        command = [
            str(self._executable),
            f"--format={output_format}",
            "--output",
            str(prefix),
            str(source),
        ]
        try:
            result = subprocess.run(
                command,
                cwd=cwd,
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
                timeout=self._timeout,
                check=False,
            )
        except subprocess.TimeoutExpired as error:
            raise LilyPondError(
                f"LilyPond exceeded the {self._timeout:g}-second time limit."
            ) from error
        if result.returncode:
            detail = (result.stderr or result.stdout).strip()
            raise LilyPondError(detail or f"LilyPond exited with status {result.returncode}.")

    @staticmethod
    def _discover() -> Path | None:
        """Find PATH, explicit setting, or the conventional per-user Windows install."""
        configured = os.environ.get("EUTERPES_LILYPOND_PATH")
        if configured:
            path = Path(configured)
            if path.is_dir():
                path /= "lilypond.exe" if os.name == "nt" else "lilypond"
            return path
        found = shutil.which("lilypond")
        if found:
            return Path(found)
        local_app_data = os.environ.get("LOCALAPPDATA")
        if local_app_data:
            root = Path(local_app_data) / "Programs" / "LilyPond"
            candidates = list(root.glob("*/bin/lilypond.exe"))
            if candidates:
                return max(
                    candidates,
                    key=lambda path: tuple(
                        int(part) for part in path.parent.parent.name.split(".") if part.isdigit()
                    ),
                )
        return None


def _page_number(path: Path) -> int:
    """Sort numbered SVG pages in their intended order."""
    match = re.search(r"-(\d+)\.svg$", path.name)
    return int(match.group(1)) if match else 1
