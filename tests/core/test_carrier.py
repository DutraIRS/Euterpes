"""A copy of the score inside exported files: put in, read back, refused once changed."""

import base64
import io
import struct
import wave
import zlib

import pytest

from euterpes.core import carrier
from euterpes.core.midifile import write_midi
from euterpes.core.playback import performance
from euterpes.core.timing import Timeline
from tests.builders import simple_score

SOURCE = "\\version \"2.26.0\"\n\\header { title = \"Ünïcödé — 歌\" }\n{ c'4 d' e' f' }\n"


def _png() -> bytes:
    def chunk(kind: bytes, body: bytes) -> bytes:
        return (
            struct.pack(">I", len(body)) + kind + body + struct.pack(">I", zlib.crc32(kind + body))
        )

    header = struct.pack(">IIBBBBB", 1, 1, 8, 0, 0, 0, 0)
    return (
        b"\x89PNG\r\n\x1a\n"
        + chunk(b"IHDR", header)
        + chunk(b"IDAT", zlib.compress(b"\x00\x80"))
        + chunk(b"IEND", b"")
    )


def _jpeg() -> bytes:
    app0 = b"\xff\xe0" + struct.pack(">H", 16) + b"JFIF\x00\x01\x01\x00\x00\x01\x00\x01\x00\x00"
    table = b"\xff\xdb" + struct.pack(">H", 67) + bytes(65)
    scan = b"\xff\xda" + struct.pack(">H", 8) + bytes(6) + b"\x12\x34\xff\x00\x56"
    return b"\xff\xd8" + app0 + table + scan + b"\xff\xd9"


def _wav() -> bytes:
    target = io.BytesIO()
    with wave.open(target, "wb") as writer:
        writer.setnchannels(1)
        writer.setsampwidth(2)
        writer.setframerate(8000)
        writer.writeframes(bytes(range(101)))  # odd, so the chunk is padded
    return target.getvalue()


def _midi() -> bytes:
    score = simple_score("C4:1/4 D4:1/4 E4:1/2")
    target = io.BytesIO()
    write_midi(performance(score, Timeline(score)), target, score=score)
    return target.getvalue()


def _flac() -> bytes:
    import numpy as np

    from euterpes.dsp.flac import encode_flac

    return encode_flac(np.linspace(-1, 1, 2000), 44100)


def _ogg() -> bytes:
    import numpy as np

    ogg = pytest.importorskip("euterpes.adapters.ogg")
    if not ogg.available():
        pytest.skip("no Vorbis encoder here")
    return ogg.encode_ogg(np.sin(np.linspace(0, 400, 20000)) / 2, 44100)


FILES = {
    "png": _png,
    "jpg": _jpeg,
    "xml": lambda: b'<?xml version="1.0"?>\n<score-partwise/>\n',
    "midi": _midi,
    "wav": _wav,
    "flac": _flac,
    "ogg": _ogg,
    "mp3": lambda: b"\xff\xfb\x90\x64" + bytes(400),
}


@pytest.mark.parametrize("form", sorted(FILES))
def test_a_copy_comes_back_exactly(form):
    original = FILES[form]()
    carried = carrier.embed(original, form, SOURCE)
    assert carried != original
    assert carrier.extract(carried, form) == SOURCE


@pytest.mark.parametrize("form", sorted(FILES))
def test_a_file_without_a_copy_has_none(form):
    assert carrier.extract(FILES[form](), form) is None


@pytest.mark.parametrize("form", sorted(FILES))
def test_embedding_twice_keeps_one_copy_the_newest(form):
    once = carrier.embed(FILES[form](), form, "old")
    twice = carrier.embed(once, form, SOURCE)
    assert carrier.extract(twice, form) == SOURCE
    assert len(twice) - len(once) == len(carrier.embed(FILES[form](), form, SOURCE)) - len(
        carrier.embed(FILES[form](), form, "old")
    )


def test_a_copy_does_not_change_the_file_s_own_content():
    for form, make in FILES.items():
        original = make()
        own, _copy = carrier._SPLIT[form](carrier.embed(original, form, SOURCE))
        assert own == original or form == "wav", form


def test_a_wav_file_keeps_its_sound():
    carried = carrier.embed(_wav(), "wav", SOURCE)
    with wave.open(io.BytesIO(carried)) as reader:
        assert reader.readframes(1000) == bytes(range(101))


