# ADR 1: Python with PySide6

Status: accepted (2026-11-16)

## Context

The program needs a desktop interface on Windows first, portability to Linux, Android and iOS
later, exact arithmetic for musical time, and audio/MIDI close to the metal. The author's
existing projects (ZettelApp, also PySide6) supply proven packaging and CI recipes.

## Decision

Python 3.12+ with PySide6-Essentials for the interface, numpy for signal processing,
PortAudio (through sounddevice) for sound and RtMidi for MIDI.

## Consequences

- The toolchain matches ZettelApp, so packaging, CI and the website mechanism are copied
  rather than invented.
- PySide6 ships `pyside6-android-deploy` and `pyside6-ios-deploy`, which keeps the mobile
  milestones open. iOS cannot bundle numpy yet, so numpy stays inside `dsp/`.
- PySide6-Essentials has no QtMultimedia, which is why sound goes through PortAudio.
- A pure-Python `core/` keeps the domain testable without Qt, numpy or any device.
