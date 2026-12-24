"""Writing FLAC: lossless, compressed audio, with nothing but numpy.

A FLAC file holds the samples exactly, in about half the room of a WAV file. The encoder here
is small: one channel of 16-bit samples in blocks of :data:`BLOCK` samples, each block written
as silence when it is all one value, else with the best of FLAC's fixed predictors (orders 0 to
4) and its residual in Rice codes, partitioned as tightly as pays; a block that would not
shrink is kept as it is. No linear prediction is tried, which costs a few per cent of size and
keeps the code short. The file's MD5 signature of the samples is filled in, so a player can
check it. See https://xiph.org/flac/format.html.
"""

from __future__ import annotations

import hashlib
import struct
from collections.abc import Iterator

import numpy as np

BLOCK = 4096
"""Samples a frame holds; the last one holds what is left."""

BITS = 16
"""Bits a sample is written with."""

CHUNK = 1 << 18
"""Samples :func:`pcm16_chunks` converts at a time: about six seconds of exported sound."""

_MAX_ORDER = 4
_MAX_PARTITION_ORDER = 6
_MAX_RICE = 14  # 15 means "escape" with four-bit parameters
_PARAMETERS = np.arange(_MAX_RICE + 1)[:, None]  # every Rice parameter, one to a row


def _crc_table(polynomial: int, width: int) -> list[int]:
    top, mask = 1 << (width - 1), (1 << width) - 1
    table = []
    for byte in range(256):
        crc = byte << (width - 8)
        for _bit in range(8):
            crc = ((crc << 1) ^ polynomial) if crc & top else crc << 1
        table.append(crc & mask)
    return table


_CRC8 = _crc_table(0x07, 8)
_CRC16 = _crc_table(0x8005, 16)


def _crc8(data: bytes) -> int:
    crc = 0
    for byte in data:
        crc = _CRC8[crc ^ byte]
    return crc


def _crc16(data: bytes) -> int:
    crc = 0
    table = _CRC16
    for byte in data:
        crc = ((crc << 8) & 0xFFFF) ^ table[(crc >> 8) ^ byte]
    return crc


def pcm16(samples: np.ndarray) -> np.ndarray:
    """Float samples within -1 to 1 as 16-bit integers, as the WAV export writes them."""
    pcm: np.ndarray = (np.clip(samples, -1.0, 1.0) * 32767.0).astype(np.int16)
    return pcm


def pcm16_chunks(samples: np.ndarray) -> Iterator[np.ndarray]:
    """:func:`pcm16` of one channel, :data:`CHUNK` samples at a time, in order.

    A writer that takes them one by one never holds a second copy of a long sound. Something is
    always yielded, for no samples one empty chunk.
    """
    flat = np.asarray(samples).reshape(-1)
    for start in range(0, max(len(flat), 1), CHUNK):
        yield pcm16(flat[start : start + CHUNK])


def encode_flac(samples: np.ndarray, sample_rate: int) -> bytes:
    """Mono float samples within -1 to 1 as the bytes of a 16-bit FLAC file.

    Raises:
        ValueError: If the sample rate cannot be written (FLAC allows up to 655,350 Hz).
    """
    if not 0 < sample_rate < 1 << 20:
        raise ValueError(f"FLAC cannot hold a sample rate of {sample_rate}")
    flat = np.asarray(samples).reshape(-1)
    signature = hashlib.md5(usedforsecurity=False)  # of the samples as little-endian integers
    frames = []
    for number, start in enumerate(range(0, len(flat), BLOCK)):
        pcm = pcm16(flat[start : start + BLOCK])  # a block at a time: no copy of the whole
        signature.update(pcm.astype("<i2", copy=False).tobytes())
        frames.append(_frame(pcm.astype(np.int64), number))
    sizes = [len(frame) for frame in frames] or [0]
    info = _stream_info(len(flat), sample_rate, min(sizes), max(sizes), signature.digest())
    return b"".join([b"fLaC", info, *frames])


