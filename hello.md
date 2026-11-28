## 2. Hard rules

1. **Layering.** `core/` = standard library only. `dsp/` = numpy + `core`. `adapters/` = their own third-party library + `core` +
   `dsp`, never Qt. `services/` = `core` only. Nothing imports `ui/` except `app.py`. `tests/test_architecture.py` enforces it:
   run it after adding any import.
2. **The text is the truth** ([ADR 3](docs/adr/003-text-is-truth.md)). A score is a `.ly` file. A GUI edit is a pure function that
   returns text edits; never mutate a score model and write it back. What you do not understand, keep verbatim.
3. **Exact time.** Positions and lengths are `Fraction`s of a whole note; convert to float seconds only at the edge.
5. **Decide in `core`, draw in the interface** ([ADR 11](docs/adr/011-one-core-every-platform.md)). What a mode enables, what Delete
   does, what a mark may attach to: computed in `core`, returned as data; Qt and Compose only draw it.
8. **No AGPL code is bundled** (Euterpes is public domain, `Unlicense`). Audiveris and homr are AGPL: external, optional only.

```
.venv/Scripts/python -m pytest                       # all tests (Windows; .venv/bin/ elsewhere)
.venv/Scripts/python -m pytest -m "not lilypond"     # skip tests that need LilyPond
.venv/Scripts/python -m pytest -m "not hardware"     # skip tests that need real devices
.venv/Scripts/python -m ruff check .   ;   ruff format .   ;   python -m mypy      # strict, over core/ and services/
.venv/Scripts/python -m euterpes                     # run the app;  euterpes-cli check|render|export ...
```
Build and installer: the command at the top of `ROADMAP.md`. LilyPond 2.24.4 and 2.26.0 are installed on the author's machine.

## 3. The repo in one screen

| Path | What is there |
|---|---|
| `euterpes/core/` | the domain: `lilypond/` (lexer, parser, interpreter, edits), `engraving/` (the live engraver), `exporters/`, `importers/`, `practice/`, `ports.py`, `transport.py`, `symbols.py` |
| `euterpes/dsp/` | numpy signal processing: `sf2.py`, `soundfont.py`, `synth.py`, `offline.py` (render), `pitch.py`, `tone.py`, `click.py` |
| `euterpes/adapters/` | audio, MIDI, LilyPond, Audiveris (`omr.py`), ffmpeg/MP3/video, PDF, downloads, updates |
| `euterpes/services/` | use cases over `core` |
| `euterpes/ui/` | the Qt interface (about 19k lines: `main_window.py`, `score_view.py`, `ribbon.py`, `palette.py`, `practice_panel.py`, `tuner.py`, ...) |
| `euterpes/mobile.py` | the Qt-free facade the Android app calls |
| `android/` | Kotlin + Jetpack Compose + Chaquopy app (builds by copying `euterpes/` without `ui/`) |
| `tests/` | mirrors the package; `fixtures/scores/`, `fakes.py`, `builders.py` |
| `tools/`, `packaging/`, `website/`, `docs/` | site and screenshot tools, installers (Windows, Linux, Flatpak, Store), the website, the user docs (`docs/*.md`, rendered to the site) |

Library pieces for tests and demos: `euterpes/resources/library_seed/` (Bach, Beethoven, Chopin, Debussy, Mozart, Petzold,
Rachmaninoff, Seikilos). Evidence screenshots live in the git-ignored `scratch/`.

## 4. The decisions, summarised

