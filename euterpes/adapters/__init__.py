"""The real implementations of the ports in :mod:`euterpes.core.ports`.

Each module wraps one outside thing: the sound card, the system clock, a MIDI port, an external
program. An adapter may import its own third-party library, ``euterpes.core`` and
``euterpes.dsp``, and never Qt. Only ``euterpes.app`` creates adapters.
"""