def _stream_info(count: int, rate: int, smallest: int, largest: int, signature: bytes) -> bytes:
    """The STREAMINFO block, marked as the last block of metadata.

    Every block holds :data:`BLOCK` samples but the last, which the smallest size leaves out.
    """
    packed = (rate << 44) | (0 << 41) | ((BITS - 1) << 36) | count  # one channel
    body = (
        struct.pack(">HH", BLOCK, BLOCK)
        + smallest.to_bytes(3, "big")
        + largest.to_bytes(3, "big")
        + packed.to_bytes(8, "big")
        + signature
    )
    return bytes([0x80]) + len(body).to_bytes(3, "big") + body


class _Bits:
    """Bits gathered as arrays of zeros and ones, packed into bytes at the end."""

    def __init__(self) -> None:
        self.parts: list[np.ndarray] = []

    def add(self, value: int, width: int) -> None:
        if width:
            shifts = np.arange(width - 1, -1, -1, dtype=np.int64)
            self.parts.append(((value >> shifts) & 1).astype(np.uint8))

    def add_signed(self, values: np.ndarray, width: int) -> None:
        """Each value in two's complement, ``width`` bits."""
        if len(values):
            shifts = np.arange(width - 1, -1, -1, dtype=np.int64)
            unsigned = values.astype(np.int64) & ((1 << width) - 1)
            self.parts.append(((unsigned[:, None] >> shifts) & 1).astype(np.uint8).reshape(-1))

    def add_rice(self, folded: np.ndarray, parameter: int) -> None:
        """Rice codes: the quotient in unary (zeros closed by a one), then the low bits."""
        if not len(folded):
            return
        quotients = folded >> parameter
        lengths = quotients + 1 + parameter
        starts = np.concatenate(([0], np.cumsum(lengths)[:-1]))
        bits = np.zeros(int(lengths.sum()), dtype=np.uint8)
        stops = starts + quotients
        bits[stops] = 1
        for bit in range(parameter):
            bits[stops + 1 + bit] = (folded >> (parameter - 1 - bit)) & 1
        self.parts.append(bits)

    def length(self) -> int:
        return sum(len(part) for part in self.parts)

    def pad(self) -> None:
        """Zeros up to the next whole byte."""
        self.add(0, -self.length() % 8)

    def tobytes(self) -> bytes:
        return np.packbits(np.concatenate(self.parts)).tobytes() if self.parts else b""


def _utf8_number(number: int) -> bytes:
    """A frame number as FLAC writes it: in the manner of UTF-8, up to 36 bits."""
    if number < 0x80:
        return bytes([number])
    for length in range(2, 8):
        if number < 1 << (5 * length + 1):
            break
    head = (0xFF00 >> length) & 0xFF
    tail = [0x80 | ((number >> (6 * index)) & 0x3F) for index in range(length - 1)]
    return bytes([head | (number >> (6 * (length - 1))), *tail[::-1]])


def _frame(block: np.ndarray, number: int) -> bytes:
    """One frame: its header, one subframe and the checksum."""
    size_code = 0b1100 if len(block) == BLOCK else 0b0111
    header = bytearray(
        [
            0xFF,
            0xF8,  # sync code, then reserved and fixed block sizes
            (size_code << 4) | 0b0000,  # block size; the sample rate is the STREAMINFO's
            (0b0000 << 4) | (0b100 << 1),  # one channel; 16-bit samples
        ]
    )
    header += _utf8_number(number)
    if size_code == 0b0111:
        header += (len(block) - 1).to_bytes(2, "big")
    header.append(_crc8(bytes(header)))
    bits = _Bits()
    _subframe(bits, block)
    bits.pad()
    frame = bytes(header) + bits.tobytes()
    return frame + _crc16(frame).to_bytes(2, "big")


