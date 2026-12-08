"""A copy of the score inside the files Euterpes exports, so opening one again loses nothing.

Every format but LilyPond's own forgets something: MIDI has no slurs or words under the music,
a picture has no pitches until it is read again, a recording has no notation at all. So each
file Euterpes exports also carries the score's LilyPond text, where the format keeps private
data and other programs ignore it: a text chunk in PNG, comments in JPEG, an XML comment in
MusicXML and SVG, a sequencer-specific event in MIDI, a RIFF chunk in WAV, an ID3 frame in
MP3 and a comment in FLAC and Ogg Vorbis. (PDF keeps it as an attachment, which an adapter
writes.)

The copy carries a fingerprint of the rest of the file. A file changed by another program no
longer matches it and is read the ordinary way, so an edit made elsewhere is never undone.
"""

from __future__ import annotations

import base64
import hashlib
import os
import re
import stat
import struct
import tempfile
import zlib
from collections.abc import Callable
from pathlib import Path

MARK = b"euterpes-score/1"
"""What every copy begins with: the name and the version of the way it is written."""

LONGEST_SOURCE = 10_000_000
"""The longest score text a copy may unpack to, in bytes: far beyond any real score. A copy that
says it holds more is not read, so a small file cannot unpack to gigabytes."""

FORMS: dict[str, str] = {
    ".png": "png",
    ".jpg": "jpg",
    ".jpeg": "jpg",
    ".svg": "xml",
    ".musicxml": "xml",
    ".xml": "xml",
    ".mid": "midi",
    ".midi": "midi",
    ".wav": "wav",
    ".mp3": "mp3",
    ".flac": "flac",
    ".ogg": "ogg",
}
"""The suffixes whose files can carry a copy, each with the way it is kept."""

_PNG_SIGNATURE = b"\x89PNG\r\n\x1a\n"
_PNG_KEYWORD = b"euterpes-score\x00"
_JPEG_PIECE = 65_000  # a JPEG comment holds at most 65,533 bytes
_XML_COPY = re.compile(rb"<!--euterpes-score/1 [A-Za-z0-9+/=]+ [0-9a-f]{64}-->\n")
_MIDI_COPY = b"\x00\xff\x7f"
_NON_COMMERCIAL = b"\x7d"  # the MIDI manufacturer number kept for private use
_WAV_CHUNK = b"eutp"
_ID3_OWNER = b"euterpes-score\x00"
_FLAC_MARK = b"fLaC"
_FLAC_COMMENT = 4  # a VORBIS_COMMENT block
_FLAC_PADDING = 1
_FLAC_VENDOR = b"Euterpes"
_FLAC_FIELD = b"EUTERPES-SCORE="


def fingerprint(data: bytes) -> str:
    """The fingerprint of a file's own content: its SHA-256, in hexadecimal."""
    return hashlib.sha256(data).hexdigest()


def pack(source: str, stamp: str) -> bytes:
    """A copy of ``source`` with ``stamp``, the fingerprint of the file around it, in ASCII."""
    body = base64.b64encode(zlib.compress(source.encode("utf-8"), 9))
    return MARK + b" " + body + b" " + stamp.encode("ascii")


def unpack(copy: bytes) -> tuple[str, str] | None:
    """The source and the fingerprint in a copy, or None if it is not one."""
    parts = copy.split(b" ")
    if len(parts) != 3 or parts[0] != MARK:
        return None
    try:
        inflater = zlib.decompressobj()
        packed = base64.b64decode(parts[1], validate=True)
        unpacked = inflater.decompress(packed, LONGEST_SOURCE + 1)
        if len(unpacked) > LONGEST_SOURCE or inflater.unconsumed_tail:
            return None  # far longer than any score: a file built to fill the memory
        if not inflater.eof:
            return None  # cut short
        source = unpacked.decode("utf-8")
    except (ValueError, zlib.error):
        return None
    return source, parts[2].decode("ascii", errors="replace")


def form_of(path: Path) -> str | None:
    """How a file of this suffix keeps a copy, or None if it cannot."""
    return FORMS.get(path.suffix.lower())


