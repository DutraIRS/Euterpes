"""Reading printed music with homr, in a process of its own.

:mod:`euterpes.adapters.omr` runs this module beside the program, so the memory the models take
is given back when it ends and a reading can be stopped by ending the process:

    python -m euterpes.omr_worker MODELS PROGRESS OUTPUT PICTURE...

``MODELS`` is the folder of homr's three models (``tools/fetch_engines.py``); ``PROGRESS`` a file
it appends what share of the work is done to, a line at a time, and why a page could not be read;
``OUTPUT`` the MusicXML file it writes, the pages that could be read joined one after the other.
The exit code is 0 when it was written, 1 when no page could be read, 2 when misused.

homr reads the notes and marks; titles and words it would read with another engine, which would
download its models on first use, so it is kept from loading at all. Nothing leaves the computer.
"""

from __future__ import annotations

import sys
import types
from pathlib import Path
from typing import Any, TextIO

SEGMENTATION_SHARE = 0.4
"""The share of a page's time spent finding its staves, before they are read one by one."""


def _one(models: Path, pattern: str) -> str:
    found = sorted(models.glob(pattern))
    if not found:
        raise FileNotFoundError(f"no {pattern} in {models}")
    return str(found[0])


def point_homr_at(models: Path) -> None:
    """Make homr use the models in ``models`` and never load its title reader.

    homr keeps its models' paths in module globals read when its modules are imported, so this
    must run before ``homr.main`` is imported.
    """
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
        title_detection=False,
    )
    pages = len(pictures)
    state = {"page": 0, "staff": 0, "staves": 1}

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
    staff_parsing.parse_staff_image = counted_staff
    written: list[str] = []
    for page, picture in enumerate(pictures):
        state["page"] = page
        try:
            written.append(homr.process_image(picture, config, XmlGeneratorArguments()))
        except Exception as error:  # homr raises plain Exception; one page leaves the others
            progress.write(f"failed {Path(picture).name}: {error}\n")
        tell(1.0)
    if not written:
        return False
    if len(written) == 1:
        Path(written[0]).replace(output)
    else:
        import xml.etree.ElementTree as ElementTree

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