def _subframe(bits: _Bits, block: np.ndarray) -> None:
    if np.all(block == block[0]):
        bits.add(0b0_000000_0, 8)  # constant
        bits.add_signed(block[:1], BITS)
        return
    order, residual = _best_order(block)
    plan = _rice_plan(residual, len(block), order)
    cost = 8 + order * BITS + plan[0]
    if cost >= 8 + len(block) * BITS:
        bits.add(0b0_000001_0, 8)  # verbatim
        bits.add_signed(block, BITS)
        return
    bits.add(0b0_001000_0 | (order << 1), 8)  # fixed predictor of this order
    bits.add_signed(block[:order], BITS)
    _, partition_order, parameters = plan
    bits.add(0b00, 2)  # Rice codes with four-bit parameters
    bits.add(partition_order, 4)
    folded = _fold(residual)
    at = 0
    size = len(block) >> partition_order
    for index, parameter in enumerate(parameters):
        count = size - order if index == 0 else size
        bits.add(parameter, 4)
        bits.add_rice(folded[at : at + count], parameter)
        at += count


def _best_order(block: np.ndarray) -> tuple[int, np.ndarray]:
    """The fixed predictor whose residual is smallest, and that residual."""
    best: tuple[int, np.ndarray] | None = None
    best_sum = 0
    residual = block
    for order in range(min(_MAX_ORDER, len(block) - 1) + 1):
        if order:
            residual = np.diff(residual)
        total = int(np.abs(residual).sum())
        if best is None or total < best_sum:
            best, best_sum = (order, residual), total
    assert best is not None
    return best


def _fold(residual: np.ndarray) -> np.ndarray:
    """Signed residuals as unsigned numbers: 0, -1, 1, -2, 2 become 0, 1, 2, 3, 4."""
    folded: np.ndarray = np.where(residual >= 0, residual * 2, -residual * 2 - 1).astype(np.int64)
    return folded


def _rice_plan(residual: np.ndarray, size: int, order: int) -> tuple[int, int, list[int]]:
    """The cheapest partitioning: its cost in bits, its order and each partition's parameter.

    With parameter p, Rice codes take for a partition's numbers their sum shifted right by p,
    and p + 1 bits each. Those sums are taken once, over the finest partitions, and added in
    pairs for the coarser ones. For each partition the parameters near the logarithm of its
    mean are weighed.
    """
    finest = 0
    while (
        finest < _MAX_PARTITION_ORDER and not size % (2 << finest) and size >> (finest + 1) > order
    ):
        finest += 1
    padded = np.zeros(size, dtype=np.int64)  # the warm-up samples add nothing to a sum
    padded[order:] = _fold(residual)
    # One row for each parameter, one column for each of the finest partitions.
    sums = (padded >> _PARAMETERS).reshape(len(_PARAMETERS), 1 << finest, -1).sum(axis=2)
    levels = [sums]
    for _ in range(finest):
        sums = sums[:, 0::2] + sums[:, 1::2]
        levels.append(sums)
    best: tuple[int, int, list[int]] | None = None
    for partition_order, sums in enumerate(reversed(levels)):
        parts = 1 << partition_order
        counts = np.full(parts, size >> partition_order)
        counts[0] -= order
        guess = np.log2(np.maximum(sums[0] / counts, 1.0)).astype(np.int64)  # of the mean
        costs = sums + counts * (_PARAMETERS + 1)
        lowest = np.clip(guess - 1, 0, _MAX_RICE)
        costs[(lowest > _PARAMETERS) | (guess + 2 < _PARAMETERS)] = np.iinfo(np.int64).max
        parameters = costs.argmin(axis=0)  # the smallest parameter of equal cost
        cost = 6 + 4 * parts + int(costs[parameters, np.arange(parts)].sum())
        if best is None or cost < best[0]:
            best = (cost, partition_order, parameters.tolist())
    assert best is not None
    return best


__all__ = ["BITS", "BLOCK", "CHUNK", "encode_flac", "pcm16", "pcm16_chunks"]