| ADR | Decision | Status |
|---|---|---|
| [1](docs/adr/001-python-with-pyside6.md) | Python 3.12+, PySide6, numpy, PortAudio (sounddevice), RtMidi. Same toolchain as the author's ZettelApp. numpy stays inside `dsp/` | accepted |
| [2](docs/adr/002-the-layers.md) | Five layers, enforced by a test that reads imports; every outside dependency is a `Protocol` in `core/ports.py` | accepted |
| [3](docs/adr/003-text-is-truth.md) | The score is a `.ly` file; the parser reads a documented LilyPond subset and leaves the rest untouched; each GUI edit is `(Document, Selection, Command) -> list[TextEdit]`; the parser tolerates unknown input | accepted |
| [4](docs/adr/004-two-engravers.md) | A built-in live engraver (pure Python, Bravura font) for the interactive view; LilyPond, if installed, for print-quality PDF and preview | accepted |
| [5](docs/adr/005-one-clock.md) | The audio stream's sample clock is the one clock: synth, metronome and cursor all read it (amended by ADR 8) | accepted |
| [6](docs/adr/006-score-format.md) | The score file stays plain LilyPond; library data (practice logs, recordings) lives beside it; maths would come in as pictures | accepted |
| [7](docs/adr/007-android-with-chaquopy.md) | Android = Kotlin + Compose + Chaquopy over the shared core, through `euterpes/mobile.py` | accepted |
| [8](docs/adr/008-render-first-playback.md) | Score playback is **rendered first** (worker process, ahead of the playhead), from a **content-addressed cache** keyed on parsed events, not text | accepted |
| [9](docs/adr/009-read-and-edit.md) | **Read and Edit** states; **four kinds of tool** (Place, Mark, Move, Change) that **arm first — the selection never wins** (amended 2026-11-27); Copy, Paste, Delete and Transpose are selection commands above the ribbon; stamping and drag-and-drop; **overwrite only**; bars create/read/update/delete | accepted |
| [10](docs/adr/010-extending-the-score-text.md) | Native LilyPond first; custom `\header` fields; a self-contained no-op function block Euterpes owns; no comments for structure; sidecar for library data | accepted |
| [11](docs/adr/011-one-core-every-platform.md) | Algorithms live once in the shared Python core; Kotlin ports need a measurement and a parity test; decide in core, draw in the interface | accepted |

## 6. What to implement, in what order

Task IDs are in `ROADMAP.md`, each with its *Done when*. **Do them in this order**; steps in the same group can run in parallel.
A step is not done until its tests pass, ruff and mypy are clean, it has a CHANGELOG entry and its docs page says how to use it.

**Group B: the Edit track (strict order; this is the heart of the product — start here)**
5. **ED1** Read and Edit (Read can change nothing; click sets the playback start; Edit selects).
6. **ED2** placing: stamp and drag-and-drop *(needs 5)*. In parallel with it: **ED4** bar tools *(needs 5)*.
7. **ED3** tool kinds, arming (every tool arms; the selection never wins), the selection-command group above the ribbon, the hint line, and classify **every** ribbon button in UX-SPEC *(needs 5)*.
8. **ED5** overwrite rules and paste *(needs 6)*.
9. **ED16** the rest of the span tools: hairpin, pedal, 8va, trill line *(needs 6, 7)*; **ED15** the Move tool *(needs 6, 8)*.
10. **ED6** ghost grid *(needs 8)*, **ED7** live preview *(needs 6)*, **ED8** chord symbols above notes *(needs 6)*.
11. **UI1** the ribbon at 150 % *(after 7)*; **QA7** screenshots *(after 5 to 7 settle)*.

**Group C: import (starts when the user supplies pages)**
12. **IM1** OMR bake-off: Audiveris vs oemer vs homr on at least 10 real pages; choose one portable engine behind `OmrEngine`
    *(needs the user's pages; read each licence from its repo)*. Then **IM2** the correction view *(needs 12, 5)*. **SC3** MusicXML marks any time.

**Group D: playback**
13. **PL3** render-first playback *(needs PL1 tiers B to D)*. Build in this order: per-staff cache keyed on event hashes; worker
    process and render-ahead; live stem mixing; chunks of about 4 bars with the entering state in the key; cache bounds and
    *Render everything again*; one engine for the WAV/MP3 export. Amend ADR 5 when you do.
14. **PL4** a sound for each instrument *(needs 13)*; **ED10** voices one at a time *(needs 13)*; **PL5** follow the cursor (check G21 first).

**Group E: Android (can start in parallel with B; it is a separate Kotlin tree over a frozen core API)**
15. **AN1** a sideloaded alpha from `main` to 3 to 5 students, as it is.
16. **AN2** run `dsp` on Android and audit the Kotlin duplicates against ADR 11's table *(needs PL1 phone numbers)*.
17. **AN3** soundfonts through the shared engine *(needs 13, 16)*; **AN6** touch version of Read, Edit and placing *(needs 6)*;
    **AN5** import from storage *(needs 12)*; **AN4** Practice on Android *(needs PR1 and 16)*.


## 7. Working one task

Read its entry in `ROADMAP.md`, the ADR it cites and the matching part of `UX-SPEC.md`. If the entry names a gate that is not met, stop.

## 8. Traps

- Do **not** build a click-the-staff-first rule for marks.
- Do **not** hide Euterpes commands in `%` comments or ask LilyPond to parse them (ADR 10); Euterpes reads them itself.
- Do **not** re-implement an algorithm in Kotlin without a row in ADR 11's table, a measurement and a golden-vector parity test.
- Do **not** write a Kotlin soundfont renderer; Android uses the shared engine (ADR 8, 11).
- Do **not** write into the `.ly` text for the ghost grid or for previews; nothing is written until a note lands.
