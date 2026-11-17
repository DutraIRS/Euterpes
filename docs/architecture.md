# Architecture

Euterpes is five layers, and a test (`tests/test_architecture.py`) fails the build when an
import breaks a rule.

```text
ui/         Qt widgets. The only package that imports PySide6 widgets.
services/   Use cases without Qt: the open document, playback, practice, importing.
adapters/   Hardware and external programs: sound card, MIDI ports, LilyPond, OMR engines.
dsp/        Signal processing with numpy: synthesiser voices, clicks, pitch tracking.
core/       The domain in pure Python, standard library only: the LilyPond subset, the
            score model, timing, engraving layout, practice logic, and the ports.
```

- `core` imports only the standard library.
- `dsp` imports numpy and `core`.
- `adapters` import their third-party library, `core` and `dsp`; never Qt.
- `services` import `core` only. They receive adapters as constructor arguments.
- `ui` may import everything. Nothing imports `ui` except `app.py`, the composition root.

Every outside dependency — the clock, the sound card, the MIDI port, the synthesiser, the
print engraver, the recognition engines — is a small `Protocol` in `core/ports.py`, with a
fake in the tests. This is what lets the whole program be tested without hardware and ported
by rewriting only `adapters/` and `ui/`.

The decisions behind this structure are the [decision records](https://github.com/DutraIRS/Euterpes/tree/main/docs/adr): the stack (ADR 1), the layers (ADR 2), the text as the single source of truth (ADR 3), the two engravers (ADR 4) and the one clock (ADR 5).

## The core modules

| Module | Job |
|---|---|
| `core/pitch.py` | Spelled pitches, intervals, key signatures, MIDI numbers |
| `core/duration.py` | Notated durations as exact fractions of a whole note |
| `core/model.py` | The score model: events, voices, staves, bars, repeats |
| `core/bars.py` | Cutting written time into bars |
| `core/timing.py` | Tempo map, play order, bars and beats |
| `core/playback.py` | Score to timed sounding notes |
| `core/metronome.py` | Click schedules, count-in, tap tempo |
| `core/transport.py` | Play, pause, seek, loop, tempo scale, hold |
| `core/midifile.py` | A minimal Standard MIDI File writer |
| `core/lilypond/` | Lexer, parser, interpreter, writer, edits, document |
| `core/engraving/` | The live engraver's layout |
| `core/practice/` | Expected notes, followers, assessment, segmentation |
