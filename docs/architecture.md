# Architecture

Euterpes is five layers, and a test (`tests/test_architecture.py`) fails the build when an import breaks a rule.

```text
ui/         Qt widgets. The only package that imports PySide6 widgets.
services/   Use cases without Qt: the open document, playback, practice, recording, importing.
adapters/   Hardware and external programs: sound card, MIDI ports, LilyPond, homr, MP3, Ogg.
dsp/        Signal processing with numpy: synthesizer voices, soundfonts, clicks, pitch tracking.
core/       The domain in pure Python, standard library only: the LilyPond subset, the
            score model, timing, engraving layout, practice logic, and the ports.
```

- `core` imports only the standard library.
- `dsp` imports numpy and `core`.
- `adapters` import their third-party library, `core` and `dsp`; never Qt.
- `services` import `core` only. They receive adapters as constructor arguments.
- `ui` may import everything. Nothing imports `ui` except `app.py`, the composition root, `__main__.py`, and `cli.py` with `cli_tools.py`, which paint pictures offscreen with the engraver's painter.
- `mobile.py`, the Android app's facade, and its `mobile_*.py` parts import `core`, `dsp`, `services`, `paths` and `i18n`, `omr_worker` with homr for the camera scan, and latex2mathml for LaTeX blocks; never Qt nor `ui`.

Every outside dependency (the clock, the sound card, the MIDI port, the synthesizer, the print engraver, the recognition engines, the MP3 encoder) is a small `Protocol` in `core/ports.py`, with a fake in the tests. This is what lets the whole program be tested without hardware.

Three rules shape the code:

1. **The text is the truth.** A score is a `.ly` file. Edits made on the staff are pure functions that return text edits (`core/lilypond/note_edits.py`, `editing.py`); the score model is never changed and written back.
2. **Exact time.** Written positions and lengths are `Fraction`s of a whole note. They become float seconds only at the edge.
3. **Ports, not hardware.** A port is added together with its first user.

The decisions behind this are the [decision records](https://github.com/DutraIRS/Euterpes/tree/main/docs/adr): the stack (ADR 1), the layers (ADR 2), the text as the single source of truth (ADR 3), the two engravers (ADR 4), the one clock (ADR 5), the score format that stays LilyPond (ADR 6), Android with Chaquopy (ADR 7), playback rendered first (ADR 8), reading and editing (ADR 9), adding to the score text (ADR 10), one core for every platform (ADR 11) and silent commands (ADR 12).

## The core modules

| Module | Job |
|---|---|
| `core/pitch.py`, `duration.py` | Spelled pitches, keys, intervals; durations as exact fractions |
| `core/model.py` | The score model: events, voices, staves, bars, repeats |
| `core/lilypond/` | Lexer, parser, interpreter, writer, text edits, document |
| `core/editing/` | The staff's tools as plain data, shared by the desktop and Android: armed tools, selections, placements, bar actions |
| `core/bars.py`, `timing.py` | Cutting time into bars; tempo map, play order |
| `core/playback.py` | Score to timed sounding notes |
| `core/metronome.py`, `transport.py`, `looping.py` | Clicks and count-in; play, seek, tempo; loop and tempo ramp |
| `core/engraving/`, `engraved.py` | The live engraver's layout; LilyPond's engraved result |
| `core/practice/` | Expected notes, followers, judging, calibration, weakness statistics, suggestions |
| `core/exercises/` | The exercises' music (phrase plans, rhythms, melodies) and the dictation's marking |
| `core/recording.py`, `transcription.py` | Notes played live, turned into a score; the one voice heard in a recording, written down |
| `core/importers/`, `core/exporters/` | MusicXML, MEI, ABC, MIDI and LaTeX in, with the repairs a scanned page needs; MusicXML out |
| `core/carrier.py` | The copy of the score inside every exported file |
| `core/latex_page.py` | A LaTeX block as a web page with MathML, for a phone with no TeX |
| `core/instruments.py`, `tuning.py` | Instrument ranges; tuner maths and strings |
| `core/library.py` | The library's piece metadata |
| `core/midifile.py` | A minimal Standard MIDI File writer |

## The other layers

| Layer | Examples |
|---|---|
| `dsp/` | `synth.py` (built-in voices), `sf2.py` and `soundfont.py` (SoundFont 2 files), `switching.py`, `offline.py` (render to samples), `flac.py` (FLAC export, numpy only), `pitch.py` (YIN), `click.py`, `woodblock.py` (the rhythm game's sound) |
| `adapters/` | `audio.py` (sound card), `midi.py`, `lilypond.py`, `omr.py` (homr, run by `omr_worker.py` in a process of its own; the `omr_*.py` modules beside the worker in `euterpes/`, about eighty of them, each read or mend one thing on a page, such as its words, hairpins or pedal), `mp3.py` (LAME), `ogg.py` (Ogg Vorbis, through soundfile), `sound_files.py` (recordings, through miniaudio), `updates.py`, `downloads.py` (soundfonts and Tectonic, checked by SHA-256) |
| `services/` | `session.py`, `player.py`, `render_playback.py`, `practice.py`, `progress.py`, `recorder.py`, `library.py`, `importing.py`, `listening.py` |
| `ui/` | `main_window.py` (the wiring; `window_parts.py` builds its parts, the `*_controller.py` files hold its features), the pages, `exercises.py` (the exercise tabs), `staff_editor.py` (staff gestures to text edits), `score_view.py`, `theme.py`, `tutorial.py` |

Mutable state lives in a few services; the model in `core` is frozen (`slots` dataclasses).
