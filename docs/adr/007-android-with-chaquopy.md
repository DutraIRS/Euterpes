# 7. Android with Chaquopy and Jetpack Compose

Status: accepted, 2026-11-23.

## Context

PLAN.md section 5.11 planned the Android port on `pyside6-android-deploy` with a new Qt Quick
interface. That tool runs only on a Linux or macOS host; Euterpes is built on Windows, with no
WSL distribution. The user's other program, ZettelApp, already ships on Android another way, with
the same layering as Euterpes: a pure-Python core under a desktop interface.

## Decision

The Android app is a native Kotlin and Jetpack Compose app that embeds Python through
**Chaquopy** (Python 3.12), as ZettelApp's is. It drives the same core as the desktop through a
small Qt-free facade, `euterpes/mobile.py`, whose functions take and give plain values and JSON.
The Gradle project is `android/`; its build copies the `euterpes` package into the app without
`ui/`, the desktop adapters and the command line.

What each side does:

- **Python (shared):** reading LilyPond, the engraver's layout (the same display list the
  desktop paints), the timeline and the play order, the MIDI file, the library and its seed.
- **Kotlin (Android's own):** the screens, drawing the display list on a Canvas with Bravura,
  sound (the metronome's clicks and the tuner's tone through `AudioTrack`, the score through
  Android's built-in General MIDI synthesiser), settings.

## Consequences

- Builds on Windows with Android Studio's SDK and JDK; no Linux host needed.
- The score is engraved by the same code on both platforms, so what Android shows is what the
  desktop shows.
- The interface is written twice (Qt Widgets, Compose). The Compose screens copy the desktop's
  layout, colours (`Theme.kt` mirrors `ui/theme.py`), icons and words, to keep the two alike.
- numpy (the `dsp` layer) is not used on Android yet: playback uses the system synthesiser rather
  than the desktop's, and the tuner cannot listen until the pitch detector runs there.
- iOS remains open; this decision does not cover it.