def test_a_flac_file_keeps_its_sound():
    import numpy as np

    from euterpes.dsp.flac import pcm16

    miniaudio = pytest.importorskip("miniaudio")
    carried = carrier.embed(_flac(), "flac", SOURCE)
    sound = miniaudio.decode(
        carried, output_format=miniaudio.SampleFormat.SIGNED16, nchannels=1, sample_rate=44100
    )
    assert np.array_equal(
        np.frombuffer(sound.samples, dtype=np.int16), pcm16(np.linspace(-1, 1, 2000))
    )


def test_a_flac_file_with_tags_and_padding_keeps_them_and_gets_the_copy_before_the_padding():
    head, frames = carrier._flac_blocks(_flac())
    tags = bytearray([4]) + (22).to_bytes(3, "big") + struct.pack("<III", 0, 1, 10) + b"TITLE=Song"
    padding = bytearray([1]) + (8).to_bytes(3, "big") + bytes(8)
    original = carrier._flac_file([*head, tags, padding]) + frames
    assert carrier.extract(original, "flac") is None  # another program's tags are not a copy
    carried = carrier.embed(original, "flac", SOURCE)
    blocks, _frames = carrier._flac_blocks(carried)
    assert [block[0] for block in blocks] == [0, 4, 4, 1]
    assert blocks[1] == tags and blocks[3][1:] == padding[1:]  # the padding's flag moved
    assert carrier.extract(carried, "flac") == SOURCE
    own, _copy = carrier._split_flac(carried)
    assert own == original


def _ogg_checksums_hold(data: bytes) -> bool:
    at = 0
    while at < len(data):
        size = 27 + data[at + 26] + sum(data[at + 27 : at + 27 + data[at + 26]])
        page = data[at : at + size]
        blank = page[:22] + bytes(4) + page[26:]
        if carrier._ogg_crc(blank) != int.from_bytes(page[22:26], "little"):
            return False
        at += size
    return True


def test_an_ogg_file_keeps_its_sound_its_tags_and_sound_checksums_with_a_copy_of_many_pages():
    import random
    import string

    miniaudio = pytest.importorskip("miniaudio")
    original = _ogg()
    assert _ogg_checksums_hold(original)  # the checksum agrees with libsndfile's
    pages = carrier._ogg_pages(original)
    packets, _used = carrier._ogg_headers(pages)
    vendor, _fields = carrier._vorbis_fields(packets[1])
    tagged = carrier._ogg_stream(pages, carrier._vorbis_comment(vendor, [b"TITLE=Song"]))
    assert carrier.extract(tagged, "ogg") is None  # another program's tags are not a copy
    rng = random.Random(4)
    long_source = "".join(rng.choice(string.printable) for _ in range(200_000))
    carried = carrier.embed(tagged, "ogg", long_source)
    assert len(carrier._ogg_pages(carried)) > len(pages) + 1  # the copy fills pages of its own
    assert _ogg_checksums_hold(carried)
    assert carrier.extract(carried, "ogg") == long_source
    own, _copy = carrier._split_ogg(carried)
    assert own == tagged
    assert miniaudio.decode(carried).num_frames == miniaudio.decode(original).num_frames


@pytest.mark.parametrize(
    ("form", "edit"),
    [
        ("png", lambda data: data.replace(zlib.compress(b"\x00\x80"), zlib.compress(b"\x00\x81"))),
        ("jpg", lambda data: data.replace(b"\x12\x34", b"\x12\x35")),
        (
            "xml",
            lambda data: data.replace(b"<score-partwise/>", b"<score-partwise></score-partwise>"),
        ),
        ("wav", lambda data: data[:60] + bytes([data[60] ^ 1]) + data[61:]),
        ("flac", lambda data: data[:-1] + bytes([data[-1] ^ 1])),
        ("mp3", lambda data: data[:-1] + b"\x01"),
    ],
)
def test_a_file_changed_elsewhere_is_read_the_ordinary_way(form, edit):
    carried = carrier.embed(FILES[form](), form, SOURCE)
    assert carrier.extract(edit(carried), form) is None


