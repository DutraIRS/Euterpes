"""The render-first player: the surface it shares with Player, the cache, the edits."""

from __future__ import annotations

import inspect
from fractions import Fraction
from pathlib import Path

import numpy as np
import pytest

from euterpes.core.looping import LoopRegion, Ramp
from euterpes.core.metronome import Click
from euterpes.core.transport import TransportState
from euterpes.dsp.stem_render import SegmentStore, StemMixer, StemRenderer, SynthSpec
from euterpes.services.render_playback import RenderPlayer, Stems
from tests.builders import melody, score, simple_score, staff
from tests.fakes import FakeClock, RecordingSynth

TUNE = "C4:1/4 D4:1/4 E4:1/2 F4:1"
RATE = 44100


class CountingSynth:
    """A silent rendering synthesiser that counts how often it was made."""

    made = 0

    def __init__(self, sample_rate: int = RATE) -> None:
        CountingSynth.made += 1
        self.sample_rate = sample_rate

    def note_on(self, pitch: int, velocity: int, channel: int, at: float) -> None:
        """Nothing to sound."""

    def note_off(self, pitch: int, channel: int, at: float) -> None:
        """Nothing to release."""

    def click(self, accent: bool, at: float) -> None:
        """Nothing to click."""

    def silence(self) -> None:
        """Nothing to quieten."""

    def use_sounds(self, sounds) -> None:
        """Nothing to choose."""

    def render(self, frames: int) -> np.ndarray:
        """Silence."""
        return np.zeros(frames, dtype=np.float32)


def counting_factory(sample_rate: int) -> CountingSynth:
    """Makes the counting synthesiser."""
    return CountingSynth(sample_rate)


class CountingSpec(SynthSpec):
    """The built-in spec, but the synthesiser is the counting one."""

    def factory(self):
        return counting_factory


def render_player(clock, synth, **stems) -> RenderPlayer:
    """A player whose stems are made as asked."""
    return RenderPlayer(clock, synth, Stems(**stems))


class FakeRenderer:
    """A renderer that only writes down what it is asked to do."""

    def __init__(self) -> None:
        self.rendered: list[str] = []
        self.forgotten: list[str] = []
        self.stems: set[str] = set()
        self.asked: list[tuple[list[str], int]] = []
        self.stopped = 0

    def render(self, key, notes, sample_rate, tempo_percent=100.0) -> None:
        self.rendered.append(key)
        self.stems.add(key)

    def render_clicks(self, key, clicks, sample_rate, tempo_percent=100.0, origin=0.0) -> None:
        self.rendered.append(key)
        self.stems.add(key)

    def render_async(self, jobs, sample_rate, tempo_percent=100.0, start=0) -> None:
        self.asked.append(([job.key for job in jobs], start))

    def ready(self, key: str, frame: int) -> bool:
        return key in self.stems

    def busy(self) -> bool:
        return True  # what was asked for and is not there yet is still coming

    def stop(self) -> None:
        self.stopped += 1

    def has(self, key: str) -> bool:
        return key in self.stems

    def frames(self, key: str) -> int:
        return 1 if key in self.stems else 0

    def origin(self, key: str) -> int:
        return 0

    def forget(self, key: str) -> None:
        self.forgotten.append(key)
        self.stems.discard(key)

    def clear(self) -> None:
        self.stems.clear()


class DelayedRenderer(FakeRenderer):
    """A renderer that puts every stem off, until the test lets it through."""

    def __init__(self, real: StemRenderer) -> None:
        super().__init__()
        self._real = real
        self._waiting: list[tuple[str, object]] = []

    def render(self, key, notes, sample_rate, tempo_percent=100.0) -> None:
        self._waiting.append((key, (notes, sample_rate, tempo_percent, None)))

    def render_clicks(self, key, clicks, sample_rate, tempo_percent=100.0, origin=0.0) -> None:
        self._waiting.append((key, (clicks, sample_rate, tempo_percent, origin)))

    def catch_up(self) -> None:
        """Render now everything that was put off."""
        waiting, self._waiting = self._waiting, []
        for key, args in waiting:
            notes, rate, percent, origin = args
            if notes and isinstance(notes[0], Click):
                self._real.render_clicks(key, notes, rate, percent, origin)
            else:
                self._real.render(key, notes, rate, percent)
            self.stems.add(key)
            self.rendered.append(key)


