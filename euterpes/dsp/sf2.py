"""A reader for SoundFont 2 files: the presets, and the samples each key and velocity plays.

Only the small tables are read when a file is opened (the ``pdta`` list: presets, instruments,
sample headers). The sample data itself stays on disk and each sample is read the first time a
note needs it, then kept in a small cache, so a large file costs little memory.

Supported: key and velocity ranges, root key, tuning, loops, the volume envelope (delay, attack,
hold, decay, sustain, release) and initial attenuation. Modulators, filters, effects and the pan
are read past and ignored.
"""

from __future__ import annotations

import struct
from collections import OrderedDict
from dataclasses import dataclass
from pathlib import Path

import numpy as np

CACHE_BYTES = 64 * 1024 * 1024
"""How many bytes of decoded samples are kept in memory at once. A count of samples would let
a font of long piano samples grow without a bound; a size does not."""

PAD = 4
"""Zeros after a region's samples, for the interpolation to read past its end."""

# Generator numbers.
_START_OFFSET, _END_OFFSET, _LOOP_START_OFFSET, _LOOP_END_OFFSET = 0, 1, 2, 3
_START_COARSE, _END_COARSE, _LOOP_START_COARSE, _LOOP_END_COARSE = 4, 12, 45, 50
_DELAY, _ATTACK, _HOLD, _DECAY, _SUSTAIN, _RELEASE = 33, 34, 35, 36, 37, 38
_INSTRUMENT, _KEY_RANGE, _VELOCITY_RANGE = 41, 43, 44
_ATTENUATION, _COARSE_TUNE, _FINE_TUNE, _SAMPLE_ID = 48, 51, 52, 53
_SAMPLE_MODES, _SCALE_TUNING, _ROOT_KEY = 54, 56, 58

_RANGES = (_KEY_RANGE, _VELOCITY_RANGE)
_ENVELOPE_DEFAULT = -12000  # one millisecond, in timecents
_ROM_SAMPLE = 0x8000  # sample types from here up are in ROM, which a file cannot hold


class SoundfontError(ValueError):
    """The file is not a SoundFont 2 file this reader can use, or is damaged."""


@dataclass(frozen=True, slots=True)
class PresetInfo:
    """One preset: what a program change selects.

    Attributes:
        name: Its name in the file.
        bank: Its bank number.
        program: Its program number, 0 to 127.
        index: Its position in the file's list.
    """

    name: str
    bank: int
    program: int
    index: int


@dataclass(frozen=True, slots=True)
class SampleHeader:
    """One recorded sample, as the file describes it. Positions count samples in ``smpl``."""

    name: str
    start: int
    end: int
    loop_start: int
    loop_end: int
    rate: int
    pitch: int
    correction: int
    kind: int


@dataclass(frozen=True, slots=True)
class Region:
    """What one key and velocity range plays: a sample and how to play it.

    Attributes:
        sample: Index of the sample header.
        key_range: Lowest and highest key, inclusive.
        velocity_range: Lowest and highest velocity, inclusive.
        root_key: The key at which the sample plays at its own pitch.
        cents: Tuning to add, per key as ``scale`` cents, plus this fixed amount.
        scale: Cents per key.
        loops: Whether the loop points are used while the key is held.
        start: First sample played, relative to the header's start.
        loop: Loop start and end, relative to the first sample played.
        length: How many samples there are from start to end.
        delay: Seconds before the note begins.
        attack: Seconds to reach full strength.
        hold: Seconds held at full strength.
        decay: Seconds for a fall of 60 dB.
        sustain: How far, in dB, the held level falls below the peak.
        release: Seconds for a fall of 60 dB after the key is let go.
        attenuation: Constant loss in dB.
    """

    sample: int
    key_range: tuple[int, int]
    velocity_range: tuple[int, int]
    root_key: int
    cents: float
    scale: float
    loops: bool
    start: int
    loop: tuple[int, int]
    length: int
    delay: float
    attack: float
    hold: float
    decay: float
    sustain: float
    release: float
    attenuation: float

    def matches(self, key: int, velocity: int) -> bool:
        """Whether this region plays for the key and velocity."""
        return (
            self.key_range[0] <= key <= self.key_range[1]
            and self.velocity_range[0] <= velocity <= self.velocity_range[1]
        )


_Zone = dict[int, int]


def _seconds(timecents: int) -> float:
    return float(2.0 ** (timecents / 1200.0))