def embed(data: bytes, form: str, source: str) -> bytes:
    """The file with a copy of ``source`` in it, in place of any copy it had."""
    own, _copy = _SPLIT[form](data)
    return _INSERT[form](own, pack(source, fingerprint(own)))


def extract(data: bytes, form: str) -> str | None:
    """The score copied into a file, or None if it has none or was changed since."""
    try:
        own, copy = _SPLIT[form](data)
    except (ValueError, IndexError, struct.error):
        return None
    if not copy or copy.rsplit(b" ", 1)[-1] != fingerprint(own).encode("ascii"):
        return None  # changed since, or no copy: nothing is unpacked
    found = unpack(copy)
    return found[0] if found is not None else None


def embed_file(path: Path, source: str) -> bool:
    """Put a copy of ``source`` into a file just written. False for a kind that cannot carry one.

    Raises:
        OSError: If the file cannot be read or written.
    """
    form = form_of(path)
    if form is None:
        return False
    try:
        carried = embed(path.read_bytes(), form, source)
    except (ValueError, IndexError, struct.error):
        return False  # a file of an unusual shape is left as it is
    # Written beside it and then put in its place, so a full disk leaves the file as it was.
    handle, name = tempfile.mkstemp(prefix=f".{path.name}.", suffix=".tmp", dir=path.parent)
    try:
        with os.fdopen(handle, "wb") as file:
            file.write(carried)
        os.chmod(name, stat.S_IMODE(path.stat().st_mode))  # not the temporary file's own 0600
        os.replace(name, path)
    except BaseException:
        Path(name).unlink(missing_ok=True)
        raise
    return True


def extract_file(path: Path) -> str | None:
    """The score copied into a file, or None.

    Raises:
        OSError: If the file cannot be read.
    """
    form = form_of(path)
    return extract(path.read_bytes(), form) if form else None


# PNG: a tEXt chunk before IEND ----------------------------------------------------------------


def _png_chunks(data: bytes) -> list[tuple[bytes, bytes]]:
    """Each chunk as its type and its whole bytes."""
    if not data.startswith(_PNG_SIGNATURE):
        raise ValueError("not a PNG file")
    chunks, at = [], len(_PNG_SIGNATURE)
    while at < len(data):
        (length,) = struct.unpack(">I", data[at : at + 4])
        end = at + 12 + length
        chunks.append((data[at + 4 : at + 8], data[at:end]))
        at = end
    return chunks


def _split_png(data: bytes) -> tuple[bytes, bytes]:
    own, copy = [_PNG_SIGNATURE], b""
    for kind, whole in _png_chunks(data):
        if kind == b"tEXt" and whole[8:].startswith(_PNG_KEYWORD):
            copy = whole[8 + len(_PNG_KEYWORD) : -4]
        else:
            own.append(whole)
    return b"".join(own), copy


def _insert_png(data: bytes, copy: bytes) -> bytes:
    body = b"tEXt" + _PNG_KEYWORD + copy
    chunk = struct.pack(">I", len(body) - 4) + body + struct.pack(">I", zlib.crc32(body))
    end = data.rindex(b"IEND") - 4
    return data[:end] + chunk + data[end:]


# JPEG: comment segments after the application segments ----------------------------------------


def _jpeg_segments(data: bytes) -> tuple[list[tuple[int, bytes]], bytes]:
    """The segments before the picture data, each as its marker and whole bytes, and the rest."""
    if not data.startswith(b"\xff\xd8"):
        raise ValueError("not a JPEG file")
    segments, at = [], 2
    while at < len(data) and data[at] == 0xFF:
        marker = data[at + 1]
        if marker == 0xDA:  # start of scan: the picture data follow
            break
        (length,) = struct.unpack(">H", data[at + 2 : at + 4])
        segments.append((marker, data[at : at + 2 + length]))
        at += 2 + length
    return segments, data[at:]


