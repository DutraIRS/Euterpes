"""Video through ffmpeg, when the user has it installed.

ffmpeg is optional: it is never downloaded, and without it the program offers audio only.
"""

from __future__ import annotations

import contextlib
import shutil
import subprocess
import sys
import tempfile
from collections.abc import Iterable
from pathlib import Path

TIMEOUT = 600.0
"""How long ffmpeg may take to finish after the last picture, in seconds."""

MISSING = "ffmpeg is not installed"


class FfmpegEncoder:
    """The :class:`~euterpes.core.ports.VideoEncoder` port, through an installed ffmpeg."""

    def __init__(self, program: str | None = None) -> None:
        self._program = program

    def _find(self) -> str | None:
        return self._program or shutil.which("ffmpeg")

    def available(self) -> bool:
        """Whether ffmpeg can be found."""
        return self._find() is not None

    def encode(
        self, frames: Iterable[bytes], size: tuple[int, int], rate: int, sound: Path, out: Path
    ) -> None:
        """Write an MP4 of the frames (rows of RGB bytes) with the sound file.

        Raises:
            RuntimeError: If ffmpeg is missing or fails.
        """
        program = self._find()
        if program is None:
            raise RuntimeError(MISSING)
        command = [
            program, "-y", "-loglevel", "error",
            "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{size[0]}x{size[1]}",
            "-r", str(rate), "-i", "-",
            "-i", str(sound),
            "-c:v", "libx264", "-pix_fmt", "yuv420p", "-c:a", "aac", "-shortest",
            str(out),
        ]  # fmt: skip
        hidden = subprocess.CREATE_NO_WINDOW if sys.platform == "win32" else 0
        with tempfile.TemporaryFile() as errors:
            try:
                process = subprocess.Popen(
                    command,
                    stdin=subprocess.PIPE,
                    stdout=subprocess.DEVNULL,
                    stderr=errors,
                    creationflags=hidden,
                )
            except OSError as error:
                raise RuntimeError(f"ffmpeg could not be started: {error}") from error
            _feed(process, frames)
            if process.returncode != 0:
                errors.seek(0)
                said = errors.read().decode("utf-8", "replace").strip()[-400:]
                raise RuntimeError(f"ffmpeg failed: {said}")


def _feed(process: subprocess.Popen[bytes], frames: Iterable[bytes]) -> None:
    """Hand ffmpeg every picture and wait for it; stop it if the pictures cannot be made."""
    assert process.stdin is not None
    try:
        for frame in frames:
            try:
                process.stdin.write(frame)
            except OSError:  # it gave up: its exit code says why
                break
        with contextlib.suppress(OSError):
            process.stdin.close()
        process.wait(TIMEOUT)
    except BaseException:
        process.kill()
        process.wait()
        raise
