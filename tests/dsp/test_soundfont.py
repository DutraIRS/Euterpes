"""The SoundFont 2 reader and the synthesiser that plays it."""

from __future__ import annotations

import math
import struct
from pathlib import Path

import numpy as np
import pytest

from euterpes.core.lilypond import parse
from euterpes.dsp.offline import render_score
from euterpes.dsp.sf2 import SoundFont, SoundfontError
from euterpes.dsp.soundfont import SoundfontSynth
from euterpes.dsp.switching import SoundfontTone, SwitchingSynth, SwitchingTone
from euterpes.dsp.synth import AdditiveSynth
from euterpes.dsp.tone import ReferenceTone
from tests.builders import simple_score
from tests.dsp.sf2_builder import (
    ATTACK,
    Preset,
    Sample,
    Zone,
    simple_font,
    sine_sample,
    write_sf2,
)

RATE = 44100


def play(
    synth: SoundfontSynth, pitch: int, velocity: int = 100, seconds: float = 1.0
) -> np.ndarray:
    """Hold one note and render ``seconds`` of it."""
    synth.note_on(pitch, velocity, 0, 0.0)
    return synth.render(round(seconds * RATE))


def hertz(samples: np.ndarray) -> float:
    """The dominant frequency, refined between the FFT bins."""
    window = samples * np.hanning(len(samples))
    spectrum = np.abs(np.fft.rfft(window, 8 * len(samples)))
    at = int(np.argmax(spectrum))
    left, middle, right = (math.log(spectrum[at + step] + 1e-12) for step in (-1, 0, 1))
    shift = 0.5 * (left - right) / (left - 2 * middle + right)
    return (at + shift) * RATE / (8 * len(samples))


def cents(found: float, expected: float) -> float:
    return 1200 * math.log2(found / expected)


def rms(samples: np.ndarray) -> float:
    return float(np.sqrt(np.mean(samples**2)))


@pytest.fixture
def font(tmp_path: Path) -> SoundFont:
    return SoundFont(simple_font(tmp_path / "test.sf2"))


def test_the_presets_and_instruments_are_listed(font):
    assert [(p.name, p.bank, p.program) for p in font.presets] == [
        ("Test Piano", 0, 0),
        ("Test Organ", 0, 19),
    ]
    assert font.instruments == ["Test Piano inst", "Test Organ inst"]
    assert font.find_preset(0, 19) is not None
    assert font.find_preset(1, 1) is None


def test_damage_found_only_when_a_preset_is_first_played_is_a_soundfont_error(font):
    font._pbag = font._pbag[:1]  # zones pointing past the end of a damaged table
    with pytest.raises(SoundfontError, match="damaged"):
        font.regions(font.presets[1])


@pytest.mark.parametrize(
    "generator, index, missing",
    [
        (41, 1, "a preset names a missing instrument"),
        (53, 0, "an instrument names a missing sample"),
    ],
)
def test_a_file_naming_what_it_does_not_hold_is_refused_when_opened(
    tmp_path, generator, index, missing
):
    path = simple_font(tmp_path / "broken.sf2")
    named = struct.pack("<Hh", generator, index)
    whole = path.read_bytes()
    at = whole.rindex(named)  # the generators come after the sample data
    path.write_bytes(whole[:at] + struct.pack("<Hh", generator, 9) + whole[at + len(named) :])

    with pytest.raises(SoundfontError, match=rf"broken\.sf2 is damaged: {missing} \(9\)"):
        SoundFont(path)


def test_a_region_has_the_sample_root_and_loop(font):
    (region,) = font.regions(font.presets[0])
    assert region.root_key == 57
    assert region.loops and region.loop == (200, 1200)
    assert region.key_range == (0, 127)


