"""Fetch what Euterpes' packages carry beside the program, into ``engines/``.

The three models homr reads printed music with, and the three RapidOCR reads a page's words
with (``engines/homr``). Each file is one fixed version, refused unless its SHA-256 matches.
The packaging scripts run this before they build; run it once to import scans from the source
tree.

    python tools/fetch_engines.py

homr itself, the Python package that runs the models, comes with the program's other
dependencies (``requirements.txt``).
"""

from __future__ import annotations

import hashlib
import shutil
import sys
import urllib.request
import zipfile
from dataclasses import dataclass
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ENGINES = ROOT / "engines"
DOWNLOADS = ROOT / ".downloads"
"""Kept apart from ``build``, which the packaging scripts empty."""

HOMR = "0.7.1"
"""The version of homr the models go with, which ``requirements.txt`` pins."""

_MODELS = "https://github.com/liebharc/homr/releases/download/onnx_checkpoints/"
_TRANSFORMER = "pytorch_model_509-2293bba14bfea47d9d28411339362af15fce4c31"

RAPIDOCR = "3.10.0"
"""The version of RapidOCR the word models go with: the one homr's requirements bring."""

_OCR = f"https://www.modelscope.cn/models/RapidAI/RapidOCR/resolve/v{RAPIDOCR}/onnx/"


@dataclass(frozen=True)
class Fetched:
    """A file to download: its name here, where it is, and its SHA-256."""

    name: str
    url: str
    sha256: str


MODELS = (
    Fetched(
        "segnet_308-3296ccd40960f90ca6ab9c035cca945675d30a0f.zip",
        _MODELS + "segnet_308-3296ccd40960f90ca6ab9c035cca945675d30a0f.zip",
        "1d4277354a8397a6830ef1279232e6d989c2d254b7451525e53ff3d3754b1f70",
    ),
    Fetched(
        f"encoder_{_TRANSFORMER}.zip",
        _MODELS + f"encoder_{_TRANSFORMER}.zip",
        "d1c89a93a83a85a7a6980da624b60eb58c18ad453e7d72714b87d1265ea17d5b",
    ),
    Fetched(
        f"decoder_{_TRANSFORMER}.zip",
        _MODELS + f"decoder_{_TRANSFORMER}.zip",
        "3875da31b68c8f4a8a0c875760a6476bf96a7b5bc25d3c020a05610c709dcf64",
    ),
)
"""What finds the staves and symbols on a page, and the two halves of what reads each staff:
about 157 MB unpacked."""

OCR_MODELS = (
    Fetched(
        "PP-OCRv6_det_small.onnx",
        _OCR + "PP-OCRv6/det/PP-OCRv6_det_small.onnx",
        "090f04abcd9d9a7498bc4ebf677e4cb9bdce1fe4197ddb7e529f1ef44e1ff94f",
    ),
    Fetched(
        "PP-OCRv6_rec_small.onnx",
        _OCR + "PP-OCRv6/rec/PP-OCRv6_rec_small.onnx",
        "6f327246b50388f3c176ae304bd95767ea6dc0c9ae92153ef8cbe210b3c14884",
    ),
    Fetched(
        "ch_ppocr_mobile_v2.0_cls_mobile.onnx",
        _OCR + "PP-OCRv4/cls/ch_ppocr_mobile_v2.0_cls_mobile.onnx",
        "e47acedf663230f8863ff1ab0e64dd2d82b838fceb5957146dab185a89d6215c",
    ),
)
"""What finds the lines of words on a page, reads them, and tells which way up they are, as
they come, no archive: about 32 MB."""

LICENCE = Fetched(
    "homr-LICENSE.txt",
    f"https://raw.githubusercontent.com/liebharc/homr/v{HOMR}/LICENSE",
    "a6de0dc64ada3b5141517c0167b109dfc2adb3d1d8b27ff1745f337331b2a5f4",
)

OCR_LICENCE = Fetched(
    "rapidocr-LICENSE.txt",
    f"https://raw.githubusercontent.com/RapidAI/RapidOCR/v{RAPIDOCR}/LICENSE",
    "3e0af25fdd06aa9586ae97adb00ea927ebe5a3805ac77d2d3a81ce5f55693333",
)

SOURCE_NOTE = f"""The models of homr {HOMR}, unmodified, as its authors release them.
homr is free software under the GNU Affero General Public License, version 3 (LICENSE.txt).

Its source code: https://github.com/liebharc/homr/tree/v{HOMR}
The models: {_MODELS}

The three PP-OCR models, unmodified, that read the words of a page (OCR-LICENSE.txt, Apache
License 2.0), as RapidOCR {RAPIDOCR} releases them.
Their source: https://github.com/RapidAI/RapidOCR/tree/v{RAPIDOCR}
The models: {_OCR}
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


def unpack(archive: Path, folder: Path) -> None:
    """Take the one model out of its archive into ``folder``."""
    with zipfile.ZipFile(archive) as models:
        names = [name for name in models.namelist() if name.endswith(".onnx")]
        if len(names) != 1:
            raise SystemExit(f"{archive.name} does not hold one model")
        with models.open(names[0]) as source, (folder / Path(names[0]).name).open("wb") as out:
            shutil.copyfileobj(source, out)


def main() -> int:
    """Put the engines in place; what is there in the right version is left alone."""
    homr = ENGINES / "homr"
    stamp = homr / "SOURCE.txt"
    if not stamp.exists() or stamp.read_text(encoding="utf-8") != SOURCE_NOTE:
        shutil.rmtree(homr, ignore_errors=True)
        homr.mkdir(parents=True)
        for wanted in MODELS:
            unpack(fetch(wanted), homr)
        shutil.copy2(fetch(LICENCE), homr / "LICENSE.txt")
        for wanted in OCR_MODELS:
            shutil.copy2(fetch(wanted), homr / wanted.name)
        shutil.copy2(fetch(OCR_LICENCE), homr / "OCR-LICENSE.txt")
        stamp.write_text(SOURCE_NOTE, encoding="utf-8")
    for old in ("audiveris", "tessdata"):  # what came before homr
        shutil.rmtree(ENGINES / old, ignore_errors=True)
    print(f"Ready in {ENGINES}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
