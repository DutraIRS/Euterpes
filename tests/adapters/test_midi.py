"""The MIDI input, driven by a fake ``mido`` module."""

import sys
import types
from types import SimpleNamespace

import pytest

from euterpes.adapters.midi import MidoInput


class FakePort:
    def __init__(self, callback):
        self.callback = callback
        self.closed = False

    def close(self):
        self.closed = True


@pytest.fixture
def fake_mido(monkeypatch):
    module = types.ModuleType("mido")
    module.ports = []
    module.get_input_names = lambda: ["Piano", "Piano", "Pads"]

    def open_input(name, callback):
        if name == "Broken":
            raise OSError("in use")
        port = FakePort(callback)
        module.ports.append(port)
        return port

    module.open_input = open_input
    monkeypatch.setitem(sys.modules, "mido", module)
    return module


def test_port_names_are_listed_once_each(fake_mido):
    assert MidoInput().port_names() == ["Piano", "Pads"]


def test_no_backend_means_no_ports(monkeypatch):
    module = types.ModuleType("mido")

    def fail():
        raise ImportError("no rtmidi")

    module.get_input_names = fail
    monkeypatch.setitem(sys.modules, "mido", module)
    assert MidoInput().port_names() == []


def test_keys_pressed_and_released_reach_the_callback(fake_mido):
    heard = []
    midi = MidoInput()
    midi.open("Piano", lambda pitch, velocity: heard.append((pitch, velocity)))
    receive = fake_mido.ports[0].callback
    receive(SimpleNamespace(type="note_on", note=60, velocity=90))
    receive(SimpleNamespace(type="note_on", note=60, velocity=0))
    receive(SimpleNamespace(type="note_off", note=62, velocity=40))
    receive(SimpleNamespace(type="control_change", control=7, value=100))  # volume: no note
    receive(SimpleNamespace(type="control_change", control=64, value=127))  # no pedal callback
    assert heard == [(60, 90), (60, 0), (62, 0)]


def test_the_sustain_pedal_reaches_its_own_callback(fake_mido):
    pedal: list[bool] = []
    MidoInput().open("Piano", lambda _pitch, _velocity: None, pedal.append)
    receive = fake_mido.ports[0].callback
    receive(SimpleNamespace(type="control_change", control=64, value=127))
    receive(SimpleNamespace(type="control_change", control=7, value=127))  # volume, not pedal
    for depth in (100, 90, 70):  # a half pedal sends every depth: still down
        receive(SimpleNamespace(type="control_change", control=64, value=depth))
    receive(SimpleNamespace(type="control_change", control=64, value=0))
    receive(SimpleNamespace(type="control_change", control=64, value=10))
    assert pedal == [True, False]


def test_opening_another_port_closes_the_first(fake_mido):
    midi = MidoInput()
    midi.open("Piano", lambda *_: None)
    midi.open("Pads", lambda *_: None)
    assert fake_mido.ports[0].closed and not fake_mido.ports[1].closed
    midi.close()
    midi.close()
    assert fake_mido.ports[1].closed


def test_a_port_that_cannot_open_says_so(fake_mido):
    with pytest.raises(RuntimeError, match="Broken"):
        MidoInput().open("Broken", lambda *_: None)