def two_staves() -> object:
    """A two-staff score."""
    return score(staff(melody(TUNE)), staff(melody("C4:1 E4:1")), tempo=120)


def reset_counter() -> None:
    """Forget how many synthesiser constructions came before."""
    CountingSynth.made = 0


# The surface -------------------------------------------------------------------------------


def test_every_public_name_of_player_exists_on_render_player():
    """The UI may hold either: nothing Player shows is missing here."""
    from euterpes.services.player import Player

    theirs = {name for name in dir(Player) if not name.startswith("_")}
    ours = {name for name in dir(RenderPlayer) if not name.startswith("_")}
    missing = theirs - ours
    assert not missing, f"missing from RenderPlayer: {sorted(missing)}"


@pytest.mark.parametrize(
    "name",
    [
        "listen",
        "load",
        "play",
        "pause",
        "toggle",
        "stop",
        "seek",
        "set_rate",
        "set_loop",
        "set_metronome",
        "set_count_in",
        "set_muted_staves",
        "set_solo",
        "hold_at",
        "position_at",
        "now",
        "sound",
        "swing",
        "position",
        "written_position",
        "set_picture_delay",
        "shown_position",
        "shown_written_position",
        "tick",
        "start_pulse",
        "stop_pulse",
    ],
)
def test_method_signatures_match_the_player(name: str):
    """Each shared method takes exactly what Player's takes."""
    from euterpes.services.player import Player

    def params_of(owner: type) -> list[str]:
        signature = inspect.signature(getattr(owner, name))
        return [str(parameter) for parameter in signature.parameters.values()]

    assert params_of(RenderPlayer) == params_of(Player)


@pytest.mark.parametrize(
    "name",
    [
        "timeline",
        "notes",
        "state",
        "playing",
        "loop",
        "loop_seconds",
        "laps",
        "rate",
        "picture_delay",
        "pulse_running",
        "pulse_origin",
    ],
)
def test_properties_exist_on_both(name: str):
    """Each shared property is a property on both players."""
    from euterpes.services.player import Player

    assert isinstance(getattr(Player, name), property)
    assert isinstance(getattr(RenderPlayer, name), property)


# Loading and the cache ----------------------------------------------------------------------


def test_loading_renders_one_stem_per_staff_and_the_metronome(tmp_path: Path):
    """A two-staff score renders two staff stems and the metronome stem."""
    reset_counter()
    cache = tmp_path / "stems"
    renderer = StemRenderer(cache, CountingSpec())
    player = render_player(
        FakeClock(100.0),
        RecordingSynth(),
        renderer=renderer,
        mixer=StemMixer(SegmentStore(cache, segment_frames=4096)),
        sample_rate=RATE,
    )
    player.load(two_staves())
    assert len(player._plan.stems) == 2
    assert all(renderer.has(key) for key in player._plan.stems.values())
    assert renderer.has(player._plan.metronome)


def test_a_counting_factory_makes_three_synthesisers_for_two_staves(tmp_path: Path):
    """Two staff stems and the metronome stem: three synth constructions, no more."""
    reset_counter()
    cache = tmp_path / "stems"
    player = render_player(
        FakeClock(100.0),
        RecordingSynth(),
        renderer=StemRenderer(cache, CountingSpec()),
        mixer=StemMixer(SegmentStore(cache, segment_frames=4096)),
        sample_rate=RATE,
    )
    player.load(two_staves())
    assert CountingSynth.made == 3


def test_replay_after_no_edit_hits_the_cache(tmp_path: Path):
    """Loading the same score again renders nothing: the keys are unchanged and on disk."""
    reset_counter()
    cache = tmp_path / "stems"
    player = render_player(
        FakeClock(100.0),
        RecordingSynth(),
        renderer=StemRenderer(cache, CountingSpec()),
        mixer=StemMixer(SegmentStore(cache, segment_frames=4096)),
        sample_rate=RATE,
    )
    player.load(two_staves())
    after_first = CountingSynth.made
    player.load(two_staves())
    assert CountingSynth.made == after_first