def test_a_midi_file_with_another_note_is_changed():
    carried = carrier.embed(_midi(), "midi", SOURCE)
    edited = carried.replace(b"\x90\x3c", b"\x90\x3d", 1)
    assert edited != carried
    assert carrier.extract(edited, "midi") is None


def test_a_large_score_spreads_over_several_jpeg_comments():
    import random

    chance = random.Random(1)
    noise = "".join(chance.choice("abcdefghij{}\\'") for _ in range(300_000))
    carried = carrier.embed(_jpeg(), "jpg", noise)
    assert carried.count(b"\xff\xfe") > 1
    assert carrier.extract(carried, "jpg") == noise


def test_a_damaged_copy_is_ignored():
    carried = carrier.embed(_wav(), "wav", SOURCE)
    at = carried.index(carrier.MARK) + len(carrier.MARK) + 5
    damaged = carried[:at] + b"!" + carried[at + 1 :]
    assert carrier.extract(damaged, "wav") is None


def test_garbage_is_not_a_copy():
    for form in FILES:
        assert carrier.extract(b"garbage", form) is None


def test_files_by_suffix(tmp_path):
    path = tmp_path / "piece.WAV"
    path.write_bytes(_wav())
    assert carrier.embed_file(path, SOURCE)
    assert carrier.extract_file(path) == SOURCE
    other = tmp_path / "piece.ly"
    other.write_text(SOURCE, encoding="utf-8")
    assert not carrier.embed_file(other, SOURCE)
    assert carrier.extract_file(other) is None


def test_a_file_of_an_odd_shape_is_left_alone(tmp_path):
    path = tmp_path / "single.mid"
    data = bytearray(_midi())
    data[8:10] = b"\x00\x00"  # format 0, which holds one track only
    path.write_bytes(bytes(data))
    assert not carrier.embed_file(path, SOURCE)
    assert path.read_bytes() == bytes(data)


def _bomb(own: bytes, size: int) -> bytes:
    """An XML file whose copy, a few kilobytes, unpacks to ``size`` bytes of nothing."""
    body = base64.b64encode(zlib.compress(b"\0" * size, 9))
    stamp = carrier.fingerprint(own).encode("ascii")
    return own + b"<!--" + carrier.MARK + b" " + body + b" " + stamp + b"-->\n"


def test_a_copy_that_unpacks_to_far_more_than_any_score_is_not_read():
    own = b"<score-partwise/>\n"
    bomb = _bomb(own, carrier.LONGEST_SOURCE + 1)
    assert len(bomb) < 100_000
    assert carrier.extract(bomb, "xml") is None
    copy = bomb[len(own) + 4 : -4]
    assert carrier.unpack(copy) is None


def test_a_copy_cut_short_is_not_read():
    copy = carrier.pack(SOURCE, "stamp")
    mark, body, stamp = copy.split(b" ")
    packed = base64.b64decode(body)[:-6]
    assert carrier.unpack(b" ".join((mark, base64.b64encode(packed), stamp))) is None


def test_a_copy_in_a_file_changed_since_is_not_even_unpacked(monkeypatch):
    carried = carrier.embed(_wav(), "wav", SOURCE)
    changed = carried.replace(b"data", b"DATA", 1)

    def unpack(copy):
        raise AssertionError("unpacked a copy whose fingerprint does not match")

    monkeypatch.setattr(carrier, "unpack", unpack)
    assert carrier.extract(changed, "wav") is None


def test_a_file_that_cannot_take_its_copy_is_left_as_it_was_written(tmp_path, monkeypatch):
    path = tmp_path / "piece.wav"
    path.write_bytes(_wav())

    def full_disk(_source, _target):
        raise OSError(28, "No space left on device")

    monkeypatch.setattr(carrier.os, "replace", full_disk)
    with pytest.raises(OSError, match="No space"):
        carrier.embed_file(path, SOURCE)
    assert path.read_bytes() == _wav()
    assert [found.name for found in tmp_path.iterdir()] == ["piece.wav"]


def test_a_copy_put_in_leaves_no_file_beside_the_export(tmp_path):
    path = tmp_path / "piece.wav"
    path.write_bytes(_wav())
    assert carrier.embed_file(path, SOURCE)
    assert [found.name for found in tmp_path.iterdir()] == ["piece.wav"]
    assert carrier.extract_file(path) == SOURCE