def _split_jpg(data: bytes) -> tuple[bytes, bytes]:
    segments, rest = _jpeg_segments(data)
    own, copy = [b"\xff\xd8"], []
    for marker, whole in segments:
        if marker == 0xFE and whole[4:].startswith(MARK + b"#"):
            copy.append(whole[4 + len(MARK) + 1 :])
        else:
            own.append(whole)
    return b"".join(own) + rest, b"".join(copy)


def _insert_jpg(data: bytes, copy: bytes) -> bytes:
    segments, rest = _jpeg_segments(data)
    first = next(
        (index for index, (marker, _w) in enumerate(segments) if not 0xE0 <= marker <= 0xEF),
        len(segments),
    )
    head = [whole for _marker, whole in segments[:first]]
    tail = [whole for _marker, whole in segments[first:]]
    comments = []
    for start in range(0, len(copy), _JPEG_PIECE):
        body = MARK + b"#" + copy[start : start + _JPEG_PIECE]
        comments.append(b"\xff\xfe" + struct.pack(">H", len(body) + 2) + body)
    return b"\xff\xd8" + b"".join(head) + b"".join(comments) + b"".join(tail) + rest


# MusicXML and SVG: a comment at the end ------------------------------------------------------


def _split_xml(data: bytes) -> tuple[bytes, bytes]:
    found = _XML_COPY.search(data)
    if found is None:
        return data, b""
    copy = found.group()[4:-4]
    return data[: found.start()] + data[found.end() :], copy


def _insert_xml(data: bytes, copy: bytes) -> bytes:
    return data + b"<!--" + copy + b"-->\n"


# MIDI: a track of its own holding one sequencer-specific event -------------------------------


def _midi_tracks(data: bytes) -> tuple[bytes, list[bytes]]:
    if data[:4] != b"MThd":
        raise ValueError("not a MIDI file")
    (length,) = struct.unpack(">I", data[4:8])
    header, at, tracks = data[: 8 + length], 8 + length, []
    while at < len(data):
        (size,) = struct.unpack(">I", data[at + 4 : at + 8])
        tracks.append(data[at : at + 8 + size])
        at += 8 + size
    return header, tracks


def _with_tracks(header: bytes, count: int) -> bytes:
    return header[:10] + struct.pack(">H", count) + header[12:]


def _split_midi(data: bytes) -> tuple[bytes, bytes]:
    header, tracks = _midi_tracks(data)
    own, copy = [], b""
    for track in tracks:
        body = track[8:]
        if body.startswith(_MIDI_COPY) and MARK in body[:32]:
            copy = body[body.index(MARK) : -4]
        else:
            own.append(track)
    return _with_tracks(header, len(own)) + b"".join(own), copy


def _variable(value: int) -> bytes:
    found = [value & 0x7F]
    value >>= 7
    while value:
        found.append((value & 0x7F) | 0x80)
        value >>= 7
    return bytes(reversed(found))


def _insert_midi(data: bytes, copy: bytes) -> bytes:
    header, tracks = _midi_tracks(data)
    if struct.unpack(">H", header[8:10])[0] != 1:
        raise ValueError("only a MIDI file of several tracks can take one more")
    event = _NON_COMMERCIAL + copy
    body = _MIDI_COPY + _variable(len(event)) + event + b"\x00\xff\x2f\x00"
    track = b"MTrk" + struct.pack(">I", len(body)) + body
    return _with_tracks(header, len(tracks) + 1) + b"".join(tracks) + track


# WAV: a RIFF chunk of its own ---------------------------------------------------------------


def _wav_chunks(data: bytes) -> list[tuple[bytes, bytes]]:
    """Each chunk as its kind and whole bytes, padded to an even length as RIFF asks.

    Some writers leave out the pad byte after an odd chunk at the end of the file; it is
    put back, so a chunk added after it starts where readers look for it.
    """
    if data[:4] != b"RIFF" or data[8:12] != b"WAVE":
        raise ValueError("not a WAV file")
    chunks, at = [], 12
    while at + 8 <= len(data):
        (size,) = struct.unpack("<I", data[at + 4 : at + 8])
        end = at + 8 + size + (size & 1)
        whole = data[at:end]
        chunks.append((data[at : at + 4], whole + b"\x00" * (end - at - len(whole))))
        at = end
    return chunks