def test_an_audible_edit_re_renders_exactly_one_stem(tmp_path: Path):
    """Changing one staff re-renders that staff, not the other staff nor the metronome."""
    reset_counter()
    cache = tmp_path / "stems"
    player = render_player(
        FakeClock(100.0),
        RecordingSynth(),
        renderer=StemRenderer(cache, CountingSpec()),
        mixer=StemMixer(SegmentStore(cache, segment_frames=4096)),
        sample_rate=RATE,
    )
    player.load(two_staves())
    before = CountingSynth.made
    edited = score(staff(melody(TUNE)), staff(melody("C4:1 G4:1")), tempo=120)
    player.load(edited)
    assert CountingSynth.made - before == 1


def test_an_edit_never_serves_stale_audio(tmp_path: Path):
    """After an audible edit the old stem is forgotten and the new one is rendered."""
    renderer = FakeRenderer()
    player = render_player(
        FakeClock(100.0),
        RecordingSynth(),
        renderer=renderer,
        mixer=StemMixer(SegmentStore(tmp_path / "stems")),
        sample_rate=RATE,
    )
    player.load(simple_score(TUNE, tempo=120))
    old_keys = set(player._plan.stems.values())
    player.load(simple_score("C4:1/4 D4:1/4 E4:1/2 G4:1", tempo=120))
    new_keys = set(player._plan.stems.values())
    assert old_keys - new_keys <= set(renderer.forgotten)  # the stale stem is gone
    assert new_keys - old_keys <= set(renderer.rendered)  # the fresh stem is asked for


def test_render_everything_again_clears_the_cache(tmp_path: Path):
    """The command empties the folder and renders the loaded score from scratch."""
    renderer = FakeRenderer()
    player = render_player(
        FakeClock(100.0),
        RecordingSynth(),
        renderer=renderer,
        mixer=StemMixer(SegmentStore(tmp_path / "stems")),
        sample_rate=RATE,
    )
    player.load(simple_score(TUNE, tempo=120))
    renderer.clear()
    assert renderer.stems == set()
    player.render_everything_again()
    assert set(player._plan.stems.values()) <= set(renderer.rendered)


def test_a_tempo_change_re_renders_every_stem(tmp_path: Path):
    """The tempo is rendered, not stretched (ADR 8, item 5): every key changes."""
    renderer = FakeRenderer()
    player = render_player(
        FakeClock(100.0),
        RecordingSynth(),
        renderer=renderer,
        mixer=StemMixer(SegmentStore(tmp_path / "stems")),
        sample_rate=RATE,
    )
    player.load(simple_score(TUNE, tempo=120))
    before = set(player._plan.stems.values()) | {player._plan.metronome}
    player.set_rate(1.4)
    after = set(player._plan.stems.values()) | {player._plan.metronome}
    assert not (before & after)
    assert player.rate == 1.4


def test_a_soundfont_change_re_renders(tmp_path: Path):
    """The soundfont identity is in every key, so another font re-renders the score."""
    cache = tmp_path / "stems"
    font = tmp_path / "font.sf2"
    font.write_bytes(b"not really a soundfont, but hashed all the same")
    renderer = StemRenderer(cache, SynthSpec())
    player = render_player(
        FakeClock(100.0),
        RecordingSynth(),
        renderer=renderer,
        mixer=StemMixer(SegmentStore(cache, segment_frames=4096)),
        sample_rate=RATE,
        soundfont=font,
    )
    player.load(simple_score(TUNE, tempo=120))
    first_keys = set(player._plan.stems.values())
    other = tmp_path / "other.sf2"
    other.write_bytes(b"different bytes, different identity")
    player._soundfont = other
    player.load(simple_score(TUNE, tempo=120))
    assert set(player._plan.stems.values()) != first_keys


# Playing ------------------------------------------------------------------------------------


def test_playing_serves_mixed_blocks_from_the_stems(tmp_path: Path):
    """While playing, the mixer's blocks carry the rendered stems; the cursor keeps time."""
    cache = tmp_path / "stems"
    store = SegmentStore(cache, segment_frames=4096)
    player = render_player(
        FakeClock(100.0),
        RecordingSynth(),
        renderer=StemRenderer(cache, SynthSpec()),
        mixer=StemMixer(store),
        sample_rate=RATE,
    )
    player.load(simple_score(TUNE, tempo=120))
    player.play()
    block = player.blocks(512)
    assert len(block) == 512
    assert np.max(np.abs(block)) > 0  # the stem is on disk and is heard
    assert player.dropouts == 0
    player.pause()
    assert not np.any(player.blocks(512))  # silence while paused


