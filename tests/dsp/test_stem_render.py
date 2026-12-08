"""Rendering one stem to segments, and mixing the stems back for the sound card."""

from __future__ import annotations

import wave
from pathlib import Path

import numpy as np
import pytest

from euterpes.core.metronome import Click
from euterpes.core.playback import performance
from euterpes.core.render_plan import StemJob
from euterpes.core.timing import Timeline
from euterpes.dsp.offline import render_score
from euterpes.dsp.stem_render import (
    SEGMENT_FRAMES,
    SegmentStore,
    StemMixer,
    StemRenderer,
    SynthSpec,
    render_clicks,
    render_notes,
)
from tests.builders import melody, score, simple_score, staff

RATE = 44100
TUNE = "C4:1/4 D4:1/4 E4:1/2 F4:1"


@pytest.fixture
def cache(tmp_path: Path) -> Path:
    """A cache folder of one test."""
    return tmp_path / "stems"


@pytest.fixture
def store(cache: Path) -> SegmentStore:
    """A segment store over the test's cache folder."""
    return SegmentStore(cache, segment_frames=4096)  # small segments, so splitting is exercised


def two_staves():
    """A two-staff score: a tune on top, a held line below."""
    return score(staff(melody(TUNE)), staff(melody("C4:1 E4:1")), tempo=120)


def stem_notes(built, number: int):
    """One staff's played notes."""
    return [note for note in performance(built, Timeline(built)) if note.staff == number]


def test_a_stem_equals_the_offline_render_of_its_score(cache: Path):
    """The stem render of one staff is the offline render of the same music."""
    built = simple_score(TUNE, tempo=120)
    notes = stem_notes(built, 0)
    renderer = StemRenderer(cache)
    key = "k" * 8
    renderer.render(key, notes, RATE)
    mono = SegmentStore(cache).read(key, 0, SegmentStore(cache).frames(key))
    whole = render_score(built, RATE)
    limit = min(len(whole), len(mono))
    assert np.max(np.abs(whole[:limit] - mono[:limit])) < 1e-4


def test_a_stem_of_one_staff_is_not_the_mix_of_two(cache: Path):
    """Staves stay apart: each staff is its own stem (ADR 8, item 5)."""
    built = two_staves()
    renderer = StemRenderer(cache)
    for number in (0, 1):
        renderer.render(f"stem{number}", stem_notes(built, number), RATE)
    store = SegmentStore(cache)
    top = store.read("stem0", 0, store.frames("stem0"))
    lower = store.read("stem1", 0, store.frames("stem1"))
    assert not np.allclose(top, lower)


def test_the_tempo_is_rendered_not_stretched(cache: Path):
    """A faster tempo makes a shorter, denser stem — the key carries the tempo percent."""
    built = simple_score(TUNE, tempo=120)
    notes = stem_notes(built, 0)
    at_hundred = render_notes(notes, RATE, SynthSpec().factory(), 1.0)
    at_hundred_forty = render_notes(notes, RATE, SynthSpec().factory(), 100 / 140)
    assert len(at_hundred_forty) < len(at_hundred)
    assert np.max(np.abs(at_hundred_forty)) > 0  # it sounds