@pytest.mark.parametrize("key", [36, 45, 57, 60, 69, 76, 84])
def test_each_key_sounds_at_its_own_pitch(font, key):
    synth = SoundfontSynth(font, font.presets[0], RATE)
    samples = play(synth, key)[RATE // 10 :]
    expected = 440.0 * 2 ** ((key - 69) / 12)
    assert abs(cents(hertz(samples), expected)) < 3


def test_linear_interpolation_is_also_in_tune(font):
    synth = SoundfontSynth(font, font.presets[0], RATE, interpolation="linear")
    samples = play(synth, 62)[RATE // 10 :]
    assert abs(cents(hertz(samples), 440.0 * 2 ** (-7 / 12))) < 5


def test_a_tuning_offset_in_cents_moves_the_pitch(font):
    synth = SoundfontSynth(font, font.presets[0], RATE)
    synth.note_on(57, 100, 0, 0.0, cents=50.0)
    samples = synth.render(RATE)[RATE // 10 :]
    assert abs(cents(hertz(samples), 220.0) - 50.0) < 3


def test_a_harder_note_is_louder(font):
    soft = rms(play(SoundfontSynth(font, font.presets[0], RATE), 60, velocity=30))
    medium = rms(play(SoundfontSynth(font, font.presets[0], RATE), 60, velocity=70))
    hard = rms(play(SoundfontSynth(font, font.presets[0], RATE), 60, velocity=127))
    assert soft < medium < hard
    assert hard > 3 * soft


def test_the_key_range_chooses_the_sample(tmp_path):
    low, high = sine_sample("low", 57, amplitude=0.5), sine_sample("high", 69, amplitude=0.1)
    path = write_sf2(
        tmp_path / "split.sf2",
        [low, high],
        [Preset("Split", 0, 0, (Zone(0, keys=(0, 59)), Zone(1, keys=(60, 127))))],
    )
    font = SoundFont(path)
    preset = font.presets[0]
    names = [font._sample_headers[r.sample].name for r in font.find(preset, 48, 100)]
    assert names == ["low"]
    assert [font._sample_headers[r.sample].name for r in font.find(preset, 72, 100)] == ["high"]
    quiet = rms(play(SoundfontSynth(font, preset, RATE), 72))
    loud = rms(play(SoundfontSynth(font, preset, RATE), 48))
    assert loud > 3 * quiet


def test_the_velocity_range_chooses_the_sample(tmp_path):
    path = write_sf2(
        tmp_path / "layers.sf2",
        [sine_sample("soft"), sine_sample("hard")],
        [Preset("Layers", 0, 0, (Zone(0, velocities=(0, 63)), Zone(1, velocities=(64, 127))))],
    )
    font = SoundFont(path)
    soft = font.find(font.presets[0], 60, 40)
    hard = font.find(font.presets[0], 60, 90)
    assert [font._sample_headers[r.sample].name for r in soft] == ["soft"]
    assert [font._sample_headers[r.sample].name for r in hard] == ["hard"]


def test_a_key_outside_every_range_is_silent(tmp_path):
    path = write_sf2(
        tmp_path / "narrow.sf2",
        [sine_sample()],
        [Preset("Narrow", 0, 0, (Zone(0, keys=(50, 60)),))],
    )
    font = SoundFont(path)
    assert not np.any(play(SoundfontSynth(font, font.presets[0], RATE), 90, seconds=0.2))


def test_a_released_note_dies_away_and_is_dropped(font):
    synth = SoundfontSynth(font, font.presets[0], RATE)
    synth.note_on(60, 100, 0, 0.0)
    held = synth.render(RATE // 2)
    synth.note_off(60, 0, RATE // 2 / RATE)
    tail = synth.render(RATE // 2)
    assert rms(held[-2000:]) > 0.05
    assert rms(tail[:200]) > rms(tail[-2000:])
    assert rms(tail[-2000:]) < 1e-4
    assert synth._layers == []


def test_a_note_without_a_loop_ends_with_its_sample(tmp_path):
    data = (0.5 * np.sin(2 * np.pi * np.arange(2200) / 100) * 32767).astype(np.int16)
    path = write_sf2(
        tmp_path / "oneshot.sf2",
        [Sample("hit", data, 57)],
        [Preset("Hit", 0, 0, (Zone(0),))],
    )
    font = SoundFont(path)
    synth = SoundfontSynth(font, font.presets[0], RATE)
    samples = play(synth, 57, seconds=0.5)  # the sample lasts 0.1 s
    assert rms(samples[: RATE // 20]) > 0.1
    assert not np.any(samples[RATE // 5 :])
    assert synth._layers == []


def test_a_note_starts_on_the_sample_it_was_asked_for(font):
    synth = SoundfontSynth(font, font.presets[0], RATE)
    synth.note_on(60, 100, 0, 0.1)
    samples = synth.render(RATE // 5)
    assert not np.any(samples[: round(0.1 * RATE) - 1])
    assert np.any(samples[round(0.1 * RATE) :])


def test_silence_fades_notes_out_quickly(font):
    synth = SoundfontSynth(font, font.presets[0], RATE)
    synth.note_on(60, 100, 0, 0.0)
    synth.render(2000)
    synth.silence()
    synth.render(RATE // 20)
    assert not np.any(synth.render(512))


def test_polyphony_is_capped(font):
    synth = SoundfontSynth(font, font.presets[0], RATE)
    for pitch in range(100):
        synth.note_on(20 + pitch % 80, 100, 0, 0.0)
    assert len(synth._layers) <= 64


def test_a_longer_attack_in_the_file_is_followed(tmp_path):
    path = write_sf2(
        tmp_path / "slow.sf2",
        [sine_sample()],
        [Preset("Slow", 0, 0, (Zone(0, extra={ATTACK: 1200 * -1}),))],  # half a second
    )
    font = SoundFont(path)
    samples = play(SoundfontSynth(font, font.presets[0], RATE), 57, seconds=1.0)
    assert rms(samples[: RATE // 20]) < 0.3 * rms(samples[-RATE // 5 :])


# Damaged files ------------------------------------------------------------------------------


def test_a_file_that_is_not_a_soundfont_is_refused(tmp_path):
    path = tmp_path / "wrong.sf2"
    path.write_bytes(b"not a soundfont at all, just some text")
    with pytest.raises(SoundfontError, match="not a SoundFont"):
        SoundFont(path)


def test_a_truncated_file_is_refused(tmp_path):
    whole = simple_font(tmp_path / "whole.sf2").read_bytes()
    path = tmp_path / "cut.sf2"
    path.write_bytes(whole[: len(whole) // 2])
    with pytest.raises(SoundfontError):
        SoundFont(path)


def test_an_empty_or_missing_file_is_refused(tmp_path):
    empty = tmp_path / "empty.sf2"
    empty.write_bytes(b"")
    with pytest.raises(SoundfontError):
        SoundFont(empty)
    with pytest.raises(SoundfontError, match="cannot be read"):
        SoundFont(tmp_path / "missing.sf2")


def test_a_riff_file_without_tables_is_refused(tmp_path):
    path = tmp_path / "bare.sf2"
    path.write_bytes(b"RIFF\x04\x00\x00\x00sfbk")
    with pytest.raises(SoundfontError):
        SoundFont(path)


def test_scrambled_tables_never_escape_as_other_errors(tmp_path):
    whole = bytearray(simple_font(tmp_path / "whole.sf2").read_bytes())
    random = np.random.default_rng(1)
    for _ in range(30):
        damaged = bytearray(whole)
        for spot in random.integers(12, len(damaged), size=12):
            damaged[spot] = int(random.integers(0, 256))
        path = tmp_path / "damaged.sf2"
        path.write_bytes(bytes(damaged))
        try:
            opened = SoundFont(path)
            for preset in opened.presets:
                for region in opened.regions(preset):
                    opened.samples(region)
        except SoundfontError:
            pass


def test_the_decoded_samples_kept_in_memory_have_a_size_limit(tmp_path, monkeypatch):
    from euterpes.dsp import sf2

    path = write_sf2(
        tmp_path / "many.sf2",
        [sine_sample(f"s{key}", key) for key in range(40, 52)],
        [Preset("Many", 0, 0, tuple(Zone(index) for index in range(12)))],
    )
    font = SoundFont(path)
    regions = font.regions(font.presets[0])
    one = font.samples(regions[0]).nbytes
    monkeypatch.setattr(sf2, "CACHE_BYTES", one * 3)
    for region in regions:
        font.samples(region)
    assert font._cache_bytes <= one * 3 + one  # at most what the limit allows, plus rounding
    assert len(font._cache) < len(regions)
    again = font.samples(regions[0])
    assert again is font.samples(regions[0]), "a region's samples are shared, not copied"


# A sound for each staff --------------------------------------------------------------------


@pytest.fixture
def two_sounds(tmp_path: Path) -> SoundFont:
    """A font whose program 0 plays at 220 Hz for A3, and program 19 an octave higher."""
    path = write_sf2(
        tmp_path / "two.sf2",
        [sine_sample("low", 57), sine_sample("high", 45)],
        [Preset("Low", 0, 0, (Zone(0),)), Preset("High", 0, 19, (Zone(1),))],
    )
    return SoundFont(path)


def heard_on(synth, channel: int) -> float:
    """The pitch heard when A3 is played on a channel, in hertz."""
    synth.note_on(57, 100, channel, 0.0)
    return hertz(synth.render(RATE)[RATE // 10 :])


def test_a_channel_plays_the_general_midi_sound_it_is_given(two_sounds):
    synth = SoundfontSynth(two_sounds, two_sounds.presets[0], RATE)
    synth.use_sounds({8: 19, 16: 77})  # the font has no program 77
    assert abs(cents(heard_on(synth, 8), 440.0)) < 3
    for channel in (0, 16):
        synth.silence()
        synth.render(RATE // 10)
        assert abs(cents(heard_on(synth, channel), 220.0)) < 3


def test_the_sounds_stay_with_a_soundfont_chosen_later(two_sounds):
    switch = SwitchingSynth(AdditiveSynth(RATE))
    switch.use_sounds({8: 19})
    switch.use(SoundfontSynth(two_sounds, two_sounds.presets[0], RATE))
    assert abs(cents(heard_on(switch, 8), 440.0)) < 3


def test_the_offline_render_plays_each_staff_in_its_sound(two_sounds):
    text = '\\new Staff \\with { midiInstrument = "church organ" } { a1 }'
    score = parse(text).score
    low = two_sounds.presets[0]
    samples = render_score(score, RATE, lambda r: SoundfontSynth(two_sounds, low, r))
    assert abs(cents(hertz(samples[RATE // 10 : RATE]), 440.0)) < 5


# Offline rendering and the switching wrappers ------------------------------------------------


def test_the_offline_render_uses_the_soundfont_when_given(font):
    score = simple_score("A4:1/2", tempo=120)
    rate = 22050
    preset = font.presets[0]
    samples = render_score(score, rate, lambda r: SoundfontSynth(font, preset, r))
    built_in = render_score(score, rate)
    held = samples[rate // 10 : rate // 2]
    expected = 440.0
    spectrum = np.abs(np.fft.rfft(held * np.hanning(len(held)), 8 * len(held)))
    found = int(np.argmax(spectrum)) * rate / (8 * len(held))
    assert abs(cents(found, expected)) < 5
    assert not np.allclose(samples, built_in)


def test_the_switching_synth_changes_sound_without_a_restart(font):
    built_in = AdditiveSynth(RATE)
    switch = SwitchingSynth(built_in)
    switch.note_on(60, 100, 0, 0.0)
    first = switch.render(RATE // 5)
    switch.use(SoundfontSynth(font, font.presets[0], RATE))
    switch.note_on(60, 100, 0, 0.0)
    for _ in range(6):  # the old sound fades and is let go
        later = switch.render(4096)
    assert np.any(first)
    assert np.any(later)
    assert switch._retiring == []
    switch.use(None)
    assert switch.current is built_in


def test_a_soundfont_chosen_while_the_stream_plays_sounds_at_once(font):
    """Ten seconds into the stream a soundfont is chosen; a note due now sounds now.

    Notes are timed in stream seconds; a synthesiser made late had rendered nothing and put
    every note ten seconds later, in silence (the "no sound with a soundfont" report).
    """
    switch = SwitchingSynth(AdditiveSynth(RATE))
    for _ in range(10 * RATE // 4410):
        switch.render(4410)  # ten seconds of stream, silence
    switch.use(SoundfontSynth(font, font.presets[0], RATE))
    switch.note_on(69, 100, 0, 10.0)
    block = switch.render(RATE // 4)
    assert np.abs(block).max() > 0.01, "the note did not sound when it was due"


def test_the_switching_synth_clicks_with_the_built_in_sound(font):
    switch = SwitchingSynth(AdditiveSynth(RATE))
    switch.use(SoundfontSynth(font, font.presets[0], RATE))
    switch.click(True, 0.0)
    assert np.any(switch.render(2000))


def test_the_tone_plays_the_asked_frequency_from_the_soundfont(font):
    tone = SoundfontTone(SoundfontSynth(font, font.presets[0], RATE))
    tone.play(432.0)
    samples = np.concatenate([tone.render(RATE // 2), tone.render(RATE // 2)])[RATE // 10 :]
    assert tone.playing and tone.frequency == 432.0
    assert abs(cents(hertz(samples), 432.0)) < 4
    tone.stop()
    assert not tone.playing
    tone.render(RATE // 2)
    assert not np.any(tone.render(512))
    with pytest.raises(ValueError):
        tone.play(0)


def test_the_switching_tone_carries_a_held_note_over(font):
    reference = ReferenceTone(RATE)
    switch = SwitchingTone(reference)
    switch.play(440.0)
    switch.use(SoundfontTone(SoundfontSynth(font, font.presets[0], RATE)))
    assert switch.playing and switch.frequency == 440.0
    assert not reference.playing
    switch.use(None)
    assert reference.frequency == 440.0
    switch.stop()
    assert not switch.playing