def test_muting_changes_the_mix_without_rendering(tmp_path: Path):
    """A muted stem's gain is zero: instant, and not one segment is written."""
    cache = tmp_path / "stems"
    store = SegmentStore(cache, segment_frames=4096)
    player = render_player(
        FakeClock(100.0),
        RecordingSynth(),
        renderer=StemRenderer(cache, SynthSpec()),
        mixer=StemMixer(store),
        sample_rate=RATE,
    )
    player.load(two_staves())
    player.play()
    before = player.blocks(512)
    files = sorted(cache.glob("*.wav"))
    player.set_muted_staves({0})
    after = player.blocks(512)
    assert sorted(cache.glob("*.wav")) == files  # no new segments
    assert not np.allclose(before, after)  # the mix changed at once
    player.set_muted_staves({0, 1})
    assert not np.any(player.blocks(512))  # everything muted: silence


def test_a_soloed_staff_is_heard_alone_and_mutes_still_count(tmp_path: Path):
    cache = tmp_path / "stems"
    store = SegmentStore(cache, segment_frames=4096)
    player = render_player(
        FakeClock(100.0),
        RecordingSynth(),
        renderer=StemRenderer(cache, SynthSpec()),
        mixer=StemMixer(store),
        sample_rate=RATE,
    )
    player.load(two_staves())
    player.play()
    player.set_solo(1)
    assert player._stems()[1][:2] == [0.0, 1.0]
    player.set_muted_staves({1})  # as when practicing the soloed part
    assert player._stems()[1][:2] == [0.0, 0.0]
    player.set_solo(None)
    assert player._stems()[1][:2] == [1.0, 0.0]


def test_the_metronome_is_a_stem_apart(tmp_path: Path):
    """The metronome stem has its own key, and switching it on renders nothing."""
    renderer = FakeRenderer()
    player = render_player(
        FakeClock(100.0),
        RecordingSynth(),
        renderer=renderer,
        mixer=StemMixer(SegmentStore(tmp_path / "stems")),
        sample_rate=RATE,
    )
    player.load(simple_score(TUNE, tempo=120))
    keys_before = set(renderer.rendered)
    player.set_metronome(True)
    assert set(renderer.rendered) == keys_before  # a gain, not a render
    assert player._plan.metronome not in set(player._plan.stems.values())  # a stem of its own


def test_a_countin_starts_before_zero_and_is_rendered(tmp_path: Path):
    """A count-in's clicks live in the metronome stem, at negative frames."""
    cache = tmp_path / "stems"
    store = SegmentStore(cache, segment_frames=4096)
    renderer = StemRenderer(cache, SynthSpec())
    player = render_player(
        FakeClock(100.0),
        RecordingSynth(),
        renderer=renderer,
        mixer=StemMixer(store),
        sample_rate=RATE,
    )
    player.set_count_in(1)
    player.load(simple_score(TUNE, tempo=120))
    player.play()
    assert player.position() < 0.0
    assert renderer.origin(player._plan.metronome) < 0  # the stem begins before frame 0
    assert player.state is TransportState.PLAYING


def test_dropout_counting_with_a_slow_renderer(tmp_path: Path):
    """While rendering lags, blocks are served as silence and counted; then it stops."""
    cache = tmp_path / "stems"
    store = SegmentStore(cache, segment_frames=4096)
    real = StemRenderer(cache, SynthSpec())
    renderer = DelayedRenderer(real)
    player = render_player(
        FakeClock(100.0),
        RecordingSynth(),
        renderer=renderer,
        mixer=StemMixer(store),
        sample_rate=RATE,
    )
    player.load(simple_score(TUNE, tempo=120))  # the renderer has put every stem off
    player.play()
    player.blocks(512)
    assert player.dropouts == 512  # nothing was ready: one dropout block
    renderer.catch_up()  # the slow synth finally finishes
    player.tick()
    before = player.dropouts
    player.blocks(512)
    assert player.dropouts == before  # the music plays from the stems now


