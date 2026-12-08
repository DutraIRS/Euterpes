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
import threading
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

_stop = threading.Event()
"""Set by :func:`stop_scan` to stop the page being read; cleared as each reading begins."""


def stop_scan() -> None:
    """Stop the page being read, from another thread than the one reading it.

    The phone has no process of homr's own to end: the reading looks after each staff it reads
    and gives up, its models let go of. A new scan waits on the same thread (``Python.kt``), so
    it no longer waits for the cancelled page to finish unseen.
    """
    _stop.set()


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
            RuntimeError: If the models are missing, the file is not a picture, homr finds
                no music in it, or the reading was stopped (:func:`stop_scan`, ``watch``).
        """
        if not self.available():
            raise RecognitionError(N_("homr's models are missing"))
        if page.suffix.lower() not in PICTURES:
            raise RecognitionError(N_("only a picture can be read on the phone"))
        _stop.clear()  # a stop asked for when nothing was being read is not this reading's
        if not _pointed:
            _refusing_what_the_phone_lacks()
            omr_worker.point_homr_at(self._models)
            _pointed.append(self._models)
        omr_worker.sweep_stale(keep=out_dir)
        out_dir.mkdir(parents=True, exist_ok=True)
        picture = out_dir / f"page{page.suffix.lower()}"
        shutil.copyfile(page, picture)  # homr writes beside the picture
        output = out_dir / "read.musicxml"
        said = io.StringIO()
        asked = watch.stopped if watch is not None else None

        def stopped() -> bool:
            return _stop.is_set() or (asked is not None and asked.is_set())

        try:
            with _homr_as_it_was(self._models):
                read = omr_worker.read([str(picture)], output, said, stopped)
        except omr_worker.StoppedError as error:
            raise RecognitionError(N_("the reading was stopped")) from error
        if not read or not output.is_file():
            failures = [line for line in said.getvalue().splitlines() if line.startswith("failed")]
            detail = failures[-1] if failures else "no page"
            raise RecognitionError(N_("homr found no music ({detail})"), detail=detail)
        return output


class _RefusedError(OSError):
    """What homr's downloader or PDF reader raises on the phone, where neither is used."""


def _refusing_what_the_phone_lacks() -> None:
    """Stand in for the packages homr imports but the phone never runs: they refuse if called.

    homr and RapidOCR (its reader of words) import ``requests`` for their model downloaders,
    ``tqdm`` for a download's progress bar and ``pypdfium2`` for PDF pages. On the phone the
    models come with the app and the page is a picture, so none is shipped; a stand-in lets them
    load, and refuses any download, so nothing can leave the phone. Where the real package is
    there (the desktop), it is left alone.
    """

    def refuse(*_args: object, **_kwargs: object) -> None:
        raise _RefusedError("not on the phone")

    class Response:
        """Named in RapidOCR's annotations; never made."""

    for name in ("requests", "tqdm", "pypdfium2"):
        try:
            importlib.import_module(name)
        except ImportError:
            stand_in = types.ModuleType(name)
            stand_in.get = refuse  # type: ignore[attr-defined]
            stand_in.tqdm = refuse  # type: ignore[attr-defined]
            stand_in.PdfDocument = refuse  # type: ignore[attr-defined]
            stand_in.Response = Response  # type: ignore[attr-defined]
            stand_in.RequestException = _RefusedError  # type: ignore[attr-defined]
            stand_in.exceptions = types.SimpleNamespace(RequestException=_RefusedError)  # type: ignore[attr-defined]
            sys.modules[name] = stand_in


@contextmanager
def _homr_as_it_was(models: Path) -> Iterator[None]:
    """Leave homr after a reading as it was before.

    The functions the worker wraps are put back, so a second reading does not wrap twice, and
    the models homr keeps loaded are let go of: about a gigabyte, which a phone wants back (and
    which would otherwise get the app stopped in the background). The reader of words, built
    from ``models`` for the page, is let go of too: kept, it held some 550 MB after each page,
    and a second page outgrew a phone of 2.5 GB.
    """
    from homr import main as homr
    from homr import staff_parsing, staff_parsing_tromr
    from homr.segmentation import inference_segnet

    if omr_worker._words is None:
        omr_worker._words = omr_worker._words_reader(models)
    kept = homr.parse_staffs, homr.detect_title, staff_parsing.parse_staff_image
    try:
        yield
    finally:
        homr.parse_staffs, homr.detect_title, staff_parsing.parse_staff_image = kept
        inference_segnet._segnet_inference = None
        staff_parsing_tromr.inference = None
        omr_worker._words = None
        gc.collect()
