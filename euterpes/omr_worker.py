"""Reading printed music with homr, in a process of its own.

:mod:`euterpes.adapters.omr` runs this module beside the program, so the memory the models take
is given back when it ends and a reading can be stopped by ending the process:

    python -m euterpes.omr_worker MODELS PROGRESS OUTPUT PICTURE...

``MODELS`` is the folder of homr's three models and the three that read words
(``tools/fetch_engines.py``); ``PROGRESS`` a file
it appends what share of the work is done to, a line at a time, and why a page could not be read;
``OUTPUT`` the MusicXML file it writes, the pages that could be read joined one after the other.
The exit code is 0 when it was written, 1 when no page could be read, 2 when misused.

homr reads the notes and marks. The words of the first page's header (title, composer,
instruction) are read by RapidOCR, from the models beside homr's, which is kept from downloading
others on first use. Where those models are missing the words are left unread. Nothing leaves
the computer.
"""

from __future__ import annotations

import sys
import types
import xml.etree.ElementTree as ElementTree
from collections.abc import Callable
from concurrent.futures import Future
from pathlib import Path
from typing import Any, TextIO

from euterpes.omr_words import Header, Line, header_of, write_header

SEGMENTATION_SHARE = 0.4
"""The share of a page's time spent finding its staves, before they are read one by one."""

WORD_MODELS = (
    "PP-OCRv6_det_small.onnx",
    "PP-OCRv6_rec_small.onnx",
    "ch_ppocr_mobile_v2.0_cls_mobile.onnx",
)
"""The three models that read words: where they are on a page, what they say, which way up."""

_words: Callable[[Any], Any] | None = None
"""The reader of words, once :func:`point_homr_at` has found it a home; ``None`` without one."""


def _one(models: Path, pattern: str) -> str:
    found = sorted(models.glob(pattern))
    if not found:
        raise FileNotFoundError(f"no {pattern} in {models}")
    return str(found[0])


def _words_reader(models: Path) -> Callable[[Any], Any] | None:
    """The word reader, built from the models in ``models``; ``None`` where it cannot be."""
    found = [models / name for name in WORD_MODELS]
    if not all(path.is_file() for path in found):
        return None
    try:
        from rapidocr import RapidOCR
    except ImportError:
        return None
    detector, recogniser, direction = (str(path) for path in found)
    return RapidOCR(
        params={
            "Global.log_level": "error",
            "Det.model_path": detector,
            "Rec.model_path": recogniser,
            "Cls.model_path": direction,
        }
    )  # type: ignore[no-any-return]


def can_read_words(models: Path) -> bool:
    """Whether the word models are in ``models`` and the reader that runs them is here."""
    return _words_reader(models) is not None


def point_homr_at(models: Path) -> None:
    """Make homr use the models in ``models`` and never download any.

    homr keeps its models' paths in module globals read when its modules are imported, so this
    must run before ``homr.main`` is imported. Where the word models are missing, homr's own
    title reader, which would fetch its models on first use, is replaced by one that is never
    run.
    """
    global _words
    _words = _words_reader(models)
    if _words is None:
        reader = types.ModuleType("rapidocr")
        reader.RapidOCR = None  # type: ignore[attr-defined]
        sys.modules["rapidocr"] = reader
    segnet, encoder, decoder = (
        _one(models, pattern) for pattern in ("segnet_*.onnx", "encoder_*.onnx", "decoder_*.onnx")
    )
    import homr.segmentation.config as segmentation
    from homr.transformer import configs

    segmentation.segnet_path_onnx = segnet
    original = configs.FilePaths.__init__

    def paths(self: Any) -> None:
        original(self)
        self.encoder_path, self.decoder_path = encoder, decoder

    configs.FilePaths.__init__ = paths  # type: ignore[method-assign]
    configs.default_config = configs.Config()


def _page_header(reader: Callable[[Any], Any], image: Any, staff_top: int) -> Header:
    """What the first page says above its first staff."""
    found = reader(image[:staff_top])
    if not found or found.txts is None:
        return Header()
    lines = [
        Line(text, box[0][0], box[0][1], box[2][0], box[2][1], float(score))
        for box, text, score in zip(found.boxes, found.txts, found.scores, strict=True)
    ]
    return header_of(lines, image.shape[1], staff_top)


