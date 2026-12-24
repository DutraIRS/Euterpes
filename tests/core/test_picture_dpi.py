"""The resolution a picture file says it has is read from its header, as Pillow reads it."""

from __future__ import annotations

import io
import struct

import pytest

from euterpes.core.picture_dpi import resolutions

Image = pytest.importorskip("PIL.Image")


def _file(kind: str, mode: str = "L", **how) -> io.BytesIO:
    """A small picture written by Pillow, to read back."""
    file = io.BytesIO()
    Image.new(mode, (30, 20)).save(file, kind, **how)
    return file


def _by_pillow(file: io.BytesIO) -> float | None:
    file.seek(0)
    with Image.open(file) as opened:
        dpi = opened.info.get("dpi")
    return float(dpi[0]) if dpi else None


@pytest.mark.parametrize(
    ("kind", "how"),
    [
        ("PNG", {"dpi": (300, 300)}),
        ("PNG", {"dpi": (72.009, 72.009)}),
        ("JPEG", {"dpi": (200, 200)}),
        ("JPEG", {"dpi": (600, 300)}),
        ("BMP", {"dpi": (150, 150)}),
        ("TIFF", {"dpi": (240, 240)}),
        ("TIFF", {"dpi": (118.11, 118.11), "resolution_unit": 3}),
        ("TIFF", {"dpi": (400, 400), "compression": "tiff_lzw"}),
        ("TIFF", {"dpi": (400, 400), "big_tiff": True}),
    ],
)
def test_it_reads_what_pillow_reads(kind, how):
    file = _file(kind, **how)
    expected = _by_pillow(file)
    assert expected is not None, "Pillow wrote a resolution"
    assert resolutions(file) == [pytest.approx(expected, rel=1e-4)]


@pytest.mark.parametrize("kind", ["PNG", "TIFF"])
def test_a_picture_that_says_no_resolution_has_none(kind):
    assert resolutions(_file(kind)) == [None]


def test_a_jpeg_that_says_only_a_shape_has_none():
    file = _file("JPEG")  # Pillow writes the shape of a dot, 1 by 1, and no size
    assert resolutions(file) == [None]


def test_a_jpeg_says_it_to_the_centimetre_too():
    data = bytearray(_file("JPEG", dpi=(100, 100)).getvalue())
    at = data.index(b"JFIF\x00")
    data[at + 7] = 2  # the unit: dots to the centimetre
    assert resolutions(io.BytesIO(bytes(data))) == [pytest.approx(254.0)]


def test_a_jpeg_without_a_jfif_header_says_it_in_its_exif_header():
    exif = Image.Exif()
    exif[0x011A] = 350.0  # XResolution
    exif[0x0128] = 2  # ResolutionUnit: the inch
    whole = _file("JPEG", exif=exif.tobytes()).getvalue()
    at = whole.index(b"\xff\xe0")  # the JFIF segment Pillow writes first: taken out
    (length,) = struct.unpack(">H", whole[at + 2 : at + 4])
    without = whole[:at] + whole[at + 2 + length :]
    assert b"JFIF" not in without and b"Exif" in without
    assert resolutions(io.BytesIO(without)) == [pytest.approx(350.0)]
    # With a JFIF header that says a shape only, the Exif header is what says the size.
    assert resolutions(io.BytesIO(whole)) == [pytest.approx(_by_pillow(io.BytesIO(whole)))]
    assert _by_pillow(io.BytesIO(whole)) == pytest.approx(350.0)


def test_each_page_of_a_tiff_file_says_its_own():
    file = io.BytesIO()
    pages = [Image.new("L", (30, 20)) for _ in range(3)]
    pages[0].save(file, "TIFF", save_all=True, append_images=pages[1:], dpi=(200, 200))
    assert resolutions(file) == [pytest.approx(200.0)] * 3


def test_a_tiff_file_written_the_other_way_round_is_read(tmp_path):
    little = _file("TIFF", dpi=(96, 96)).getvalue()
    assert little[:2] == b"II"
    (at,) = struct.unpack("<I", little[4:8])
    (fields,) = struct.unpack("<H", little[at : at + 2])
    entries = [
        struct.unpack("<HHI4s", little[at + 2 + 12 * n : at + 14 + 12 * n]) for n in range(fields)
    ]
    across = next(value for tag, _kind, _count, value in entries if tag == 282)
    over, under = struct.unpack("<II", little[struct.unpack("<I", across)[0] :][:8])
    big = b"MM\x00*" + struct.pack(">I", 8) + struct.pack(">H", 2)
    big += struct.pack(">HHII", 282, 5, 1, 38) + struct.pack(">HHIHH", 296, 3, 1, 2, 0)
    big += struct.pack(">I", 0) + struct.pack(">II", over, under)
    assert resolutions(io.BytesIO(big)) == [pytest.approx(96.0)]


@pytest.mark.parametrize(
    "data",
    [
        b"",
        b"GIF89a" + bytes(40),
        b"\x89PNG\r\n\x1a\n" + b"\x00\x00\x00",  # cut off within a chunk's head
        b"\x89PNG\r\n\x1a\n" + struct.pack(">I4s", 9, b"pHYs") + b"\x00\x00",  # within the chunk
        b"\xff\xd8\xff\xe0\x00",  # cut off within a segment's length
        b"\xff\xd8\xff\xe0\x00\x00" * 3,  # a length that is no length
        b"BM" + bytes(10),
        b"II*\x00"
        + struct.pack("<I", 8)
        + struct.pack("<H", 60000),  # a directory that is not there
        b"II*\x00" + struct.pack("<I", 8) + struct.pack("<H", 0) + struct.pack("<I", 8),  # a ring
        b"MM\x00+" + bytes(4),
    ],
)
def test_a_broken_or_unknown_file_says_nothing_and_ends(data):
    found = resolutions(io.BytesIO(data))
    assert all(each is None for each in found)
    assert len(found) <= 1