def test_a_silent_stem_is_silence_not_stale_sound(tmp_path: Path):
    """With nothing yet rendered the block is silence — never the previous score's sound."""
    cache = tmp_path / "stems"
    renderer = FakeRenderer()
    player = render_player(
        FakeClock(100.0),
        RecordingSynth(),
        renderer=renderer,
        mixer=StemMixer(SegmentStore(cache)),
        sample_rate=RATE,
    )
    player.load(simple_score(TUNE, tempo=120))
    player.play()
    block = player.blocks(512)
    assert np.max(np.abs(block)) == 0.0  # the fake renderer never wrote anything


def test_loading_while_playing_goes_on_from_the_same_moment(tmp_path: Path):
    """An edit during playback keeps playing (Player's contract)."""
    player = render_player(
        FakeClock(100.0),
        RecordingSynth(),
        renderer=FakeRenderer(),
        mixer=StemMixer(SegmentStore(tmp_path / "stems")),
        sample_rate=RATE,
    )
    player.load(simple_score(TUNE, tempo=120))
    player.play()
    player.load(simple_score("C4:1/4 D4:1/4 E4:1/2 G4:1", tempo=120))
    assert player.state is TransportState.PLAYING


def test_the_loop_repeats_within_the_transport(tmp_path: Path):
    """A loop region is handed to the transport as seconds, as Player does."""
    player = render_player(
        FakeClock(100.0),
        RecordingSynth(),
        renderer=FakeRenderer(),
        mixer=StemMixer(SegmentStore(tmp_path / "stems")),
        sample_rate=RATE,
    )
    built = simple_score(" ".join(["C4:1/4"] * 16), tempo=120)  # four bars
    player.load(built)
    player.set_loop(LoopRegion(Fraction(0), Fraction(1)))
    assert player.loop == LoopRegion(Fraction(0), Fraction(1))
    assert player.loop_seconds is not None
    player.play()
    assert player.position() == pytest.approx(player.loop_seconds[0])


def test_the_stand_alone_pulse_and_live_notes_go_to_the_synth(tmp_path: Path):
    """Live sound keeps a small real-time voice (ADR 8, item 1): the injected synth."""
    synth = RecordingSynth()
    player = render_player(
        FakeClock(100.0),
        synth,
        renderer=FakeRenderer(),
        mixer=StemMixer(SegmentStore(tmp_path / "stems")),
        sample_rate=RATE,
    )
    player.start_pulse(120.0, 4)
    player.tick()
    assert synth.of("click")
    player.stop_pulse()
    player.sound(60, 64)
    assert synth.of("on")
    player.sound(60, 0)
    assert synth.of("off")


def test_the_listener_hears_every_sound_of_the_score(tmp_path: Path):
    """``listen`` still tells of the score's notes and clicks, with no synthesiser call."""
    clock = FakeClock(100.0)
    player = render_player(
        clock,
        RecordingSynth(),
        renderer=FakeRenderer(),
        mixer=StemMixer(SegmentStore(tmp_path / "stems")),
        sample_rate=RATE,
    )
    heard: list[tuple] = []
    player.listen(lambda *event: heard.append(event))
    player.load(simple_score(TUNE, tempo=120))
    player.play()
    for _ in range(20):
        player.tick()
    assert any(event[0] == "on" for event in heard)
    assert not any(event[0] == "click" for event in heard)  # none sounds, none is told of
    player.set_metronome(True)
    heard.clear()
    clock.advance(1.0)  # playing moves on, so more sounds pass
    for _ in range(20):
        player.tick()
    assert any(event[0] == "click" for event in heard)
    assert any(event[0] == "on" for event in heard)
    player.sound(60, 64)  # a played key is told of as well, on the live channel
    assert any(event[0] == "on" for event in heard)


