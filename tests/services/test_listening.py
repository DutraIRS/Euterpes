"""The listener: microphone blocks in, pitch frames and notes out, on the player's clock."""

import numpy as np

from euterpes.core.frames import PitchFrame
from euterpes.dsp.pitch import YinTracker
from euterpes.services.listening import Listener
from tests.fakes import FakeClock

RATE = 44100


class FakeMicrophone:
    sample_rate = RATE

    def __init__(self):
        self.deliver = None
        self.stopped = False

    chosen = ""

    def names(self):
        return ["Built-in", "USB"]

    def choose(self, name):
        self.chosen = name

    def start(self, on_block):
        self.deliver = on_block

    def stop(self):
        self.stopped = True


def sine(frequency, seconds):
    t = np.arange(int(RATE * seconds)) / RATE
    return (0.5 * np.sin(2 * np.pi * frequency * t)).astype(np.float32)


def test_sound_becomes_frames_and_a_note_timed_on_the_clock():
    clock, microphone = FakeClock(100.0), FakeMicrophone()
    listener = Listener(microphone, YinTracker(RATE), clock)
    listener.start()
    assert listener.listening
    signal = sine(440.0, 0.3)
    for start in range(0, len(signal), 512):
        block = signal[start : start + 512]
        clock.time = 100.0 + (start + len(block)) / RATE + 0.01
        microphone.deliver(block, start / RATE)
    frames, notes = listener.tick()
    assert frames and frames[0].time == 100.01
    assert [note.pitch for note in notes] == [69]
    assert listener.latest is frames[-1]


def test_the_reference_pitch_names_the_notes():
    clock, microphone = FakeClock(), FakeMicrophone()
    listener = Listener(microphone, YinTracker(RATE), clock)
    listener.set_reference(415.0)
    assert listener.reference == 415.0
    listener.start()
    microphone.deliver(sine(415.0, 0.3), 0.0)
    _frames, notes = listener.tick()
    assert [note.pitch for note in notes] == [69]


class ScriptedTracker:
    def __init__(self, frames):
        self.frames = frames

    def feed(self, block, time):
        found, self.frames = self.frames, []
        return found


def test_stopping_closes_the_microphone_and_forgets_the_last_frame():
    microphone = FakeMicrophone()
    listener = Listener(microphone, ScriptedTracker([PitchFrame(0.0, 440.0, 0.2)]), FakeClock())
    listener.start()
    microphone.deliver(np.zeros(16, dtype=np.float32), 0.0)
    listener.tick()
    assert listener.latest is not None
    listener.stop()
    assert microphone.stopped and not listener.listening and listener.latest is None
    listener.stop()


def test_the_microphone_stays_open_while_anybody_still_listens():
    microphone = FakeMicrophone()
    listener = Listener(microphone, ScriptedTracker([]), FakeClock())
    listener.start("practice")
    listener.start("recording")
    listener.start("recording")  # asking twice is asking once
    listener.stop("practice")
    listener.stop("practice")
    assert listener.wanted and listener.listening and not microphone.stopped
    listener.stop("recording")
    assert microphone.stopped and not listener.wanted
    listener.start("practice")
    listener.start("tuner")
    listener.stop()  # the program ends: whoever asked
    assert not listener.listening and not listener.wanted


def test_nothing_arrives_while_nothing_is_said():
    listener = Listener(FakeMicrophone(), ScriptedTracker([]), FakeClock())
    assert listener.tick() == ([], [])


def test_the_global_mute_closes_the_microphone_and_reopens_it_when_wanted():
    microphone = FakeMicrophone()
    listener = Listener(microphone, ScriptedTracker([]), FakeClock())
    listener.set_muted(True)
    listener.start()
    assert listener.wanted and listener.muted and not listener.listening
    assert microphone.deliver is None, "a muted microphone is never opened"
    listener.set_muted(False)
    assert listener.listening
    listener.set_muted(True)
    assert microphone.stopped and not listener.listening


def test_unmuting_without_a_wish_to_listen_keeps_the_microphone_closed():
    microphone = FakeMicrophone()
    listener = Listener(microphone, ScriptedTracker([]), FakeClock())
    listener.set_muted(True)
    listener.set_muted(False)
    assert not listener.listening and microphone.deliver is None


def test_sound_waiting_when_the_microphone_closes_is_dropped():
    microphone = FakeMicrophone()
    listener = Listener(microphone, ScriptedTracker([PitchFrame(0.0, 440.0, 0.2)]), FakeClock())
    listener.start()
    microphone.deliver(np.zeros(16, dtype=np.float32), 0.0)
    listener.stop()
    assert listener.tick() == ([], [])


def test_at_most_a_second_of_sound_waits_between_ticks():
    from euterpes.services.listening import BLOCK_LIMIT

    microphone = FakeMicrophone()
    tracker = ScriptedTracker([])
    fed = []
    tracker.feed = lambda block, time: fed.append(time) or []
    listener = Listener(microphone, tracker, FakeClock())
    listener.start()
    for index in range(BLOCK_LIMIT * 3):
        microphone.deliver(np.zeros(4, dtype=np.float32), float(index))
    listener.tick()
    assert len(fed) == BLOCK_LIMIT and fed[0] == BLOCK_LIMIT * 2


class FailingMicrophone(FakeMicrophone):
    def start(self, on_block):
        raise RuntimeError("no sound input")


def test_a_missing_microphone_leaves_nothing_wanted():
    import pytest

    listener = Listener(FailingMicrophone(), ScriptedTracker([]), FakeClock())
    with pytest.raises(RuntimeError):
        listener.start()
    assert not listener.wanted and not listener.listening


def test_another_microphone_is_opened_at_once_when_listening():
    microphone = FakeMicrophone()
    listener = Listener(microphone, YinTracker(), FakeClock())
    assert listener.microphones() == ["Built-in", "USB"]
    listener.use_microphone("USB")
    assert (microphone.chosen, listener.listening) == ("USB", False)
    listener.start()
    opened: list[str] = []
    start = microphone.start
    microphone.start = lambda on_block: (opened.append(microphone.chosen), start(on_block))
    listener.use_microphone("Built-in")
    assert opened == ["Built-in"] and listener.listening
    listener.use_microphone("Built-in")  # the same one: nothing is reopened
    assert opened == ["Built-in"]