def _word_reader(
    state: dict[str, int], headers: dict[int, Header], progress: TextIO
) -> Callable[[Any, Any], Future[str]]:
    """A stand-in for homr's title reader that keeps the first page's header in ``headers``.

    It reads at once, not in a thread as homr's does: homr gives up the whole page when its
    title takes over a minute, and a page's words are not worth its notes.
    """

    def read_words(debug: Any, top_staff: Any) -> Future[str]:
        page, staff_top = state["page"], int(top_staff.min_y)
        if _words is not None and page == 0 and staff_top >= 30:  # later pages have no header
            try:
                headers[page] = _page_header(_words, debug.original_image, staff_top)
            except Exception as error:  # whatever the reader raises, the notes go on
                progress.write(f"words not read: {error}\n")
        title: Future[str] = Future()
        title.set_result(headers[page].title if page in headers else "")
        return title

    return read_words


def _write_words(header: Header, musicxml: Path) -> None:
    """Add the header's words to the MusicXML file homr wrote."""
    score = ElementTree.parse(musicxml).getroot()
    write_header(header, score)
    ElementTree.ElementTree(score).write(musicxml, encoding="UTF-8", xml_declaration=True)


def read(pictures: list[str], output: Path, progress: TextIO) -> bool:
    """Read each picture as a page and write what was read to ``output``.

    Returns whether any page was read.
    """
    import onnxruntime
    from homr import main as homr
    from homr import staff_parsing
    from homr.music_xml_generator import XmlGeneratorArguments
    from homr.relieur import process_concat

    onnxruntime.set_default_logger_severity(3)
    config = homr.ProcessingConfig(
        enable_debug=False,
        enable_cache=False,
        write_staff_positions=False,
        read_staff_positions=False,
        selected_staff=-1,
        transformer_use_gpu=False,
        segnet_use_gpu=False,
        coreml_encoder=False,
        title_detection=_words is not None,
    )
    pages = len(pictures)
    state = {"page": 0, "staff": 0, "staves": 1}
    headers: dict[int, Header] = {}
    read_words = _word_reader(state, headers, progress)

    def tell(share_of_page: float) -> None:
        progress.write(f"{(state['page'] + share_of_page) / pages:.3f}\n")
        progress.flush()

    find_staves, read_staff = homr.parse_staffs, staff_parsing.parse_staff_image

    def counted_staves(debug: Any, staffs: list, *args: Any, **kwargs: Any) -> Any:
        state["staff"], state["staves"] = 0, max(sum(len(row.staffs) for row in staffs), 1)
        tell(SEGMENTATION_SHARE)
        return find_staves(debug, staffs, *args, **kwargs)

    def counted_staff(*args: Any, **kwargs: Any) -> Any:
        result = read_staff(*args, **kwargs)
        state["staff"] += 1
        tell(SEGMENTATION_SHARE + (1 - SEGMENTATION_SHARE) * state["staff"] / state["staves"])
        return result

    homr.parse_staffs = counted_staves
    homr.detect_title = read_words
    staff_parsing.parse_staff_image = counted_staff
    written: list[str] = []
    for page, picture in enumerate(pictures):
        state["page"] = page
        try:
            result = homr.process_image(picture, config, XmlGeneratorArguments())
            if headers.get(page):
                _write_words(headers[page], Path(result))
            written.append(result)
        except Exception as error:  # homr raises plain Exception; one page leaves the others
            progress.write(f"failed {Path(picture).name}: {error}\n")
        tell(1.0)
    if not written:
        return False
    if len(written) == 1:
        Path(written[0]).replace(output)
    else:
        joined, _, _ = process_concat(written)
        ElementTree.ElementTree(joined).write(output, encoding="UTF-8", xml_declaration=True)
    return True


def main(argv: list[str] | None = None) -> int:
    """Read the pictures named on the command line. Returns the exit code."""
    arguments = sys.argv[1:] if argv is None else argv
    if len(arguments) < 4:
        print(__doc__, file=sys.stderr)
        return 2
    models, progress, output, *pictures = arguments
    point_homr_at(Path(models))
    with open(progress, "a", encoding="utf-8") as told:
        return 0 if read(pictures, Path(output), told) else 1


if __name__ == "__main__":
    sys.exit(main())
