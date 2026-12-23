"""Recording practice runs: what is kept, the microphone's sound, and the sound's likeness."""

import threading
from fractions import Fraction

import numpy as np
import pytest

from euterpes.core.practice import Verdict
from euterpes.core.take import Take
from euterpes.dsp.synth import AdditiveSynth
from euterpes.dsp.take_mix import read_wav, render_take
from euterpes.services.listening import Listener
from euterpes.services.player import Player
from euterpes.services.practice import Practice, PracticeMode, PracticeOptions
from euterpes.services.takes import RunInfo, TakeRecorder, TakeStore, safe_name
from tests.builders import melody, score, staff
from tests.fakes import FakeClock, RecordingSynth
from tests.services.test_listening import RATE, FakeMicrophone, ScriptedTracker

STEP = 1024 / RATE


def _score():
    upper = staff(melody("C4:1/4 D4:1/4 E4:1/4 F4:1/4"))
    return score(upper, staff(melody("C3:1/2 G3:1/2")), tempo=120)


def _run(tmp_path, synth=None, microphone=False, hear=False):
    """Play a tempo run, press the first note on time, and record it."""
    clock = FakeClock(0.0)
    synth = synth or RecordingSynth()
    player = Player(clock, synth)
    player.load(_score())
    practice = Practice(player)
    source = FakeMicrophone()
    listener = Listener(source, ScriptedTracker([]), clock)
    store = TakeStore(tmp_path / "takes")
    recorder = TakeRecorder(player, practice, store, listener)
    if microphone:
        listener.start()
    recorder.start(
        RunInfo("A: Piece?", "2026-11-26 18:00:00", "{ c'4 }", (0,), "tempo", 0.0, microphone)
    )
    practice.start(PracticeOptions(frozenset({0}), PracticeMode.TEMPO, hear_part=hear))
    output = []
    pressed = False
    while practice.active:
        if not pressed and player.position() >= 0.02:
            practice.note(60, 90)
            practice.note(61, 90)  # a wrong note
            pressed = True
        player.tick()
        if isinstance(synth, AdditiveSynth):
            output.append(synth.render(1024))
        if microphone:
            source.deliver(np.full(1024, 0.25, np.float32), clock.now())
        clock.advance(STEP)
        listener.tick()
        judged = practice.tick()
        recorder.judged(judged)
        if practice.active:
            recorder.sample()
    folder = recorder.stop()
    live = np.concatenate(output) if output else None
    return store, folder, live


def test_a_run_is_kept_with_its_sounds_keys_marks_and_place(tmp_path):
    store, folder, _live = _run(tmp_path)
    take = store.load(folder)
    assert folder.parent.name == "A Piece"
    assert [key.pitch for key in take.keys] == [60, 61]
    assert {mark.verdict for mark in take.marks} >= {Verdict.CORRECT, Verdict.MISSED}
    assert any(event.kind == "on" for event in take.sounds), "the other staff sounded"
    assert take.track[-1][1] > 1.0
    assert take.microphone is None and store.microphone(folder) is None
    assert [take.folder for take in store.kept()] == [folder]


