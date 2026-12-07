"""Reading a photographed or scanned page on the phone: homr in the app's own process.

The desktop runs homr in a process of its own (:mod:`euterpes.adapters.omr`). Android has no
second Python to start, so :class:`PhoneHomr` runs the same worker, :mod:`euterpes.omr_worker`,
here. Its models come with the app and are read from the folder the app put them in. On the
phone, homr's ``cv2`` and ``onnxruntime`` are the app's own stand-ins (``android/app/src/main/
python``), which hand each call to OpenCV's and ONNX Runtime's Android libraries. Nothing
leaves the phone.
"""

from __future__ import annotations

import gc
import importlib
import io
import shutil
import sys
import types
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path

from euterpes import omr_worker
from euterpes.core.ports import RecognitionError, Watch
from euterpes.core.text import N_

MODEL_PATTERNS = ("segnet_*.onnx", "encoder_*.onnx", "decoder_*.onnx")
"""The models homr reads the notes with."""

PICTURES = frozenset({".png", ".jpg", ".jpeg"})
"""The pictures a phone takes or keeps that homr reads."""

_pointed: list[Path] = []
"""The models folder homr was pointed at, once: homr reads it when its modules load."""


class PhoneHomr:
    """An ``OmrEngine`` that reads a picture with homr in this process."""

    name = "homr"

    def __init__(self, models: Path) -> None:
        self._models = models

    def available(self) -> bool:
        """Whether homr's three models are in the folder."""
        return all(any(self._models.glob(pattern)) for pattern in MODEL_PATTERNS)

    def recognise(self, page: Path, out_dir: Path, watch: Watch | None = None) -> Path:
        """Read one picture and return the MusicXML file written in ``out_dir``.

        Raises:
            RuntimeError: If the models are missing, the file is not a picture, or homr finds
                no music in it.
        """
        if not self.available():
            raise RecognitionError(N_("homr's models are missing"))
        if page.suffix.lower() not in PICTURES:
            raise RecognitionError(N_("only a picture can be read on the phone"))
        if not _pointed:
            _refusing_what_the_phone_lacks()
            omr_worker.point_homr_at(self._models)
            _pointed.append(self._models)
        out_dir.mkdir(parents=True, exist_ok=True)
        picture = out_dir / f"page{page.suffix.lower()}"
        shutil.copyfile(page, picture)  # homr writes beside the picture
        output = out_dir / "read.musicxml"
        said = io.StringIO()
        with _homr_as_it_was():
            read = omr_worker.read([str(picture)], output, said)
        if not read or not output.is_file():
            failures = [line for line in said.getvalue().splitlines() if line.startswith("failed")]
            detail = failures[-1] if failures else "no page"
            raise RecognitionError(N_("homr found no music ({detail})"), detail=detail)
        return output


class _RefusedError(OSError):
    """What homr's downloader or PDF reader raises on the phone, where neither is used."""


def _refusing_what_the_phone_lacks() -> None:
    """Stand in for the packages homr imports but the phone never runs: they refuse if called.

    homr imports ``requests`` for its model downloader and ``pypdfium2`` for PDF pages. On the
    phone the models come with the app and the page is a picture, so neither is shipped; a
    stand-in lets homr load, and refuses any download, so nothing can leave the phone. Where the
    real package is there (the desktop), it is left alone.
    """

    def refuse(*_args: object, **_kwargs: object) -> None:
        raise _RefusedError("not on the phone")

    for name in ("requests", "pypdfium2"):
        try:
            importlib.import_module(name)
        except ImportError:
            stand_in = types.ModuleType(name)
            stand_in.get = refuse  # type: ignore[attr-defined]
            stand_in.PdfDocument = refuse  # type: ignore[attr-defined]
            stand_in.exceptions = types.SimpleNamespace(RequestException=_RefusedError)  # type: ignore[attr-defined]
            sys.modules[name] = stand_in


@contextmanager
def _homr_as_it_was() -> Iterator[None]:
    """Leave homr after a reading as it was before.

    The functions the worker wraps are put back, so a second reading does not wrap twice, and
    the models homr keeps loaded are let go of: about a gigabyte, which a phone wants back (and
    which would otherwise get the app stopped in the background).
    """
    from homr import main as homr
    from homr import staff_parsing, staff_parsing_tromr
    from homr.segmentation import inference_segnet

    kept = homr.parse_staffs, homr.detect_title, staff_parsing.parse_staff_image
    try:
        yield
    finally:
        homr.parse_staffs, homr.detect_title, staff_parsing.parse_staff_image = kept
        inference_segnet._segnet_inference = None
        staff_parsing_tromr.inference = None
        gc.collect()