def _riff(chunks: list[bytes]) -> bytes:
    body = b"WAVE" + b"".join(chunks)
    return b"RIFF" + struct.pack("<I", len(body)) + body


def _split_wav(data: bytes) -> tuple[bytes, bytes]:
    own, copy = [], b""
    for kind, whole in _wav_chunks(data):
        if kind == _WAV_CHUNK:
            (size,) = struct.unpack("<I", whole[4:8])
            copy = whole[8 : 8 + size]
        else:
            own.append(whole)
    return _riff(own), copy


def _insert_wav(data: bytes, copy: bytes) -> bytes:
    chunk = _WAV_CHUNK + struct.pack("<I", len(copy)) + copy + b"\x00" * (len(copy) & 1)
    return _riff([whole for _kind, whole in _wav_chunks(data)] + [chunk])


# MP3: an ID3v2.3 tag in front holding one private frame --------------------------------------


def _syncsafe(value: int) -> bytes:
    return bytes((value >> shift) & 0x7F for shift in (21, 14, 7, 0))


def _split_mp3(data: bytes) -> tuple[bytes, bytes]:
    if data[:3] != b"ID3":
        return data, b""
    size = 0
    for byte in data[6:10]:
        size = (size << 7) | byte
    frames = data[10 : 10 + size]
    if frames[:4] != b"PRIV" or not frames[10:].startswith(_ID3_OWNER):
        return data, b""
    (length,) = struct.unpack(">I", frames[4:8])
    return data[10 + size :], frames[10 + len(_ID3_OWNER) : 10 + length]


def _insert_mp3(data: bytes, copy: bytes) -> bytes:
    body = _ID3_OWNER + copy
    frame = b"PRIV" + struct.pack(">I", len(body)) + b"\x00\x00" + body
    return b"ID3\x03\x00\x00" + _syncsafe(len(frame)) + frame + data


# FLAC: a comment block of its own, before any padding ----------------------------------------


def _flac_blocks(data: bytes) -> tuple[list[bytearray], bytes]:
    """The metadata blocks, each whole with its last-block flag cleared, then the frames.

    Raises:
        ValueError: If this is not a FLAC file.
    """
    if data[:4] != _FLAC_MARK:
        raise ValueError("not a FLAC file")
    blocks: list[bytearray] = []
    at = 4
    while at + 4 <= len(data):
        length = int.from_bytes(data[at + 1 : at + 4], "big")
        last = bool(data[at] & 0x80)
        block = bytearray(data[at : at + 4 + length])
        block[0] &= 0x7F
        blocks.append(block)
        at += 4 + length
        if last:
            break
    return blocks, data[at:]


def _flac_file(blocks: list[bytearray]) -> bytes:
    """The stream's head again, its last block marked as the last.

    Raises:
        ValueError: If nothing of the head is left, which no sound file would read back.
    """
    if not blocks:
        raise ValueError("a FLAC file without its stream information")
    blocks[-1][0] |= 0x80
    return _FLAC_MARK + b"".join(bytes(block) for block in blocks)


def _flac_copy(body: bytes) -> bytes | None:
    """The copy in a comment block that holds our one field, or None if it is another."""
    try:
        (vendor,) = struct.unpack_from("<I", body)
        (count,) = struct.unpack_from("<I", body, 4 + vendor)
        (length,) = struct.unpack_from("<I", body, 8 + vendor)
        field = body[12 + vendor : 12 + vendor + length]
    except struct.error:
        return None
    if count != 1 or len(field) != length or not field.startswith(_FLAC_FIELD):
        return None
    return field[len(_FLAC_FIELD) :]


def _split_flac(data: bytes) -> tuple[bytes, bytes]:
    blocks, frames = _flac_blocks(data)
    own, copy = [], b""
    for block in blocks:
        found = _flac_copy(bytes(block[4:])) if block[0] == _FLAC_COMMENT else None
        if found is None:
            own.append(block)
        else:
            copy = found
    return _flac_file(own) + frames, copy