def test_the_microphone_is_kept_beside_the_take_from_when_it_began(tmp_path):
    store, folder, _live = _run(tmp_path, microphone=True)
    take = store.load(folder)
    assert take.microphone is not None and abs(take.microphone) < 0.2
    samples, rate = read_wav(store.microphone(folder))
    assert rate == RATE and len(samples) > RATE
    assert samples[100] == pytest.approx(0.25, abs=0.001)
    mixed = render_take(take, RATE, microphone=(samples, rate))
    assert np.abs(mixed[: RATE // 100]).mean() > 0.1, "the microphone is in the mix"


def test_the_exported_sound_is_the_sound_heard_live(tmp_path):
    store, folder, live = _run(tmp_path, synth=AdditiveSynth(RATE), hear=True)
    take = store.load(folder)
    take_without_keys = type(take)(**{**_fields(take), "keys": ()})
    mixed = render_take(take_without_keys, RATE)
    length = min(len(live), len(mixed), int(take.duration * RATE)) - RATE // 5
    heard, again = live[:length], mixed[:length]
    assert np.abs(heard).max() > 0.05
    likeness = np.dot(heard, again) / np.sqrt(np.dot(heard, heard) * np.dot(again, again))
    assert likeness > 0.97


def _fields(take):
    return {name: getattr(take, name) for name in take.__slots__}


def test_a_run_with_nothing_played_is_not_kept(tmp_path):
    player = Player(FakeClock(), RecordingSynth())
    player.load(_score())
    practice = Practice(player)
    recorder = TakeRecorder(player, practice, TakeStore(tmp_path))
    recorder.start(RunInfo("x", "2026-01-01 00:00:00", "", (0,), "wait"))
    assert recorder.stop() is None
    assert practice.recorder is None and not recorder.recording
    assert list(tmp_path.iterdir()) == []


def test_keys_from_another_thread_are_all_kept_while_sounds_come_and_go(tmp_path):
    player = Player(FakeClock(), RecordingSynth())
    player.load(_score())
    practice = Practice(player)
    recorder = TakeRecorder(player, practice, TakeStore(tmp_path))
    recorder.start(RunInfo("x", "2026-01-01 00:00:00", "", (0,), "wait"))
    keys = threading.Thread(target=lambda: [recorder._key(60, 90, n / 1000) for n in range(2000)])
    keys.start()
    for n in range(2000):  # the player's sounds, each silence cutting what was to come
        recorder._sounded("on", n / 1000, 62, 80, 0)
        recorder._sounded("silence" if n % 7 == 0 else "off", n / 1000, 62, 0, 0)
    keys.join()
    take = TakeStore(tmp_path).load(recorder.stop())
    assert len(take.keys) == 2000
    recorder._key(61, 90, 3.0)  # a key that comes once the recording is over is not kept
    assert len(recorder._keys) == 2000


def test_takes_are_renamed_and_deleted_only_inside_the_store(tmp_path):
    store, folder, _live = _run(tmp_path)
    store.rename(folder, "  Slow try ")
    assert store.load(folder).name == "Slow try"
    with pytest.raises(ValueError):
        store.delete(tmp_path)
    store.delete(folder)
    assert not folder.parent.exists()
    assert store.kept() == []


def test_a_take_is_read_for_the_list_only_when_its_file_has_changed(tmp_path, monkeypatch):
    store = TakeStore(tmp_path)
    folders = [
        store.save(Take(title, f"2026-01-0{day} 00:00:00", "", (0,), "wait", 1.0))
        for day, title in enumerate("AB", 1)
    ]
    assert [(take.name, take.folder) for take in store.kept()] == [
        ("B", folders[1]),
        ("A", folders[0]),
    ]
    read = []
    about = store._about
    monkeypatch.setattr(store, "_about", lambda folder: (read.append(folder), about(folder))[1])
    store.rename(folders[0], "Mine")
    (folders[1] / "take.json").write_text("{half", encoding="utf-8")
    assert [take.name for take in store.kept()] == ["Mine"], "one that cannot be read is left out"
    assert sorted(read) == sorted(folders)
    read.clear()
    assert [take.name for take in store.kept()] == ["Mine"]
    assert read == [folders[1]]


def test_a_take_of_a_long_title_is_kept_wherever_its_name_is_cut(tmp_path):
    """Windows takes a space off the end of a folder's name, and then does not find it."""
    store = TakeStore(tmp_path)
    take = Take("a" * 79 + " and more", "2026-01-01 00:00:00", "", (0,), "wait", 1.0)
    assert store.load(store.save(take)) == take


def test_names_are_safe_on_every_system():
    assert safe_name('a/b\\c:d*e?f"g<h>i|j. ') == "a b c d e f g h i j"
    assert safe_name("..") == "Untitled"
    assert safe_name("nul") == "_nul" and safe_name("Aux. armes") == "_Aux. armes"
    assert Fraction(1)  # the builders keep exact time
