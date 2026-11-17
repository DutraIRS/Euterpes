"""MIDI keyboards through ``mido`` and its RtMidi backend."""

from __future__ import annotations

from collections.abc import Callable
from typing import Any


class MidoInput:
    """A ``MidiInput`` that listens to one MIDI port at a time."""

    def __init__(self) -> None:
        self._port: Any = None

    def port_names(self) -> list[str]:
        """The MIDI inputs connected now; empty when MIDI cannot be used at all."""
        try:
            import mido

            return list(dict.fromkeys(mido.get_input_names()))
        except Exception:  # a missing or broken MIDI backend means no ports
            return []

    def open(self, name: str, on_note: Callable[[int, int], None]) -> None:
        """Listen to a port: ``on_note(pitch, velocity)`` for each key, velocity 0 on release.

        Raises:
            RuntimeError: If the port cannot be opened.
        """
        self.close()
        import mido

        def receive(message: Any) -> None:
            if message.type == "note_on":
                on_note(message.note, message.velocity)
            elif message.type == "note_off":
                on_note(message.note, 0)

        try:
            self._port = mido.open_input(name, callback=receive)
        except Exception as error:  # the backend raises its own error types
            raise RuntimeError(f"cannot open the MIDI input {name}: {error}") from error

    def close(self) -> None:
        """Stop listening. Does nothing if no port is open."""
        port, self._port = self._port, None
        if port is not None:
            port.close()