def _insert_flac(data: bytes, copy: bytes) -> bytes:
    blocks, frames = _flac_blocks(data)
    field = _FLAC_FIELD + copy
    body = (
        struct.pack("<I", len(_FLAC_VENDOR))
        + _FLAC_VENDOR
        + struct.pack("<II", 1, len(field))
        + field
    )
    block = bytearray([_FLAC_COMMENT]) + len(body).to_bytes(3, "big") + body
    first = next((at for at, found in enumerate(blocks) if found[0] == _FLAC_PADDING), len(blocks))
    blocks.insert(first, block)
    return _flac_file(blocks) + frames


# Ogg Vorbis: a field of the comment header, the stream paged anew -----------------------------
#
# The comment header is the second of Vorbis's three header packets, which fill the pages
# before the sound. A field changes its length, so those packets are paged again, and every
# page after them is numbered again with its checksum. Both ways round page them the same,
# so the stream without the copy, which the fingerprint is of, comes out byte for byte.

_OGG_PAGE = b"OggS"
_OGG_CONTINUED, _OGG_FIRST = 0x01, 0x02
_OGG_COMMENT = b"\x03vorbis"
_OGG_UNFINISHED = 0xFFFF_FFFF_FFFF_FFFF  # the granule of a page on which no packet ends
_BIT_REVERSED = bytes(int(f"{byte:08b}"[::-1], 2) for byte in range(256))


def _ogg_crc(page: bytes) -> int:
    """Ogg's checksum: CRC-32 of polynomial 0x04C11DB7, not reflected, from 0, not inverted.

    zlib's CRC-32 is the reflected one; on bytes and a result turned bit for bit it is Ogg's.
    """
    reflected = zlib.crc32(page.translate(_BIT_REVERSED), 0xFFFF_FFFF) ^ 0xFFFF_FFFF
    return int(f"{reflected:032b}"[::-1], 2)


def _ogg_pages(data: bytes) -> list[tuple[int, int, int, list[int], bytes]]:
    """Each page's flags, granule, serial number, segment lengths and body.

    Raises:
        ValueError: If this is not an Ogg stream, or a page is cut short.
    """
    pages, at = [], 0
    while at < len(data):
        if data[at : at + 4] != _OGG_PAGE or data[at + 4] != 0:
            raise ValueError("not an Ogg page")
        flags = data[at + 5]
        granule, serial = struct.unpack_from("<QI", data, at + 6)
        count = data[at + 26]
        lengths = list(data[at + 27 : at + 27 + count])
        start = at + 27 + count
        body = data[start : start + sum(lengths)]
        if len(lengths) != count or len(body) != sum(lengths):
            raise ValueError("an Ogg page cut short")
        pages.append((flags, granule, serial, lengths, body))
        at = start + len(body)
    return pages


def _ogg_page(
    flags: int, granule: int, serial: int, number: int, lengths: list[int], body: bytes
) -> bytes:
    head = _OGG_PAGE + struct.pack("<BBQIII", 0, flags, granule, serial, number, 0)
    page = head + bytes([len(lengths)]) + bytes(lengths) + body
    return page[:22] + struct.pack("<I", _ogg_crc(page)) + page[26:]


def _ogg_headers(pages: list[tuple[int, int, int, list[int], bytes]]) -> tuple[list[bytes], int]:
    """The three header packets, and how many pages they fill.

    Raises:
        ValueError: If the stream is not Vorbis, or ends within its headers.
    """
    packets: list[bytes] = []
    piece = b""
    for number, (_flags, _granule, _serial, lengths, body) in enumerate(pages):
        at = 0
        for length in lengths:
            piece += body[at : at + length]
            at += length
            if length < 255:
                packets.append(piece)
                piece = b""
        if len(packets) >= 3:
            if len(packets) > 3 or piece or not packets[1].startswith(_OGG_COMMENT):
                raise ValueError("not a Vorbis stream as Euterpes writes them")
            return packets, number + 1
    raise ValueError("an Ogg stream without its headers")