def _text(raw: bytes) -> str:
    return raw.split(b"\0", 1)[0].decode("latin-1").strip()


def _records(data: bytes, size: int) -> list[bytes]:
    return [data[at : at + size] for at in range(0, len(data) - size + 1, size)]


def _generators(
    raw: list[bytes], bags: list[tuple[int, int]], first: int, last: int
) -> list[_Zone]:
    """The generator tables of bags ``first`` up to ``last``, as one dict per zone."""
    zones = []
    for bag in range(first, last):
        low, high = bags[bag][0], bags[bag + 1][0]
        zone: _Zone = {}
        for record in raw[low:high]:
            number, amount = struct.unpack("<Hh", record)
            if number in _RANGES:
                amount = record[2] | (record[3] << 8)  # low byte, then high byte
            zone[number] = amount
        zones.append(zone)
    return zones


class SoundFont:
    """An opened SoundFont 2 file.

    Attributes:
        path: The file.
        presets: Its presets, in file order.
        instruments: The names of its instruments.
    """

    def __init__(self, path: Path) -> None:
        self.path = path
        self._cache: OrderedDict[tuple[int, int, int], np.ndarray] = OrderedDict()
        self._cache_bytes = 0
        try:
            self._open()
        except (struct.error, IndexError, KeyError) as error:
            raise SoundfontError(f"{path.name} is damaged ({error})") from error
        except OSError as error:
            raise SoundfontError(
                f"{path.name} cannot be read: {error.strerror or error}"
            ) from error

    # Opening -------------------------------------------------------------------------------

    def _open(self) -> None:
        with self.path.open("rb") as stream:
            head = stream.read(12)
            if len(head) < 12 or head[:4] != b"RIFF" or head[8:12] != b"sfbk":
                raise SoundfontError(f"{self.path.name} is not a SoundFont 2 file")
            total = min(struct.unpack("<I", head[4:8])[0] + 8, self.path.stat().st_size)
            tables, self._sample_at, self._sample_count = self._scan(stream, total)
        self._sample_headers = [self._header(raw) for raw in _records(tables["shdr"], 46)[:-1]]
        for header in self._sample_headers:
            if not 0 <= header.start <= header.end <= self._sample_count:
                raise SoundfontError(f"{self.path.name} has a sample outside its sample data")
        self._phdr = _records(tables["phdr"], 38)
        self._pbag = [struct.unpack("<HH", raw) for raw in _records(tables["pbag"], 4)]
        self._pgen = _records(tables["pgen"], 4)
        self._inst = _records(tables["inst"], 22)
        self._ibag = [struct.unpack("<HH", raw) for raw in _records(tables["ibag"], 4)]
        self._igen = _records(tables["igen"], 4)
        self.presets = self._preset_list()
        self.instruments = [_text(raw[:20]) for raw in self._inst[:-1]]
        self._regions: dict[int, list[Region]] = {}
        if not self.presets:
            raise SoundfontError(f"{self.path.name} has no presets")
        self._check_references()

    def _check_references(self) -> None:
        """Refuse a file that names an instrument or a sample it does not hold.

        The zones are otherwise read only when a note first needs them, which is too late to say
        that the file is damaged: it has been chosen by then.
        """
        named: set[int] = set()
        for index in range(len(self.presets)):
            named.update(
                zone[_INSTRUMENT] for zone in self._preset_zones(index) if _INSTRUMENT in zone
            )
        for instrument in sorted(named):
            if not 0 <= instrument < len(self._inst) - 1:
                raise SoundfontError(
                    f"{self.path.name} is damaged: a preset names a missing instrument"
                    f" ({instrument})"
                )
            for zone in self._instrument_zones(instrument):
                sample = zone.get(_SAMPLE_ID)
                if sample is not None and not 0 <= sample < len(self._sample_headers):
                    raise SoundfontError(
                        f"{self.path.name} is damaged: an instrument names a missing sample"
                        f" ({sample})"
                    )

    def _preset_zones(self, index: int) -> list[_Zone]:
        first = struct.unpack("<H", self._phdr[index][24:26])[0]
        last = struct.unpack("<H", self._phdr[index + 1][24:26])[0]
        return _generators(self._pgen, self._pbag, first, last)

    def _instrument_zones(self, instrument: int) -> list[_Zone]:
        first = struct.unpack("<H", self._inst[instrument][20:22])[0]
        last = struct.unpack("<H", self._inst[instrument + 1][20:22])[0]
        return _generators(self._igen, self._ibag, first, last)

    @staticmethod
    def _scan(stream, total: int):  # type: ignore[no-untyped-def]
        """Walk the chunks, keeping the tables and where the sample data is."""
        tables: dict[str, bytes] = {}
        sample_at, sample_count = 0, 0
        position = 12
        while position + 8 <= total:
            stream.seek(position)
            name, size = struct.unpack("<4sI", stream.read(8))
            if name == b"LIST":
                kind = stream.read(4)
                inner = position + 12
                while inner + 8 <= min(position + 8 + size, total):
                    stream.seek(inner)
                    tag, length = struct.unpack("<4sI", stream.read(8))
                    if inner + 8 + length > total:
                        raise SoundfontError("the file ends in the middle of a chunk")
                    if kind == b"sdta" and tag == b"smpl":
                        sample_at, sample_count = inner + 8, length // 2
                    elif kind == b"pdta":
                        tables[tag.decode("latin-1")] = stream.read(length)
                    inner += 8 + length + (length & 1)
            position += 8 + size + (size & 1)
        missing = [
            t for t in ("phdr", "pbag", "pgen", "inst", "ibag", "igen", "shdr") if t not in tables
        ]
        if missing or not sample_count:
            raise SoundfontError("the file has no " + (missing[0] if missing else "sample data"))
        return tables, sample_at, sample_count

    @staticmethod
    def _header(raw: bytes) -> SampleHeader:
        start, end, loop_start, loop_end, rate, pitch, correction = struct.unpack(
            "<IIIIIBb", raw[20:42]
        )
        kind = struct.unpack("<H", raw[44:46])[0]
        return SampleHeader(
            _text(raw[:20]), start, end, loop_start, loop_end, rate, pitch, correction, kind
        )

    def _preset_list(self) -> list[PresetInfo]:
        found = []
        for index, raw in enumerate(self._phdr[:-1]):
            program, bank = struct.unpack("<HH", raw[20:24])
            found.append(PresetInfo(_text(raw[:20]), bank, program, index))
        return found

    # Presets and regions -------------------------------------------------------------------

    def find_preset(self, bank: int, program: int) -> PresetInfo | None:
        """The preset with this bank and program, or None."""
        return next((p for p in self.presets if (p.bank, p.program) == (bank, program)), None)

    def regions(self, preset: PresetInfo) -> list[Region]:
        """Every region of a preset: its instruments' zones with the preset's own zones applied."""
        if preset.index not in self._regions:
            try:
                self._regions[preset.index] = self._build_regions(preset.index)
            except (struct.error, IndexError, KeyError) as error:
                # Read only now, when a note first needs it: damage here is still damage.
                raise SoundfontError(f"{self.path.name} is damaged ({error})") from error
        return self._regions[preset.index]

    def find(self, preset: PresetInfo, key: int, velocity: int) -> list[Region]:
        """The regions that sound for a key and velocity."""
        return [region for region in self.regions(preset) if region.matches(key, velocity)]

    def _build_regions(self, index: int) -> list[Region]:
        global_zone: _Zone = {}
        regions: list[Region] = []
        for position, zone in enumerate(self._preset_zones(index)):
            if _INSTRUMENT not in zone:
                if position == 0:
                    global_zone = zone
                continue
            merged = {**global_zone, **zone}
            regions += self._instrument_regions(merged[_INSTRUMENT], merged)
        return regions

    def _instrument_regions(self, instrument: int, preset_zone: _Zone) -> list[Region]:
        global_zone: _Zone = {}
        regions = []
        for position, zone in enumerate(self._instrument_zones(instrument)):
            if _SAMPLE_ID not in zone:
                if position == 0:
                    global_zone = zone
                continue
            region = self._region({**global_zone, **zone}, preset_zone)
            if region is not None:
                regions.append(region)
        return regions

    def _region(self, zone: _Zone, preset_zone: _Zone) -> Region | None:
        sample = zone[_SAMPLE_ID]  # checked when the file was opened, as the instrument was
        header = self._sample_headers[sample]
        keys = _intersect(zone.get(_KEY_RANGE, 0x7F00), preset_zone.get(_KEY_RANGE, 0x7F00))
        velocities = _intersect(
            zone.get(_VELOCITY_RANGE, 0x7F00), preset_zone.get(_VELOCITY_RANGE, 0x7F00)
        )
        if keys is None or velocities is None or header.kind >= _ROM_SAMPLE:
            return None

        def gen(number: int, default: int = 0) -> int:
            return zone.get(number, default) + (
                preset_zone.get(number, 0) if number in _ADDITIVE else 0
            )

        begin = gen(_START_OFFSET) + 32768 * gen(_START_COARSE)
        end = header.end - header.start + gen(_END_OFFSET) + 32768 * gen(_END_COARSE)
        length = max(min(end, header.end - header.start) - begin, 0)
        if length < 2:
            return None
        loop_start = header.loop_start - header.start - begin + gen(_LOOP_START_OFFSET)
        loop_end = header.loop_end - header.start - begin + gen(_LOOP_END_OFFSET)
        loop_start += 32768 * gen(_LOOP_START_COARSE)
        loop_end += 32768 * gen(_LOOP_END_COARSE)
        loops = zone.get(_SAMPLE_MODES, 0) & 3 in (1, 3) and 0 <= loop_start < loop_end <= length
        root = zone.get(_ROOT_KEY, -1)
        if root < 0:
            root = header.pitch if header.pitch < 128 else 60
        return Region(
            sample=sample,
            key_range=keys,
            velocity_range=velocities,
            root_key=root,
            cents=gen(_COARSE_TUNE) * 100.0 + gen(_FINE_TUNE) + header.correction,
            scale=float(zone.get(_SCALE_TUNING, 100)),
            loops=loops,
            start=begin,
            loop=(loop_start, loop_end) if loops else (0, 0),
            length=length,
            delay=_seconds(gen(_DELAY, _ENVELOPE_DEFAULT)),
            attack=max(_seconds(gen(_ATTACK, _ENVELOPE_DEFAULT)), 0.001),
            hold=_seconds(gen(_HOLD, _ENVELOPE_DEFAULT)),
            decay=max(_seconds(gen(_DECAY, _ENVELOPE_DEFAULT)), 0.001),
            sustain=min(max(gen(_SUSTAIN), 0), 1440) / 10.0,
            release=max(_seconds(gen(_RELEASE, _ENVELOPE_DEFAULT)), 0.01),
            attenuation=min(max(gen(_ATTENUATION), 0), 1440) / 10.0,
        )

    # Sample data ---------------------------------------------------------------------------

    def rate_of(self, region: Region) -> int:
        """The sample rate of a region's sample, in hertz."""
        return max(self._sample_headers[region.sample].rate, 1)

    def samples(self, region: Region) -> np.ndarray:
        """The region's samples as float32 within -1 to 1, followed by ``PAD`` zeros.

        Read from disk on first use and then shared by every note that plays the region, so a
        note copies nothing. The array must not be changed.

        Raises:
            SoundfontError: If the sample data cannot be read.
        """
        key = (region.sample, region.start, region.length)
        if key not in self._cache:
            header = self._sample_headers[region.sample]
            try:
                raw = np.fromfile(
                    self.path,
                    dtype="<i2",
                    count=region.length,
                    offset=self._sample_at + 2 * (header.start + region.start),
                )
            except OSError as error:
                raise SoundfontError(f"{self.path.name} cannot be read: {error}") from error
            if len(raw) != region.length:
                raise SoundfontError(f"{self.path.name} ends before its sample data does")
            wave = np.zeros(region.length + PAD, dtype=np.float32)
            wave[: region.length] = raw
            wave[: region.length] *= 1.0 / 32768.0
            self._cache[key] = wave
            self._cache_bytes += wave.nbytes
            while self._cache_bytes > CACHE_BYTES and len(self._cache) > 1:
                _, dropped = self._cache.popitem(last=False)
                self._cache_bytes -= dropped.nbytes
        self._cache.move_to_end(key)
        return self._cache[key]


_ADDITIVE = frozenset(
    (_COARSE_TUNE, _FINE_TUNE, _ATTENUATION, _DELAY, _ATTACK, _HOLD, _DECAY, _SUSTAIN, _RELEASE)
)


def _intersect(low_high: int, other: int) -> tuple[int, int] | None:
    """Two packed ranges (low in the low byte) as the range they share, or None."""
    low = max(low_high & 0xFF, other & 0xFF)
    high = min((low_high >> 8) & 0xFF, (other >> 8) & 0xFF)
    return (low, high) if low <= high else None
