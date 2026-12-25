"""Turn the benchmark's clean PDFs into scans of known damage.

A LilyPond PDF is perfectly straight and clean; a real scan is tilted, blurred and speckled.
This tool draws each piece's PDF as pictures, damages them in a chosen, repeatable way and
writes a picture-only PDF beside a copy of the piece's truth (the ``.ly``), in a folder
``omr_accuracy.py --corpus`` can score. The reader is then measured on scans whose right answer
is known.

Usage::

    python tools/accuracy/scan_damage.py SOURCE OUT --dpi 300 --damage light [--piece NAME]...
"""

from __future__ import annotations

import argparse
import shutil
import sys
import zlib
from pathlib import Path

import cv2
import numpy
import pypdfium2
from PIL import Image

LEVELS = ("clean", "light", "heavy")

_TILT = {"light": 0.6, "heavy": 1.5}
_BLUR = {"light": 0.6, "heavy": 1.1}
_NOISE = {"light": 6.0, "heavy": 12.0}


def page_pictures(pdf: Path, dpi: float) -> list[numpy.ndarray]:
    """Each page of a PDF as a grey picture (uint8, 0 black to 255 white) at this resolution."""
    document = pypdfium2.PdfDocument(str(pdf))
    try:
        pictures = []
        for page in document:
            array = page.render(scale=dpi / 72.0, grayscale=True).to_numpy()
            if array.ndim == 3:
                array = array[:, :, 0]
            pictures.append(numpy.ascontiguousarray(array).copy())
        return pictures
    finally:
        document.close()


def damaged(
    page: numpy.ndarray, level: str, dpi: float, generator: numpy.random.Generator
) -> numpy.ndarray:
    """A page as a scanner of this quality would give it. The picture's size does not change."""
    if level not in LEVELS:
        raise ValueError(f"unknown damage level {level!r}; use one of {', '.join(LEVELS)}")
    if level == "clean":
        return page.copy()
    scale = dpi / 300.0
    picture: numpy.ndarray = page.astype(numpy.float32)
    height, width = page.shape
    angle = generator.uniform(-_TILT[level], _TILT[level])
    turn = cv2.getRotationMatrix2D((width / 2.0, height / 2.0), angle, 1.0)
    picture = cv2.warpAffine(
        picture,
        turn,
        (width, height),
        flags=cv2.INTER_LINEAR,
        borderMode=cv2.BORDER_CONSTANT,
        borderValue=255,
    )
    if level == "heavy":
        mirrored = cv2.GaussianBlur(page[:, ::-1].astype(numpy.float32), (0, 0), 2.0 * scale)
        picture = picture - 0.12 * (255.0 - mirrored)
        picture = picture * numpy.linspace(1.0, 0.85, width, dtype=numpy.float32)[None, :]
    picture = cv2.GaussianBlur(picture, (0, 0), _BLUR[level] * scale)
    picture = picture + generator.normal(0.0, _NOISE[level], picture.shape).astype(numpy.float32)
    if level == "heavy":
        chance = generator.random(picture.shape)
        picture[chance < 0.0005] = 0.0
        picture[chance > 1 - 0.0005] = 255.0
    result: numpy.ndarray = numpy.clip(picture, 0, 255).astype(numpy.uint8)
    if level == "heavy":
        result = numpy.where(result < 150, 0, 255).astype(numpy.uint8)
    return result


def write_picture_pdf(pages: list[numpy.ndarray], dpi: float, out: Path) -> None:
    """A PDF whose pages are these pictures and nothing else, each at its true size."""
    document = pypdfium2.PdfDocument.new()
    for picture in pages:
        height, width = picture.shape
        size = (width * 72.0 / dpi, height * 72.0 / dpi)
        image = pypdfium2.PdfImage.new(document)
        image.set_bitmap(pypdfium2.PdfBitmap.from_pil(Image.fromarray(picture)))
        image.set_matrix(pypdfium2.PdfMatrix().scale(*size))
        page = document.new_page(*size)
        page.insert_obj(image)
        page.gen_content()
    out.parent.mkdir(parents=True, exist_ok=True)
    document.save(str(out))
    document.close()


def _source_pdf(piece: Path) -> Path | None:
    for name in (f"{piece.name}-a4.pdf", f"{piece.name}.pdf"):
        if (piece / name).is_file():
            return piece / name
    return None


def damage_piece(piece: Path, out: Path, dpi: float, level: str, seed: int) -> tuple[int, int]:
    """Write one piece's damaged PDF and its truth. Returns (pages, bytes of the PDF)."""
    source = _source_pdf(piece)
    if source is None:
        raise FileNotFoundError(f"{piece} holds no PDF")
    pages = []
    for number, picture in enumerate(page_pictures(source, dpi)):
        generator = numpy.random.default_rng([seed, zlib.crc32(piece.name.encode("utf-8")), number])
        pages.append(damaged(picture, level, dpi, generator))
    target = out / piece.name / f"{piece.name}.pdf"
    write_picture_pdf(pages, dpi, target)
    shutil.copyfile(piece / f"{piece.name}.ly", out / piece.name / f"{piece.name}.ly")
    return len(pages), target.stat().st_size


def _pieces(source: Path) -> list[Path]:
    return [
        folder
        for folder in sorted(source.iterdir())
        if folder.is_dir() and (folder / f"{folder.name}.ly").is_file() and _source_pdf(folder)
    ]


def main(
    source: Path,
    out: Path,
    dpi: float,
    level: str,
    selected: list[str] | None,
    seed: int,
) -> int:
    """Damage the pieces of a folder into another. Returns the exit code."""
    if not source.is_dir():
        print(f"scan_damage: {source} is not a folder", file=sys.stderr)
        return 1
    pieces = _pieces(source)
    names = {piece.name for piece in pieces}
    for name in selected or []:
        if name not in names:
            print(f"scan_damage: no piece named {name} in {source}", file=sys.stderr)
            return 1
    if selected:
        pieces = [piece for piece in pieces if piece.name in selected]
    if not pieces:
        print(f"scan_damage: no piece found in {source}", file=sys.stderr)
        return 1
    for piece in pieces:
        count, size = damage_piece(piece, out, dpi, level, seed)
        print(f"{piece.name}: {count} pages, {size // 1000} kB")
    return 0


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("out", type=Path)
    parser.add_argument("--dpi", type=float, default=300.0)
    parser.add_argument("--damage", choices=LEVELS, default="light")
    parser.add_argument("--piece", action="append", default=None)
    parser.add_argument("--seed", type=int, default=1)
    args = parser.parse_args()
    if not 72 <= args.dpi <= 600:
        parser.error("--dpi must be from 72 to 600")
    sys.exit(main(args.source, args.out, args.dpi, args.damage, args.piece, args.seed))
