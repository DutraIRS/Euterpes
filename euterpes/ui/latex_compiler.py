"""Finding a LaTeX compiler for the text blocks of annotations, and fetching a small one.

A block needs a compiler. In order: the program the user named in Options, ``pdflatex`` or
``xelatex`` on the PATH, and Tectonic (a small engine) in the program's own data folder. With
none, the user may ask for Tectonic: it is downloaded from its pinned address, checked against
its SHA-256 and kept, only when asked. (Tectonic fetches the TeX packages a block uses from the
internet the first time, which the question says.)
"""

from __future__ import annotations

import shutil
import sys
import zipfile
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

from euterpes import settings
from euterpes.adapters.downloads import download
from euterpes.core.files import replacing
from euterpes.paths import ensure_dir, local_data_dir

TECTONIC_VERSION = "0.17.0"
TECTONIC_URL = (
    "https://github.com/tectonic-typesetting/tectonic/releases/download/"
    f"tectonic%40{TECTONIC_VERSION}/tectonic-{TECTONIC_VERSION}-x86_64-pc-windows-msvc.zip"
)
TECTONIC_SHA256 = "f61ce51f0b0ade1015b7de7ef368541c5424e9756ecbd0d7af97d6d48030845f"
"""The SHA-256 of the Windows zip published with the pinned Tectonic release."""
TECTONIC_MEGABYTES = 21
TOOLS_FOLDER = "Tools"
_EXECUTABLE = "tectonic.exe"


@dataclass(frozen=True, slots=True)
class Compiler:
    """A LaTeX program found: its path and whether it is Tectonic."""

    path: str
    tectonic: bool

    def command(self, source: str) -> list[str]:
        """The command that compiles ``source`` (a file in the current folder) to a PDF."""
        if self.tectonic:
            return [self.path, "-X", "compile", "--untrusted", source]
        return [self.path, "-no-shell-escape", "-interaction=nonstopmode", "-halt-on-error", source]


def own_tectonic() -> Path:
    """Where the Tectonic the program fetched is kept."""
    return local_data_dir() / TOOLS_FOLDER / _EXECUTABLE


def can_offer() -> bool:
    """Whether the program can fetch a compiler: on Windows, with a checksum to check it by."""
    return sys.platform == "win32" and len(TECTONIC_SHA256) == 64


def find_compiler() -> Compiler | None:
    """The compiler to use, or None when there is none."""
    chosen = str(settings.get(settings.LATEX_PATH)).strip()
    if chosen:
        found = shutil.which(chosen)
        if found:
            return Compiler(found, Path(found).stem.lower().startswith("tectonic"))
    for name in ("pdflatex", "xelatex"):
        found = shutil.which(name)
        if found:
            return Compiler(found, False)
    own = own_tectonic()
    return Compiler(str(own), True) if own.is_file() else None


def fetch_tectonic(
    progress: Callable[[int, int], None] | None = None,
    cancelled: Callable[[], bool] = lambda: False,
) -> Path:
    """Download Tectonic and keep its program in the data folder.

    Raises:
        DownloadError: If the download fails or is not the file expected.
        OSError: If the program cannot be written.
    """
    folder = ensure_dir(local_data_dir() / TOOLS_FOLDER)
    archive = folder / "tectonic.zip"
    try:
        download(TECTONIC_URL, archive, TECTONIC_SHA256, progress, cancelled)
        with zipfile.ZipFile(archive) as bundle:
            member = next(n for n in bundle.namelist() if Path(n).name == _EXECUTABLE)
            # Whole or not at all: a program cut short by a full disk would count as there.
            with (
                bundle.open(member) as source,
                replacing(own_tectonic()) as part,
                part.open("wb") as target,
            ):
                shutil.copyfileobj(source, target)
    finally:
        archive.unlink(missing_ok=True)
    return own_tectonic()