def _laced(packet: bytes) -> list[int]:
    return [255] * (len(packet) // 255) + [len(packet) % 255]


def _ogg_stream(pages: list[tuple[int, int, int, list[int], bytes]], comment: bytes) -> bytes:
    """The stream again with this comment header: the headers paged anew, the rest renumbered."""
    packets, used = _ogg_headers(pages)
    serial = pages[0][2]
    out = [_ogg_page(_OGG_FIRST, 0, serial, 0, _laced(packets[0]), packets[0])]
    lengths: list[int] = []
    body, flags = b"", 0
    for index, packet in enumerate((comment, packets[2])):
        at = 0
        for length in _laced(packet):
            if len(lengths) == 255:  # a page holds 255 segments at most
                out.append(_ogg_page(flags, _OGG_UNFINISHED, serial, len(out), lengths, body))
                lengths, body, flags = [], b"", _OGG_CONTINUED
            lengths.append(length)
            body += packet[at : at + length]
            at += length
        if index == 1 or len(lengths) == 255:
            out.append(_ogg_page(flags, 0, serial, len(out), lengths, body))
            lengths, body, flags = [], b"", 0
    if lengths:
        out.append(_ogg_page(flags, 0, serial, len(out), lengths, body))
    for flags, granule, page_serial, page_lengths, page_body in pages[used:]:
        out.append(_ogg_page(flags, granule, page_serial, len(out), page_lengths, page_body))
    return b"".join(out)


def _vorbis_fields(comment: bytes) -> tuple[bytes, list[bytes]]:
    """The vendor and the fields of a Vorbis comment header.

    Raises:
        ValueError: If it is cut short.
    """
    at = len(_OGG_COMMENT)
    (vendor_length,) = struct.unpack_from("<I", comment, at)
    vendor = comment[at + 4 : at + 4 + vendor_length]
    at += 4 + vendor_length
    (count,) = struct.unpack_from("<I", comment, at)
    at += 4
    fields = []
    for _index in range(count):
        (length,) = struct.unpack_from("<I", comment, at)
        fields.append(comment[at + 4 : at + 4 + length])
        at += 4 + length
    if len(vendor) != vendor_length or at >= len(comment):
        raise ValueError("a Vorbis comment header cut short")
    return vendor, fields


def _vorbis_comment(vendor: bytes, fields: list[bytes]) -> bytes:
    listed = b"".join(struct.pack("<I", len(field)) + field for field in fields)
    return (
        _OGG_COMMENT
        + struct.pack("<I", len(vendor))
        + vendor
        + struct.pack("<I", len(fields))
        + listed
        + b"\x01"  # the framing bit
    )


def _split_ogg(data: bytes) -> tuple[bytes, bytes]:
    pages = _ogg_pages(data)
    packets, _used = _ogg_headers(pages)
    vendor, fields = _vorbis_fields(packets[1])
    copy = b"".join(field[len(_FLAC_FIELD) :] for field in fields if field.startswith(_FLAC_FIELD))
    kept = [field for field in fields if not field.startswith(_FLAC_FIELD)]
    return _ogg_stream(pages, _vorbis_comment(vendor, kept)), copy


def _insert_ogg(data: bytes, copy: bytes) -> bytes:
    pages = _ogg_pages(data)
    packets, _used = _ogg_headers(pages)
    vendor, fields = _vorbis_fields(packets[1])
    return _ogg_stream(pages, _vorbis_comment(vendor, [*fields, _FLAC_FIELD + copy]))


_SPLIT: dict[str, Callable[[bytes], tuple[bytes, bytes]]] = {
    "png": _split_png,
    "jpg": _split_jpg,
    "xml": _split_xml,
    "midi": _split_midi,
    "wav": _split_wav,
    "mp3": _split_mp3,
    "flac": _split_flac,
    "ogg": _split_ogg,
}
_INSERT: dict[str, Callable[[bytes, bytes], bytes]] = {
    "png": _insert_png,
    "jpg": _insert_jpg,
    "xml": _insert_xml,
    "midi": _insert_midi,
    "wav": _insert_wav,
    "mp3": _insert_mp3,
    "flac": _insert_flac,
    "ogg": _insert_ogg,
}
