# ADR 11: One core, every platform

Status: **accepted** as a direction (2026-11-26); the audit it asks for is ROADMAP item AN2.
Amends ADR 7 (`007-android-with-chaquopy.md`, which exists only on the `android-port` branch until it merges).

## Context

ADR 7 shares the Python core with the Android app but keeps the sound and the pitch tracker in Kotlin, and
says "numpy is not used on Android yet". That was a stopgap, and it has grown: the WAV synthesiser and the
tuner's YIN tracker already exist twice, and the soundfont renderer (C19) was about to be a third.
Every duplicate is a bug waiting to diverge. The user's rule: Android reuses as much code as possible, and the
backbone features are platform independent and reusable across the board.

## Decision

1. **Algorithms live once, in the shared Python core** (`core`, `dsp`, `services`). A platform supplies
   only what is truly its own: the interface toolkit, audio input and output, file pickers, permissions.
2. **Decide in core, draw in the interface.** What is enabled, what a label says, which mode applies, which
   mark may attach to which note: computed in `core` and returned as plain data. Qt and Compose only draw it.
3. **Android runs `dsp` (numpy) through Chaquopy.** Chaquopy publishes numpy builds (the version for
   Python 3.12 is to be confirmed). ADR 7's "not yet" is withdrawn as a design.
4. **Audio I/O stays thin Kotlin.** Capture buffers and playback buffers pass to and from Python; the tuner's
   YIN runs in Python on those buffers. If a measurement shows the hop is too slow, port the one function.
5. **A Kotlin implementation of an algorithm needs a row in the table below**: the measurement that
   justifies it, a golden-vector test that checks it against the Python result, and its owner. No row, no
   port.
6. **Playback is the shared render engine** of [ADR 8](008-render-first-playback.md), not a Kotlin
   soundfont renderer. Its measured speed on a real phone is the gate for items 3 and 6.
7. **A new platform is a set of adapters** for the ports in `core/ports.py`, never a fork.

| Kotlin implementation today | Why | Parity test | Verdict |
|---|---|---|---|
| WAV additive synthesiser | Android has no numpy yet | none | to replace with the shared engine (AN2) |
| YIN tracker (`YinTrackerTest`) | real-time microphone | Kotlin test only | to audit: call the Python one |
| Drawing the display list on a Canvas | the toolkit differs | n/a | stays (drawing is the platform's) |
| Soundfont renderer (C19, planned) | system synthesiser has none | none | **do not build**; ADR 8 |

## Consequences

- Fewer lines to maintain and one behaviour to test; a fix lands everywhere.
- The Android build grows by numpy's size (to be measured; part of spike PL1).
- The interface is still written twice (Qt Widgets, Compose); item 2 keeps both thin.
- iOS is not covered; it would need the same adapters and a different embedding of Python.
