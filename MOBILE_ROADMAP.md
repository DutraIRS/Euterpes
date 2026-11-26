# Mobile roadmap

The work on Euterpes for phones and tablets: Android now, iOS later. It lives on the
`android-port` branch with the app itself (`android/`); the desktop and the shared core
(`euterpes/`, including `euterpes/mobile.py`, the app's facade) are planned in
[ROADMAP.md](ROADMAP.md), whose rules apply here too: a task is finished only when its tests
pass, ruff and mypy are clean, it has a CHANGELOG entry, and its docs page says how to use it.
How the app is built and run is in [docs/android.md](docs/android.md); why Chaquopy and
Jetpack Compose, in [ADR 7](docs/adr/007-android-with-chaquopy.md).

## How to read this page

As in [ROADMAP.md](ROADMAP.md#how-to-read-this-page): `[✓]` done beyond doubt, `[x]` done as far
as is known, `[ ]` to do, including what is partly done (its notes say how far). The task names
keep the letters they had in ROADMAP.md, so older notes and commits still find them. A desktop
task that also asks for something on Android (C17, G24) stays in ROADMAP.md and says so there.

**Count (2026-11-24):** 0 of 2 done; 2 to do (the Android app is in alpha).

## A. The app (M10)

- [ ] **M2 Android and iOS (M10)**, with every dependency and asset bundled. *2026-11-23:*
  Android begun, tablets first, on branch `android-port`:
  Chaquopy and Jetpack Compose over the shared core through `euterpes/mobile.py`, as in
  ZettelApp, since `pyside6-android-deploy` needs a Linux or macOS host (ADR 7).
  *Tablets, part one (checked on a tablet-sized emulator, light and dark):* the desktop's window
  (rail, bottom bar), the Write page (ribbon, coloured text panel, the score engraved on A4
  with playback and its cursor), the Library, the Metronome and the Tuner's tone, Options'
  themes; see [docs/android.md](docs/android.md). *Part two:* editing on the staff with the
  desktop's palette and commands (shared in `core/symbols.py` and `core/lilypond/commands.py`),
  Undo and Redo, the editable text. *Phones, part one (portrait first, one app switching layout
  below 600 dp wide or 480 dp high):* Write, Practice, Composition, Library and Options along
  the bottom, the Tuner and the Metronome from the bar of controls, a slim top bar, Edit or read,
  the ribbon's tabs as a panel, the text in place of the score, and the score reflowed on narrow
  paper (100 mm) so the staff stays readable ([android/PHONES.md](android/PHONES.md)). *Part
  three:* the tuner listens (the desktop's YIN tracker, in Kotlin), the microphone's global mute,
  Options as a page, an adaptive icon; New and Save, scores kept under *My Scores* in the library.
  *2026-11-24:* Export as on the desktop (PDF on A4, PNG, SVG with the glyphs as outlines, MIDI,
  WAV from the desktop's additive synthesiser carried into Kotlin, MusicXML, a LilyPond copy),
  through Android's file picker; MP3 says why not (Android has no MP3 encoder).
  Open: lyrics and titles, Practice, Composition, the desktop's soundfonts, import, MP3, Scroll
  and Follow; iOS (the core and the layouts carry over; the screens and Chaquopy do not).

## B. Sound

- [ ] **C19 Soundfonts on Android: render first, then play** (decided with the user, 2026-11-24;
  the alternatives are in the history of `discussion_topics.md`). Android plays through its own
  MIDI synthesiser, which loads no soundfonts; instead of a real-time sequencer, the performance
  is rendered with the soundfont (the desktop's `dsp/sf2.py` and `dsp/soundfont.py` carried into
  Kotlin, as the WAV export's synthesiser was) and the recording played with `AudioTrack`.
  *When it renders* (the user): not at every edit, only when the score is **saved** (in the
  background, so playing after saving starts at once) or when **Play** is pressed after an
  unsaved edit (a few seconds' wait, shown); also when the tempo is let go at a new value. *Kept
  apart, mixed while playing*, so switching them is instant: the metronome's clicks (and, with
  Practice, each staff). *What it costs*, accepted: a held note falls silent while Practice's
  wait mode holds; an edit is heard after the next save or play; about 5 MB a minute of music
  (a long piece streamed from the cache). *Later, with Practice:* a small real-time player for
  single notes (the on-screen keyboard, the tuner's tone in a soundfont's instrument). Options on
  Android: the three downloads (see `discussion_topics.md` on Best's size), any `.sf2` through
  Android's file picker, Use and Delete. *Done when* a piece plays in a downloaded soundfont with
  the cursor exact, saving then playing starts at once, an unsaved edit renders before playing,
  and the metronome switches mid-play without a render.
