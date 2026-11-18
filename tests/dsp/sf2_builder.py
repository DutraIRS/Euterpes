"""A tiny SoundFont 2 file writer, so tests need no real font.

``build_sf2`` writes the RIFF structure a reader expects: one instrument per preset, each zone
pointing at one sample. :func:`sine_sample` makes a looped sine whose cycle fits the loop
exactly, so its pitch is known to the cent.
"""

from __future__ import annotations

import struct
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np

SAMPLE_RATE = 22000
"""The rate of the generated samples."""

CYCLE = 100
"""Samples in one cycle of a generated sine: 220 Hz at ``SAMPLE_RATE``."""

# Generator numbers the builder writes.
KEY_RANGE, VELOCITY_RANGE, ATTACK, RELEASE, SAMPLE_MODES, ROOT_KEY, SAMPLE_ID = (
    43,
    44,
    34,
    38,
    54,
    58,
    53,
)
_INSTRUMENT = 41


@dataclass(frozen=True)
class Sample:
    """A recorded sample. ``loop`` is (start, end) in samples, or None for a one-shot."""

    name: str
    data: np.ndarray
    root_key: int
    rate: int = SAMPLE_RATE
    loop: tuple[int, int] | None = None


@dataclass(frozen=True)
class Zone:
    """Which sample sounds for a key and velocity range."""

    sample: int
    keys: tuple[int, int] = (0, 127)
    velocities: tuple[int, int] = (0, 127)
    extra: dict[int, int] = field(default_factory=dict)


@dataclass(frozen=True)
class Preset:
    """A preset and the zones of its one instrument."""

    name: str
    bank: int
    program: int
    zones: tuple[Zone, ...]


def sine_sample(
    name: str = "sine", root_key: int = 57, amplitude: float = 0.5, cycles_per_loop: int = 10
) -> Sample:
    """A looped 220 Hz sine, at ``root_key``, with the loop on whole cycles."""
    total = CYCLE * (cycles_per_loop + 4)
    wave = amplitude * np.sin(2 * np.pi * np.arange(total) / CYCLE)
    data = np.round(wave * 32767).astype(np.int16)
    return Sample(name, data, root_key, loop=(2 * CYCLE, (2 + cycles_per_loop) * CYCLE))


def _chunk(tag: bytes, body: bytes) -> bytes:
    return tag + struct.pack("<I", len(body)) + body + (b"\0" if len(body) & 1 else b"")


def _name(text: str) -> bytes:
    return text.encode("latin-1")[:19].ljust(20, b"\0")


def _gen(number: int, low: int = 0, high: int = 0) -> bytes:
    return struct.pack("<HBB", number, low, high)


def _gen_signed(number: int, amount: int) -> bytes:
    return struct.pack("<Hh", number, amount)


def _zone_generators(zone: Zone, sample: Sample) -> list[bytes]:
    found = []
    if zone.keys != (0, 127):
        found.append(_gen(KEY_RANGE, *zone.keys))
    if zone.velocities != (0, 127):
        found.append(_gen(VELOCITY_RANGE, *zone.velocities))
    found += [_gen_signed(number, amount) for number, amount in sorted(zone.extra.items())]
    if sample.loop is not None:
        found.append(_gen_signed(SAMPLE_MODES, 1))
    found.append(_gen_signed(ROOT_KEY, sample.root_key))
    found.append(_gen_signed(SAMPLE_ID, zone.sample))
    return found


def build_sf2(samples: list[Sample], presets: list[Preset]) -> bytes:
    """The bytes of a SoundFont 2 file holding the samples and presets."""
    smpl = bytearray()
    headers = bytearray()
    for sample in samples:
        start = len(smpl) // 2
        smpl += sample.data.astype("<i2").tobytes() + bytes(2 * 46)
        end = start + len(sample.data)
        loop = sample.loop or (0, 0)
        headers += _name(sample.name) + struct.pack(
            "<IIIIIBbHH", start, end, start + loop[0], start + loop[1], sample.rate,
            sample.root_key, 0, 0, 1,
        )  # fmt: skip
    headers += _name("EOS") + struct.pack("<IIIIIBbHH", 0, 0, 0, 0, 0, 0, 0, 0, 0)

    phdr, pbag, pgen, inst, ibag, igen = (bytearray() for _ in range(6))
    for index, preset in enumerate(presets):
        phdr += _name(preset.name) + struct.pack(
            "<HHHIII", preset.program, preset.bank, index, 0, 0, 0
        )
        pbag += struct.pack("<HH", len(pgen) // 4, 0)
        pgen += _gen_signed(_INSTRUMENT, index)
        inst += _name(f"{preset.name} inst") + struct.pack("<H", len(ibag) // 4)
        for zone in preset.zones:
            ibag += struct.pack("<HH", len(igen) // 4, 0)
            igen += b"".join(_zone_generators(zone, samples[zone.sample]))
    phdr += _name("EOP") + struct.pack("<HHHIII", 0, 0, len(presets), 0, 0, 0)
    pbag += struct.pack("<HH", len(pgen) // 4, 0)
    pgen += _gen_signed(0, 0)
    inst += _name("EOI") + struct.pack("<H", len(ibag) // 4)
    ibag += struct.pack("<HH", len(igen) // 4, 0)
    igen += _gen_signed(0, 0)

    info = _chunk(b"LIST", b"INFO" + _chunk(b"ifil", struct.pack("<HH", 2, 1)))
    sdta = _chunk(b"LIST", b"sdta" + _chunk(b"smpl", bytes(smpl)))
    modulators = _chunk(b"pmod", bytes(10)), _chunk(b"imod", bytes(10))
    pdta = _chunk(
        b"LIST",
        b"pdta"
        + _chunk(b"phdr", bytes(phdr))
        + _chunk(b"pbag", bytes(pbag))
        + modulators[0]
        + _chunk(b"pgen", bytes(pgen))
        + _chunk(b"inst", bytes(inst))
        + _chunk(b"ibag", bytes(ibag))
        + modulators[1]
        + _chunk(b"igen", bytes(igen))
        + _chunk(b"shdr", bytes(headers)),
    )
    body = b"sfbk" + info + sdta + pdta
    return b"RIFF" + struct.pack("<I", len(body)) + body


def write_sf2(path: Path, samples: list[Sample], presets: list[Preset]) -> Path:
    """Write a font to ``path`` and return the path."""
    path.write_bytes(build_sf2(samples, presets))
    return path


def simple_font(path: Path) -> Path:
    """A font with two presets, each with one looped sine: piano-like 0:0 and "Organ" 0:19."""
    sample = sine_sample()
    return write_sf2(
        path,
        [sample],
        [Preset("Test Piano", 0, 0, (Zone(0),)), Preset("Test Organ", 0, 19, (Zone(0),))],
    )