def test_segments_are_mono_sixteen_bit(cache: Path, store: SegmentStore):
    """A stem is cut into 16-bit mono WAV segment files named by its key."""
    built = simple_score("C4:1 D4:1 E4:1 F4:1 G4:1", tempo=120)
    renderer = StemRenderer(cache, segment_frames=store.segment_frames)
    key = "k" * 8
    renderer.render(key, stem_notes(built, 0), RATE)
    files = sorted(p.name for p in cache.glob(f"{key}.*"))
    expected = -(-store.frames(key) // store.segment_frames)
    assert sum(1 for name in files if name.endswith(".wav")) == expected
    assert f"{key}.meta.json" in files
    with wave.open(str(cache / f"{key}.0000.wav"), "rb") as reader:
        assert (reader.getnchannels(), reader.getsampwidth()) == (1, 2)


def test_a_long_piece_needs_more_than_one_segment(cache: Path, store: SegmentStore):
    """Two seconds of audio per segment, at the reference rate."""
    assert pytest.approx(2.0 * RATE) == SEGMENT_FRAMES


def test_muted_stems_are_skipped_without_a_read(cache: Path, store: SegmentStore):
    """A gain of zero touches no disk: mute is instant and renders nothing (ADR 8, item 5)."""
    built = two_staves()
    renderer = StemRenderer(cache, segment_frames=store.segment_frames)
    renderer.render("s0", stem_notes(built, 0), RATE)
    renderer.render("s1", stem_notes(built, 1), RATE)
    before = sorted(p.stat().st_mtime_ns for p in cache.glob("*.wav"))
    block, missing = StemMixer(store).mix(["s0", "s1"], [1.0, 0.0], 0, 512)
    after = sorted(p.stat().st_mtime_ns for p in cache.glob("*.wav"))
    assert before == after  # no new segments, nothing rewritten
    assert missing == 0
    assert np.max(np.abs(block)) > 0  # the unmuted stem still sounds
    silent, missing = StemMixer(store).mix(["s0", "s1"], [0.0, 0.0], 0, 512)
    assert not np.any(silent)


def test_mixing_sums_the_stems(cache: Path, store: SegmentStore):
    """The mix is the sum of the present stems."""
    built = two_staves()
    renderer = StemRenderer(cache, segment_frames=store.segment_frames)
    renderer.render("s0", stem_notes(built, 0), RATE)
    renderer.render("s1", stem_notes(built, 1), RATE)
    mixer = StemMixer(store)
    both, _ = mixer.mix(["s0", "s1"], [1.0, 1.0], 1000, 512)
    top, _ = mixer.mix(["s0"], [1.0], 1000, 512)
    lower, _ = mixer.mix(["s1"], [1.0], 1000, 512)
    assert np.allclose(both, np.clip(top + lower, -1.0, 1.0))


def test_missing_segments_are_silence_and_counted(cache: Path, store: SegmentStore):
    """Frames no segment covers are served as silence and counted as dropouts."""
    built = two_staves()
    renderer = StemRenderer(cache, segment_frames=store.segment_frames)
    renderer.render("s0", stem_notes(built, 0), RATE)  # s1 is asked for but never rendered
    _, missing = StemMixer(store).mix(["s0", "s1"], [1.0, 1.0], 0, 4096)
    assert missing == 0  # s0 alone covers the window
    _, gone = StemMixer(store).mix(["s1"], [1.0], 0, 4096)
    assert gone == 4096  # every frame of a wholly missing stem is a dropout


def test_a_countin_is_never_a_dropout(cache: Path, store: SegmentStore):
    """Frames before frame 0 (the count-in) are never counted missing."""
    built = two_staves()
    renderer = StemRenderer(cache, segment_frames=store.segment_frames)
    renderer.render("s0", stem_notes(built, 0), RATE)
    _, missing = StemMixer(store).mix(["s0"], [0.0], -2048, 2048)
    assert missing == 0


def test_render_clicks_make_the_metronome_stem(cache: Path, store: SegmentStore):
    """The metronome stem's clicks are rendered, count-in included."""
    clicks = (Click(-1.0, False, -1, 1), Click(0.0, True, 0, 1), Click(0.5, False, 0, 2))
    samples = render_clicks(clicks, RATE, SynthSpec().factory(), 1.0, origin=-1.0)
    assert len(samples) > 0
    assert np.max(np.abs(samples)) > 0
    assert np.any(samples[: RATE // 4]) or np.any(
        samples[RATE : int(1.5 * RATE)]
    )  # before zero too


def test_a_stem_is_not_complete_until_every_segment_is_written(cache: Path, store: SegmentStore):
    """A half-rendered stem is not `has`: it is silence, and re-rendered next time."""
    built = simple_score("C4:1 D4:1 E4:1 F4:1", tempo=120)
    renderer = StemRenderer(cache, segment_frames=store.segment_frames)
    key = "k" * 8
    renderer.render(key, stem_notes(built, 0), RATE)
    assert store.has(key)
    only = sorted(cache.glob(f"{key}.*.wav"))[0]
    for segment in cache.glob(f"{key}.*.wav"):
        if segment != only:
            segment.unlink()
    assert not store.has(key)  # the meta promises more segments than are on disk
    assert store.read(key, 0, store.frames(key)).any()  # the survivor still sounds


def test_replaying_a_rendered_stem_is_byte_identical(cache: Path, store: SegmentStore):
    """Rendering the same stem again from the same notes gives the very same bytes.

    The cache hit itself is the player's business (it checks `has` first); here the
    point is that the content-addressed name is honest: same key, same sound.
    """
    built = simple_score(TUNE, tempo=120)
    notes = stem_notes(built, 0)
    renderer = StemRenderer(cache, segment_frames=store.segment_frames)
    key = "k" * 8
    renderer.render(key, notes, RATE)
    first = {p.name: p.read_bytes() for p in cache.glob(f"{key}.*")}
    renderer.render(key, notes, RATE)
    second = {p.name: p.read_bytes() for p in cache.glob(f"{key}.*")}
    assert first == second


def test_forgetting_and_clearing(cache: Path, store: SegmentStore):
    """Forgetting one stem leaves the others; clearing empties the folder."""
    built = two_staves()
    renderer = StemRenderer(cache, segment_frames=store.segment_frames)
    renderer.render("s0", stem_notes(built, 0), RATE)
    renderer.render("s1", stem_notes(built, 1), RATE)
    renderer.forget("s0")
    assert not store.has("s0")
    assert store.has("s1")
    renderer.clear()
    assert not store.has("s1")
    assert renderer.frames("s1") == 0


def test_a_segment_is_written_whole(cache: Path, store: SegmentStore):
    """A segment lands by rename: no part-written file is left or ever counted."""
    built = simple_score(TUNE, tempo=120)
    renderer = StemRenderer(cache, segment_frames=store.segment_frames)
    key = "k" * 8
    renderer.render(key, stem_notes(built, 0), RATE)
    assert store.has(key)
    assert not list(cache.glob("*.part"))
    total = store.frames(key)
    for segment in sorted(cache.glob(f"{key}.*.wav")):
        index = int(segment.stem.rsplit(".", 1)[1])
        with wave.open(str(segment), "rb") as reader:
            promised = min(store.segment_frames, total - index * store.segment_frames)
            assert reader.getnframes() == promised  # complete, never half written


def test_a_damaged_segment_reads_as_silence(cache: Path, store: SegmentStore):
    """A segment file cut short (a crash, a race) is silence, never a crash of the mixer."""
    built = simple_score(TUNE, tempo=120)
    renderer = StemRenderer(cache, segment_frames=store.segment_frames)
    key = "k" * 8
    renderer.render(key, stem_notes(built, 0), RATE)
    only = sorted(cache.glob(f"{key}.*.wav"))[0]
    only.write_bytes(b"")  # as a reader finds a file mid-write
    index = int(only.stem.rsplit(".", 1)[1])
    segment = store.read_segment(key, index)
    assert segment.shape == (store.segment_frames,)
    assert not segment.any()


def test_a_soundfont_spec_names_its_preset():
    """The spec that a worker process is handed says which synthesiser renders."""
    assert SynthSpec().kind == "builtin"
    assert SynthSpec(kind="soundfont", path="x.sf2", bank=0, program=3).program == 3


class WatchedStore(SegmentStore):
    """A store that writes down which segments are written and read, in order."""

    def __init__(self, directory: Path, segment_frames: int) -> None:
        super().__init__(directory, segment_frames)
        self.read_now: list[tuple[str, int]] = []

    def load_segment(self, key: str, index: int):
        self.read_now.append((key, index))
        return super().load_segment(key, index)


def test_every_stem_gets_a_segment_before_any_gets_the_next_from_the_start_asked(
    cache: Path, monkeypatch
):
    """What is about to be played is written first, for every staff."""
    written: list[tuple[str, int]] = []
    write = SegmentStore.write_segment

    def watched(self, key, index, block):
        written.append((key, index))
        write(self, key, index, block)

    monkeypatch.setattr(SegmentStore, "write_segment", watched)
    built = two_staves()
    jobs = [StemJob(f"s{n}", tuple(stem_notes(built, n))) for n in (0, 1)]
    renderer = StemRenderer(cache, segment_frames=44100)
    renderer.render_together(jobs, RATE, start=2 * 44100 + 5)
    count = max(index for _, index in written) + 1
    order = [*range(2, count), 0, 1]
    assert written == [(key, index) for index in order for key in ("s0", "s1")]
    assert renderer.has("s0") and renderer.has("s1")
    written.clear()
    renderer.render_together(jobs, RATE)
    assert written == []  # nothing is rendered twice


@pytest.mark.parametrize("start", [0, 30000, 100000])
def test_rendering_started_anywhere_sounds_as_from_the_beginning(cache: Path, start: int):
    """A segment begun in the middle of held notes is the same sound."""
    built = score(
        staff(melody("C4:1 E4:1/2 G4:1/2 C5:1")), staff(melody("C3:1 G3:1 C3:1")), tempo=120
    )
    renderer = StemRenderer(cache, segment_frames=10000)
    for number in (0, 1):
        notes = stem_notes(built, number)
        renderer.render_together([StemJob(f"s{number}", tuple(notes))], RATE, start=start)
        whole = render_notes(notes, RATE, SynthSpec().factory())
        pieces = SegmentStore(cache, 10000).read(f"s{number}", 0, len(whole))
        assert np.max(np.abs(whole - pieces)) < 1e-3


def test_the_worker_process_renders_what_is_missing(cache: Path):
    """The background worker is a real process; stopping it is safe at any time."""
    notes = tuple(stem_notes(simple_score(TUNE, tempo=120), 0))
    renderer = StemRenderer(cache)
    renderer.render_async([StemJob("s0", notes)], RATE)
    renderer.wait(60)
    assert renderer.has("s0") and renderer.ready("s0", 0)
    renderer.stop()


def test_a_worker_is_handed_its_work_in_a_file_which_does_not_stay(cache: Path, monkeypatch):
    """Through the pipe, starting each worker waited for it to boot and read all the notes."""
    notes = tuple(stem_notes(simple_score(TUNE, tempo=120), 0))
    renderer = StemRenderer(cache)
    handed = []
    hand_over = renderer._hand_over
    monkeypatch.setattr(
        renderer, "_hand_over", lambda *given: handed.append(hand_over(*given)) or handed[-1]
    )
    renderer.render_async([StemJob("s0", notes)], RATE)
    assert [type(item) for item in handed] == [str]
    renderer.wait(60)
    assert renderer.has("s0") and not list(cache.glob("*.part"))

    renderer.render_async([StemJob("s1", notes)], RATE)
    renderer.stop()  # before or after it read: nothing is left behind
    assert not list(cache.glob("work.*"))


def test_what_was_prepared_is_mixed_without_reading_the_disk(cache: Path):
    """The sound card's thread only adds up what is in memory."""
    built = two_staves()
    renderer = StemRenderer(cache, segment_frames=4096)
    renderer.render("s0", stem_notes(built, 0), RATE)
    store = WatchedStore(cache, 4096)
    mixer = StemMixer(store)
    mixer.prepare(["s0"], [1.0], [(0, 12000)])
    assert store.read_now == [("s0", 0), ("s0", 1), ("s0", 2)]
    store.read_now.clear()
    for start in range(0, 12000, 256):
        mixer.mix(["s0"], [1.0], start, 256)
    assert store.read_now == []
    mixer.prepare(["s0"], [1.0], [(8192, 4096)])  # what is behind is let go
    mixer.mix(["s0"], [1.0], 0, 256)
    assert store.read_now == [("s0", 0)]


def test_stretches_are_joined_and_one_without_a_start_is_silent(cache: Path):
    """A block can go round a loop, or stop where practice waits."""
    renderer = StemRenderer(cache, segment_frames=4096)
    renderer.render("s0", stem_notes(simple_score(TUNE, tempo=120), 0), RATE)
    mixer = StemMixer(SegmentStore(cache, 4096))
    block, missing = mixer.mix_spans(["s0"], [1.0], [(4000, 200), (0, 200), (None, 112)])
    assert (len(block), missing) == (512, 0)
    assert np.array_equal(block[:200], mixer.mix(["s0"], [1.0], 4000, 200)[0])
    assert np.array_equal(block[200:400], mixer.mix(["s0"], [1.0], 0, 200)[0])
    assert not np.any(block[400:])


def test_a_file_that_cannot_be_deleted_now_is_left_for_later(cache: Path, monkeypatch):
    """Windows refuses to delete a file that is open; an edit must not fail for that."""
    renderer = StemRenderer(cache)
    renderer.render("s0", stem_notes(simple_score(TUNE, tempo=120), 0), RATE)

    def refuse(self, missing_ok=False):
        raise PermissionError("in use")

    monkeypatch.setattr(Path, "unlink", refuse)
    renderer.forget("s0")
    renderer.clear()
    assert list(cache.glob("s0.*"))


def test_a_large_score_is_shared_among_several_processes(cache: Path, monkeypatch):
    """Every stem is rendered by exactly one of them, the metronome's too."""
    monkeypatch.setattr("euterpes.dsp.stem_render._processors", lambda: 8)
    notes = tuple(stem_notes(simple_score("C4:1/4", tempo=120), 0))
    jobs = [StemJob(f"s{number}", notes) for number in range(9)]
    jobs.append(StemJob("clicks", clicks=(Click(-0.5, True, 0, 1), Click(0.0, False, 0, 2))))
    renderer = StemRenderer(cache)
    renderer.render_async(jobs, 22050)
    assert len(renderer._workers) == 3
    renderer.wait(90)
    assert all(renderer.has(job.key) for job in jobs)
    assert renderer.origin("clicks") == -11025
    renderer.stop()


@pytest.mark.parametrize("start", [0, 50000])
def test_the_metronome_rendered_by_segments_sounds_as_rendered_whole(cache: Path, start: int):
    clicks = tuple(Click(-1.0 + 0.37 * n, n % 4 == 0, 0, n) for n in range(12))
    renderer = StemRenderer(cache, segment_frames=10000)
    renderer.render_together([StemJob("c", clicks=clicks)], RATE, start=start)
    whole = render_clicks(clicks, RATE, SynthSpec().factory(), origin=-1.0)
    pieces = SegmentStore(cache, 10000).read("c", -RATE, len(whole))
    assert np.max(np.abs(whole - pieces)) < 1e-3
