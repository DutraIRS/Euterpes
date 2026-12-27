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
import re
import shutil
import sys
import types
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path
from typing import Protocol

from euterpes import omr_worker
from euterpes.core.ports import RecognitionError, Watch
from euterpes.core.text import N_

PICTURES = frozenset({".png", ".jpg", ".jpeg"})
"""The pictures a phone takes or keeps that homr reads."""

_SHARE = re.compile(r"page (\d+) ([\d.]+)")
"""How the worker's line begins that says how many of a page's staves, numbered from 0, are read."""

_STAVES = 0.8
"""How much of a page's reading its staves are: its words, hairpins and other signs follow."""

_pointed: list[Path] = []
"""The models folder homr was pointed at, once: homr reads it when its modules load."""


class Follower(Protocol):
    """The window that waits for a reading (``Scan.kt``)."""

    def reached(self, share: float) -> bool:
        """Told how much is read, from 0 to 1, after each staff; answers whether to go on."""
        ...


def followed_by(follower: Follower) -> Watch:
    """A watch that tells ``follower`` how far the reading is, and stops it when it says so.

    The phone has no process of homr's own to end: the reading asks after each staff it reads
    and gives up, its models let go of, so the next one does not wait for it to finish unseen.
    """

    def told(share: float) -> None:
        if not follower.reached(share):
            watch.stop()

    watch = Watch(told)
    return watch


class _Said(io.StringIO):
    """What the worker says as it reads, with the share of all the pages told on as it comes."""

    def __init__(self, pages: int, watch: Watch) -> None:
        super().__init__()
        self._pages = pages
        self._watch = watch

    def write(self, said: str) -> int:
        if found := _SHARE.match(said):
            self.reached(int(found[1]) + _STAVES * float(found[2]))
        return super().write(said)

    def reached(self, pages: float) -> None:
        """Tell on that this many pages, and what part of one, are read."""
        self._watch.reached(pages / self._pages)


class PhoneHomr:
    """An ``OmrEngine`` that reads a picture, or a PDF's pages, with homr in this process.

    The phone's Python has no reader of PDF files: Android draws their pages (``Scan.kt``).
    """

    name = "homr"

    def __init__(self, models: Path, drawn: Path | None = None) -> None:
        """Use the models of a folder.

        Args:
            models: The folder of homr's models.
            drawn: The folder with a PNG picture of each page of the PDF to read, whose names
                follow the order of the pages.
        """
        self._models = models
        self._drawn = drawn

    def available(self) -> bool:
        """Whether homr's models are in the folder."""
        return omr_worker.has_models(self._models)

    def recognise(self, page: Path, out_dir: Path, watch: Watch | None = None) -> Path:
        """Read a picture, or a PDF's pages, and return the MusicXML file written in ``out_dir``.

        Raises:
            RuntimeError: If the models are missing, the file is neither a picture nor a PDF whose
                pages were drawn, homr finds no music in it, or ``watch`` stopped the reading.
        """
        if not self.available():
            raise RecognitionError(N_("homr's models are missing"))
        watch = watch or Watch()
        omr_worker.sweep_stale(keep=out_dir)
        out_dir.mkdir(parents=True, exist_ok=True)
        pictures = self._pictures(page, out_dir)
        if not _pointed:
            _refusing_what_the_phone_lacks()
            omr_worker.point_homr_at(self._models)
            _pointed.append(self._models)
        output = out_dir / "read.musicxml"
        said = _Said(len(pictures), watch)
        paths = [str(picture) for picture in pictures]
        said.reached(0)  # called off while the models were copied, it stops here
        try:
            for number in range(len(paths)):
                with _homr_as_it_was(self._models):  # each page finds the phone's memory free
                    omr_worker.read_pages(paths, [number], said, watch.stopped.is_set, by_page=True)
                said.reached(number + 1)
        except omr_worker.StoppedError as error:
            raise RecognitionError(N_("the reading was stopped")) from error
        lines = said.getvalue().splitlines()
        results = [omr_worker.picture_result(path) for path in paths]
        unread = [number for number, result in enumerate(results, 1) if not result.is_file()]
        if not omr_worker.join_pages(paths, output):
            raise omr_worker.found_no_music(lines, "no page")
        watch.unread += unread
        watch.left_out += omr_worker.left_out_of(lines, [picture.name for picture in pictures])
        return output

    def _pictures(self, page: Path, out_dir: Path) -> list[Path]:
        """The pictures of the pages to read, where homr may write beside them."""
        kind = page.suffix.lower()
        if kind in PICTURES:
            copy = out_dir / f"page{kind}"
            shutil.copyfile(page, copy)
            return [copy]
        if kind != ".pdf":
            raise RecognitionError(N_("only a picture can be read on the phone"))
        pictures = sorted(self._drawn.glob("*.png")) if self._drawn is not None else []
        if not pictures:
            raise RecognitionError(N_("{name} could not be drawn as a picture"), name=page.name)
        return pictures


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

    The worker puts back the functions it wraps itself (:func:`euterpes.omr_worker.read`);
    here the models homr keeps loaded are let go of: about a gigabyte, which a phone wants back
    (and which would otherwise get the app stopped in the background). The reader of words,
    built from ``models`` for the page, is let go of too: kept, it held some 550 MB after each
    page, and a second page outgrew a phone of 2.5 GB.
    """
    from homr import number_recognition, staff_parsing_tromr, staff_relations
    from homr.segmentation import inference_segnet

    if omr_worker._words is None:
        omr_worker._words = omr_worker._words_reader(models)
    try:
        yield
    finally:
        inference_segnet._segnet_inference = None
        staff_parsing_tromr.inference = None
        number_recognition._reader = None
        staff_relations._models.clear()
        omr_worker._words = None
        gc.collect()