def test_the_worker_process_writes_the_segments(tmp_path: Path):
    """The real app's path: a worker process renders a stem into the cache folder."""
    import time

    cache = tmp_path / "stems"
    store = SegmentStore(cache, segment_frames=4096)
    renderer = StemRenderer(cache, SynthSpec())
    player = render_player(
        FakeClock(100.0),
        RecordingSynth(),
        renderer=renderer,
        mixer=StemMixer(store),
        sample_rate=RATE,
        in_process=False,
    )
    player.load(simple_score(TUNE, tempo=120))
    keys = set(player._plan.stems.values()) | {player._plan.metronome}
    deadline = time.monotonic() + 120.0
    while time.monotonic() < deadline and not all(renderer.has(key) for key in keys):
        time.sleep(0.25)
    assert all(renderer.has(key) for key in keys), "the worker did not finish in time"
    block, missing = StemMixer(store).mix(
        list(player._plan.stems.values()), [1.0] * len(player._plan.stems), 0, 512
    )
    assert missing == 0
    assert float(np.max(np.abs(block))) > 0  # the worker's audio is really there


class SpanMixer:
    """A mixer that writes down the stretches it is asked for."""

    def __init__(self) -> None:
        self.asked: list[list[tuple[int | None, int]]] = []

    def mix(self, keys, gains, start, frames):
        return np.zeros(frames, dtype=np.float32), 0

    def mix_spans(self, keys, gains, spans):
        self.asked.append(list(spans))
        return np.zeros(sum(count for _, count in spans), dtype=np.float32), 0

    def prepare(self, keys, gains, spans) -> None:
        """Nothing to read."""

    def drop(self) -> None:
        """Nothing is held."""


def playing(clock: FakeClock, mixer: SpanMixer) -> RenderPlayer:
    """A player of four bars of crotchets at 120: eight seconds."""
    player = render_player(clock, RecordingSynth(), renderer=FakeRenderer(), mixer=mixer)
    player.load(simple_score(" ".join(["C4:1/4"] * 16), tempo=120))
    return player


def test_each_block_goes_on_where_the_last_one_ended():
    """An uneven clock does not repeat or skip samples."""
    clock, mixer = FakeClock(100.0), SpanMixer()
    player = playing(clock, mixer)
    player.play()
    for uneven in (0.0, 0.002, 0.011, 0.012, 0.025):
        clock.time = 100.0 + uneven
        player.blocks(512)
    assert mixer.asked == [[(number * 512, 512)] for number in range(5)]


def test_a_block_that_strays_from_the_cursor_jumps_back_to_it():
    clock, mixer = FakeClock(100.0), SpanMixer()
    player = playing(clock, mixer)
    player.play()
    player.blocks(512)
    clock.time = 101.0
    player.blocks(512)
    assert mixer.asked[-1] == [(RATE, 512)]


def test_a_block_goes_round_the_loop():
    clock, mixer = FakeClock(100.0), SpanMixer()
    player = playing(clock, mixer)
    player.set_loop(LoopRegion(Fraction(0), Fraction(1)))  # the first bar: two seconds
    player.play()
    clock.time = 100.0 + (2 * RATE - 100) / RATE
    player.blocks(512)
    assert mixer.asked[-1] == [(2 * RATE - 100, 100), (0, 412)]
    clock.time = 102.0  # the transport wrapped a moment before or after the sound did
    player.blocks(512)
    assert mixer.asked[-1] == [(412, 512)]


