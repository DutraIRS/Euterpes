"""Fetch what Euterpes' packages carry beside the program, into ``engines/``.

Audiveris, which reads printed music, and the data it reads words with. Each file is one fixed
version, refused unless its SHA-256 matches. The packaging scripts run this before they build;
run it once to import scans from the source tree.

    python tools/fetch_engines.py

Audiveris is unpacked, never installed. On Windows this uses ``msiexec /a``, on Linux
``dpkg-deb -x``.
"""

from __future__ import annotations

import hashlib
import shutil
import subprocess
import sys
import tempfile
import urllib.request
from dataclasses import dataclass
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ENGINES = ROOT / "engines"
DOWNLOADS = ROOT / ".downloads"
"""Kept apart from ``build``, which the packaging scripts empty."""

AUDIVERIS = "5.7.1"
"""The version tried with Euterpes. 5.11.0 crashes on a page of Beethoven's Fifth that this
one reads."""

_RELEASE = f"https://github.com/Audiveris/audiveris/releases/download/{AUDIVERIS}/"


@dataclass(frozen=True)
class Fetched:
    """A file to download: its name here, where it is, and its SHA-256."""

    name: str
    url: str
    sha256: str


WINDOWS = Fetched(
    f"Audiveris-{AUDIVERIS}.msi",
    _RELEASE + f"Audiveris-{AUDIVERIS}-windowsConsole-x86_64.msi",
    "91f87a038dd5b5a6ef1f7414276735af618d761e2f70e0ad37073d6e3d815fc0",
)
LINUX = Fetched(
    f"Audiveris-{AUDIVERIS}.deb",
    _RELEASE + f"Audiveris-{AUDIVERIS}-ubuntu22.04-x86_64.deb",  # the older libc runs on more
    "4c9175054beb063b6f081a6b6c7f390eca10a7b6b55b70fdf6d07921ebae1cbf",
)
LICENCE = Fetched(
    "audiveris-LICENSE.txt",
    f"https://raw.githubusercontent.com/Audiveris/audiveris/{AUDIVERIS}/LICENSE",
    "76a97c878c9c7a8321bb395c2b44d3fe2f8d81314d219b20138ed0e2dddd5182",
)
WORDS = Fetched(
    "eng.traineddata",  # with both of Tesseract's engines, as Audiveris needs
    "https://github.com/tesseract-ocr/tessdata/raw/4.1.0/eng.traineddata",
    "daa0c97d651c19fba3b25e81317cd697e9908c8208090c94c3905381c23fc047",
)
WORDS_LICENCE = Fetched(
    "tessdata-LICENSE.txt",
    "https://raw.githubusercontent.com/tesseract-ocr/tessdata/4.1.0/LICENSE",
    "cfc7749b96f63bd31c3c42b5c471bf756814053e847c10f3eb003417bc523d30",
)

SOURCE_NOTE = f"""Audiveris {AUDIVERIS}, unmodified, as its authors release it.
It is free software under the GNU Affero General Public License, version 3 (LICENSE.txt).
Euterpes runs it as a separate program.

Its source code: https://github.com/Audiveris/audiveris/tree/{AUDIVERIS}
"""


def digest(path: Path) -> str:
    """The SHA-256 of a file."""
    with path.open("rb") as source:
        return hashlib.file_digest(source, "sha256").hexdigest()


def fetch(wanted: Fetched, folder: Path = DOWNLOADS) -> Path:
    """The file in ``folder``, downloaded unless it is there already.

    Raises:
        SystemExit: If what was downloaded is not the file expected.
    """
    target = folder / wanted.name
    if target.exists() and digest(target) == wanted.sha256:
        return target
    folder.mkdir(parents=True, exist_ok=True)
    print(f"Downloading {wanted.url}")
    part = target.with_suffix(target.suffix + ".part")
    with urllib.request.urlopen(wanted.url, timeout=60) as response, part.open("wb") as out:
        shutil.copyfileobj(response, out)
    if digest(part) != wanted.sha256:
        part.unlink()
        raise SystemExit(f"{wanted.url} is not the file expected: its SHA-256 differs")
    part.replace(target)
    return target


def unpack(package: Path, target: Path) -> None:
    """Take the program folder out of Audiveris' installer, installing nothing."""
    with tempfile.TemporaryDirectory(prefix="euterpes-engines-") as scratch:
        out = Path(scratch) / "out"
        if sys.platform == "win32":
            command = ["msiexec", "/a", str(package), "/qn", f"TARGETDIR={out}"]
            program = out / "Audiveris"
        else:
            command = ["dpkg-deb", "-x", str(package), str(out)]
            program = out / "opt" / "audiveris"
        subprocess.run(command, check=True)
        if not program.is_dir():
            raise SystemExit(f"{package.name} did not unpack to {program.name}")
        shutil.rmtree(target, ignore_errors=True)
        shutil.copytree(program, target, symlinks=True)


def main() -> int:
    """Put the engines in place; what is there in the right version is left alone."""
    if sys.platform not in ("win32", "linux"):
        raise SystemExit("Euterpes ships its engines on Windows and Linux")
    audiveris = ENGINES / "audiveris"
    stamp = audiveris / "SOURCE.txt"
    if not stamp.exists() or stamp.read_text(encoding="utf-8") != SOURCE_NOTE:
        unpack(fetch(WINDOWS if sys.platform == "win32" else LINUX), audiveris)
        shutil.copy2(fetch(LICENCE), audiveris / "LICENSE.txt")
        stamp.write_text(SOURCE_NOTE, encoding="utf-8")
    words = ENGINES / "tessdata"
    words.mkdir(parents=True, exist_ok=True)
    shutil.copy2(fetch(WORDS), words / "eng.traineddata")
    shutil.copy2(fetch(WORDS_LICENCE), words / "LICENSE.txt")
    print(f"Ready in {ENGINES}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