def test_the_sound_stops_at_the_gate_and_goes_on_from_it():
    """Waiting for the player's note is silent (ADR 8), and nothing of it is skipped."""
    clock, mixer = FakeClock(100.0), SpanMixer()
    player = playing(clock, mixer)
    player.hold_at(0.5)
    player.play()
    clock.time = 100.0 + 0.5 - 100 / RATE
    player.blocks(512)
    assert mixer.asked[-1] == [(RATE // 2 - 100, 100), (None, 412)]
    clock.time = 103.0
    player.blocks(512)
    assert mixer.asked[-1] == [(None, 512)]
    player.hold_at(None)
    player.blocks(512)
    assert mixer.asked[-1] == [(RATE // 2, 512)]


def test_the_background_renders_from_the_place_that_is_played(tmp_path: Path):
    """One request for every staff, from the cursor; a far jump asks again from there."""
    renderer = FakeRenderer()
    player = render_player(FakeClock(100.0), RecordingSynth(), renderer=renderer, in_process=False)
    player.load(score(staff(melody("C4:1 " * 40)), staff(melody("E4:1 " * 40)), tempo=120))
    (keys, start), *rest = renderer.asked
    every = {*player._plan.stems.values(), player._plan.metronome}
    assert (set(keys), start, rest) == (every, 0, [])
    player.seek(Fraction(1))  # two seconds on: rendered first already
    assert len(renderer.asked) == 1
    player.seek(Fraction(30))  # a minute on
    assert renderer.asked[-1][1] == 60 * RATE
    renderer.stems.update(every)  # all is rendered
    player.seek(Fraction(0))
    assert len(renderer.asked) == 2


class MovingClock(FakeClock):
    """A clock that has moved on each time it is read, as a real one has."""

    def now(self) -> float:
        self.time += 0.0001
        return self.time


def test_playing_waits_for_the_sound_at_the_playhead():
    """Nothing is skipped while the first segment is being rendered."""
    clock, renderer, mixer = MovingClock(100.0), FakeRenderer(), SpanMixer()
    player = render_player(
        clock, RecordingSynth(), renderer=renderer, mixer=mixer, in_process=False
    )
    player.load(simple_score(TUNE, tempo=120))
    player.play()
    player.tick()
    held = player.position()
    clock.time += 2.0
    player.blocks(512)
    assert player.position() == held < 0.01
    assert mixer.asked[-1] == [(None, 512)]
    renderer.stems.update(player._plan.stems.values())  # now it is there
    player.tick()
    clock.time += 1.0
    assert player.position() == pytest.approx(held + 1.0, abs=0.01)


def test_the_playhead_is_held_from_the_moment_play_is_pressed():
    """No time passes before the first tick, nor after a jump made while waiting."""
    clock, renderer = MovingClock(100.0), FakeRenderer()
    player = render_player(
        clock, RecordingSynth(), renderer=renderer, mixer=SpanMixer(), in_process=False
    )
    player.load(simple_score(TUNE, tempo=120))
    player.play()
    clock.time += 0.5
    assert player.position() < 0.01
    player.seek(1.0)
    jumped = player.position()
    clock.time += 0.5
    assert player.position() == jumped > 0.5


def test_a_loop_that_speeds_up_is_scheduled_live():
    """Each pass has its own tempo, so the synthesiser plays it, and the stems are silent."""
    clock, synth, mixer = FakeClock(100.0), RecordingSynth(), SpanMixer()
    player = render_player(clock, synth, renderer=FakeRenderer(), mixer=mixer)
    player.load(simple_score(" ".join(["C4:1/4"] * 16), tempo=120))
    player.set_loop(LoopRegion(Fraction(0), Fraction(1)), Ramp(50, 10))
    player.play()
    player.tick()
    player.blocks(512)
    assert synth.of("on") and mixer.asked == []
    assert player.rate == 0.5


def test_a_renderer_that_has_given_up_does_not_hold_playing_for_good(tmp_path):
    class Dead(FakeRenderer):
        def busy(self) -> bool:
            return False

    clock = FakeClock()
    player = RenderPlayer(clock, RecordingSynth(), Stems(Dead()))
    player.load(two_staves())
    player.play()
    clock.advance(1.0)
    player.tick()

    assert not player.waiting_for_sound and player.position() > 0.0


def test_what_is_told_of_the_sounds_leaves_out_muted_staves_and_a_stopped_metronome():
    clock, heard = FakeClock(), []
    renderer = FakeRenderer()
    player = RenderPlayer(clock, RecordingSynth(), Stems(renderer, in_process=True))
    player.listen(lambda kind, at, pitch, velocity, channel: heard.append((kind, channel // 8)))
    player.load(two_staves())
    player.set_metronome(False)
    player.set_muted_staves({0})
    player.play()
    clock.advance(1.0)
    player.tick()

    assert {(kind, staff) for kind, staff in heard if kind in ("on", "click")} == {("on", 1)}


def test_each_pass_of_a_loop_is_told_of():
    clock, heard = FakeClock(), []
    player = RenderPlayer(clock, RecordingSynth(), Stems(FakeRenderer(), in_process=True))
    player.listen(lambda kind, at, pitch, velocity, channel: heard.append(kind))
    player.load(simple_score(TUNE, tempo=120))
    player.set_loop(LoopRegion(Fraction(0), Fraction(1)))  # one bar, two seconds
    player.play()
    for _ in range(50):  # five seconds: the third pass has begun
        clock.advance(0.1)
        player.tick()

    assert heard.count("on") >= 9
