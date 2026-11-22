# Euterpes: project plan

Working name: **Euterpes** (Εὐτέρπης, "of Euterpe", the Muse of music). Written on 2026-11-16. Nothing is committed yet.

This is the plan for the program in your brief: a free, public-domain program for writing, hearing and
practicing music, for Windows first, then Linux, Android and iOS.

How to read it:

- Section 1 is the short version.
- Section 3 lists the decisions that are yours. Each has a default that I build on unless you say
  otherwise. Every one can be changed later, and the table says what a change costs.
- Sections 5 and 6 are the design. Sections 7 to 11 say how it is built, tested, shipped and documented.
- Section 13 says exactly what exists on this machine today and what I could not verify.

## 1. The short version

- **Stack.** Python 3.12+ with PySide6 (Qt), like ZettelApp. A pure-Python core, numpy for signal
  processing, PortAudio for sound and RtMidi for MIDI.
- **The LilyPond text is the single source of truth.** The program parses a documented subset of
  LilyPond into a score model and leaves everything else untouched. Editing in the GUI is implemented
  as precise edits of that text, so the two views cannot drift apart and there is one undo history.
- **Two engravers.** A built-in live engraver draws the interactive score instantly, on every
  platform, with no external program, and lays the music out at constant speed when asked. LilyPond
  itself produces the print-quality output and an engraved preview when it is installed.
- **One clock.** The sample clock of the audio stream drives the synthesiser, the metronome and the
  cursor, so they cannot drift.
- **Practice** compares a stream of performed notes with the expected notes. MIDI and the microphone
  both produce that stream. A follower decides whether the music waits for you or keeps its tempo.
- **Sheet-music OCR** runs through external recognition engines (Audiveris first) that write MusicXML.
  Our own importer turns MusicXML into LilyPond.
- **Windows packaging** copies ZettelApp (PyInstaller folder, portable zip, Inno Setup installer) and
  adds an MSIX package for the Microsoft Store, which signs it at no cost.
- **Website and docs** are a Rational Web app exported to `website/` for GitHub Pages, like ZettelApp.
- **Quality** is enforced, not promised: layering rules, docstring rules, a complexity cap and a
  coverage gate all run in CI.

## 2. What you asked for

| # | Requirement |
|---|---|
| R1 | Open source, released under the Unlicense. |
| R2 | Windows first. Linux, Android and iOS must stay possible. |
| R3 | An Ancient Greek name. |
| R4 | Code that is well documented, tested, SOLID, DRY and KISS. |
| R5 | Website and docs on GitHub Pages, built with Rational Web. |
| R6 | Windows bundling as in ZettelApp. Free publication in the Microsoft Store to avoid paying for signing. |
| R7 | OCR of sheet music into LilyPond. |
| R8 | An editable score, through a GUI or through the LilyPond text. |
| R9 | A synthetic performance of the music. |
| R10 | A metronome. |
| R11 | A moving bar that shows the position, with an option that spaces bars and notes so the bar moves at constant speed. |
| R12 | Practice: (a) MIDI input compared with the sheet, (b) microphone input matched with the sheet, (c) an accompaniment that either waits when you stop or does not. |
| R13 | In the spirit of Metronaut and NoteLite, but free, intuitive and easy to use. |

## 3. Decisions that are yours

I build on the default in each row until you say otherwise.

| # | Decision | Default I build on | Why | Cost of changing later |
|---|---|---|---|---|
| D1 | The name | **Euterpes**, your suggestion | The genitive of Euterpe, the Muse of music: "of Euterpe". No program or package uses the exact form, and `euterpes` is free on PyPI. The plain form Euterpe is crowded in music software, which costs some searchability. See 4.5. | A search and replace of `euterpes` and `Euterpes` plus one folder rename. Cheap before the first release, expensive after a Store listing. |
| D2 | How the score is drawn | A built-in live engraver for the interactive view, LilyPond for print and preview | See 5.5. The interactive view must work without a 127 MB external program, on phones, and with instant feedback. | The live engraver is the largest single module. Dropping it shrinks milestone M2 to a LilyPond SVG viewer and makes LilyPond mandatory. |
| D3 | How users get LilyPond | Detect an installed LilyPond, offer the download page, and let the installer bundle it if it is present at build time | LilyPond is GPL and large. Bundling is legal as a separate program but adds 127 MB. | Packaging only. No code changes. |
| D4 | The first OCR engine | Audiveris as an external program, with homr and oemer as alternatives | Audiveris is the most accurate free engine. NoteLite is built on it. It needs Java, so it stays optional. | Engines are plug-ins behind one interface. Cheap. |
| D5 | Which instrument comes first | MIDI keyboard practice first (M5), then one-voice microphone (M6) | MIDI is exact, so it proves the practice engine before the hard audio work. Tell me what you play and I reorder. | Order of two milestones. |
| D6 | Languages at launch | English app, site and docs, with translation hooks from day one. Portuguese (Brazil) next. | ZettelApp shipped translations in 1.1, not 1.0. | Additive. |
| D7 | GitHub repository | Not created yet. I do not push or publish anything. | Creating a public repo and enabling Pages are outward-facing steps. | None. Say the word and the name. |
| D8 | Lint strictness | ruff with docstring rules (`D`, Google style), a complexity cap of 10 per function, and mypy strict on `euterpes/core` | You asked for documented, simple code. ZettelApp enforces neither. Rational Web already uses mypy strict. | Configuration only. |

Two smaller questions:

- **Minimum Windows version.** I assume Windows 10 21H2 or later, 64-bit, like ZettelApp.
- **Per-score practice settings** such as "my part" or loop points. I plan to keep them in the app's
  data folder at first, and later in a structured comment at the end of the `.ly` file so they travel
  with it.

## 4. What I found

### 4.1 Your conventions

Read from `ZettelApp`, `Rational Web` and `dutrairs.github.io` on your Desktop. The plan follows all of them.

| Area | Convention |
|---|---|
| Language and UI | Python 3.12+, PySide6-Essentials. `core/` has no Qt imports and is tested without a GUI. `ui/` holds the widgets. |
| App modules | `app.py` (start-up, logging, `--self-test`), `paths.py`, `settings.py` (QSettings), `i18n.py` (`_()`, `n_()`, `N_()` with JSON catalogues), `winintegration.py`, `resources/`. |
| Packaging | `packaging/`: PyInstaller one-folder spec, `build.ps1`, `make_version_info.py`, `launcher.py`, Inno Setup `installer.iss`. The build runs the packaged app with `--self-test`, then writes a portable zip, the installer and `SHA256SUMS.txt`. Signing is optional through environment variables. |
| Website | `tools/website.py` is a Rational Web app. `tools/build_site.py` renders `docs/*.md` with markdown-it-py and exports the site to `website/`, which is committed. The site has its own stylesheet, no theme, no runtime and a strict Content-Security-Policy. `pages.yml` deploys it. |
| CI | `ci.yml`: ruff check, ruff format check, pip-audit, a stale-website check, pytest with coverage on Python 3.12 and 3.14, then a PyInstaller build with its self-test. `release.yml` publishes on a `v*` tag. Dependabot watches pip and Actions. |
| Repo documents | `README.md`, `CONTRIBUTING.md`, `SECURITY.md`, `ROADMAP.md`, `CHANGELOG.md` (Keep a Changelog, SemVer), `THIRD_PARTY_NOTICES.md`, `LICENSE` (Unlicense). |
| Style | ruff, line length 100, type hints, small functions, concise docstrings, British spelling in interface text. |

### 4.2 This machine

| Item | State |
|---|---|
| Python | 3.14.7 (also 3.14 free-threaded and 3.11). |
| Inno Setup 6 | Installed for the current user. |
| Windows SDK | 10.0.26100 with `makeappx.exe` and `signtool.exe`. This is what builds the Store package. |
| GitHub CLI | Signed in as `DutraIRS`. `DutraIRS/Euterpes` does not exist. |
| Node.js | Present. The site tests of ZettelApp use it. |
| LilyPond, FluidSynth, Audiveris | Not installed. |
| MIDI devices | None attached. The MIDI library loads and reports the Windows MM backend. |
| Audio | PortAudio 19.7 works through sounddevice. MME, DirectSound, WASAPI and WDM-KS are available. |
| PySide6-Essentials 6.12.0 | Has QtCore, QtGui, QtWidgets, QtSvg and QtPrintSupport. It does **not** have QtMultimedia or QtPdf, which live in PySide6-Addons. Sound therefore goes through PortAudio. |

### 4.3 External facts

| Fact | How I know |
|---|---|
| LilyPond 2.26.0 is the current stable release (April 2026). The Windows build is a 127 MB folder with `lilypond.exe`, its own Python and `musicxml2ly`. | Release page. I downloaded and listed the archive. |
| The SVG backend of LilyPond writes one SVG file per page. With point and click on (the default for PDF and SVG), each drawn object is wrapped in `<a xlink:href="textedit://FILE:LINE:CHAR:COLUMN">`, so every drawn note points at its place in the source. `-dpoint-and-click=note-event` limits the links to notes. | LilyPond 2.26 documentation and backend source (`output-svg.scm`, `framework-svg.scm`). |
| `-dinclude-settings=FILE` includes a settings file before the score is processed. This injects layout settings without touching the text the user wrote. | LilyPond 2.26 documentation. |
| Proportional spacing in LilyPond uses `proportionalNotationDuration`, `SpacingSpanner.uniform-stretching` and `SpacingSpanner.strict-note-spacing`. | LilyPond 2.26 documentation. |
| The 2.26 option list has no safe mode. LilyPond runs the Scheme code inside a `.ly` file, so compiling an untrusted file runs untrusted code. | LilyPond 2.26 documentation (the option is absent). |
| Qt for Python 6.12 ships `pyside6-android-deploy` (host Python 3.10 to 3.14) and a new `pyside6-ios-deploy`. The iOS tool needs a macOS host and does not yet support third-party packages with C extensions such as numpy. | Qt 6.12 release post and deployment documentation. |
| The Microsoft Store re-signs MSIX packages with a Microsoft certificate after certification. It does not re-sign MSI or EXE installers. An unsigned MSIX cannot be installed locally, so local testing needs a self-signed certificate. | Microsoft Learn, through a search summary. |
| Store registration is free for individual developers since 2025, and for companies since May 2026. | Windows Developer Blog, through a search summary. |
| Open-source and free apps are allowed in the Store when their author lists them. | Reports of the 2022 policy change. Check the current policy text before submitting. |
| BeeWare Briefcase builds MSI and zip on Windows, not MSIX. This is one reason to stay with PyInstaller. | Briefcase documentation, through a search summary. |
| Audiveris (Java, AGPL-3.0) is the most mature free recognition engine. homr (Python, AGPL-3.0) succeeds oemer (Python, MIT). All write MusicXML. One informal test scored Audiveris 88% and oemer 38% on clean pages. | Wikipedia and one GitHub issue. Treat the numbers as a hint. |
| NoteLite wraps Audiveris (Java 21) and adds a practice mode with a wait mode and a tempo mode, MIDI input for notes and chords, and microphone input for one voice. | Its project page. |
| Metronaut has a mode where the cursor advances when you play the right note, a steady-tempo practice mode, a mode where the accompaniment follows your tempo, microphone or MIDI input, and feedback drawn on the score. | Its store listing and site. |
| Rational Web 0.4.0a2 is the newest release on PyPI. ZettelApp pins 0.3.0a1. | PyPI. |

### 4.4 Not verified

- **I could not run LilyPond.** I downloaded the official 2.26.0 build into my scratch folder to study
  its real output. The permission system blocked running a downloaded program, which is reasonable,
  so I did not work around it. Everything above about the output of LilyPond comes from its
  documentation and source code, not from a run on this machine. The LilyPond bridge (M3) gets
  integration tests that run wherever LilyPond is installed, including CI.
- The Store facts come from search summaries, not from the Partner Center itself.
- numpy on Android. The Android tool of Qt builds on python-for-android, which has a numpy recipe,
  but I have not tested it.

### 4.5 The name

**Euterpes** (Εὐτέρπης) is the genitive of Euterpe, the Muse of music: "of Euterpe". It was your
suggestion, and it is now the working name.

What I checked:

- `euterpes` is free on PyPI, and `DutraIRS/Euterpes` does not exist.
- I found no program, app or repository called Euterpes. A GitHub user account has the name, which
  only matters if you ever want an organisation called that.
- The plain form **Euterpe** is crowded in music software: a self-hosted music streaming server with
  phone and desktop clients (574 stars), the Muse Dash community platform (559 stars), the Haskell
  music library Euterpea, an iOS chord trainer called "Euterpe: Chord+Scale Entry", and a research
  framework for interactive music systems. Euterpe is also the genus of the açaí palm.

What follows from that:

- The exact name is distinct, so the repository, the package and the store listings are free.
- Search engines often read Euterpes as Euterpe, or as a possessive. The repository name, the site
  title and the Store listing should all carry the exact form, next to words such as "music" and
  "LilyPond".
- Some people will type Euterpe. The site explains the name once, near the top.

The candidate before your suggestion was **Melete** (Μελέτη), the Muse of practice. It collides with
`DiegoZC4/Melete`, a choir rehearsal player in the same field (no stars, updated this month), and
with a few unrelated projects.

Other names, should you want one further from Euterpe:

| Name | Meaning | Note |
|---|---|---|
| **Melete** | The Muse of practice, one of the three original Muses with Mneme (memory) and Aoide (song). | Fits the practice side. Has the collision above. |
| **Seikilos** | The Seikilos epitaph is the oldest complete song that survives with its notation. Its text begins "While you live, shine". | The best story for a notation program. Harder to spell and say. |
| **Terpander** | Terpander of Lesbos, by tradition the founder of Greek classical music and of the seven-string lyre. | Distinctive, a little heavy. |
| **Chelys** | The tortoise-shell lyre that Hermes made, the first lyre. | Short. Also the title of a journal about viols. |
| **Aoide** | The Muse of song. | Also a Google voice name. |

Names I ruled out because well-known software already uses them: Melos, Lyra, Orpheus, Amphion,
Odeon, Harmonia.

## 5. Architecture

### 5.1 Layers

```text
ui/         Qt widgets. The only package that imports PySide6 widgets.
services/   Use cases without Qt: the open document, playback, practice, importing.
adapters/   Hardware and external programs: sound card, MIDI ports, LilyPond, recognition engines.
dsp/        Signal processing with numpy: synthesiser voices, clicks, pitch tracking.
core/       The domain in pure Python, standard library only: the LilyPond subset, the score
            model, timing, engraving layout, practice logic, MusicXML import, and the ports.
```

Rules, checked by a test that reads every import statement (`tests/test_architecture.py`):

- `core` imports only the standard library.
- `dsp` imports numpy and `core`.
- `adapters` import their third-party library, `core` and `dsp`.
- `services` import `core` only. They receive adapters as constructor arguments.
- `ui` may import everything. Nothing imports `ui` except `app.py`.
- `app.py` is the composition root, the one place that picks concrete adapters and wires them.

What this buys:

- **Tests without hardware.** Every sound card, MIDI port, clock and external program sits behind a
  small `Protocol` in `core/ports.py`, with a fake in the tests.
- **Portability.** A phone port re-implements `adapters/` and `ui/`. `core/` and `services/` do not
  change. numpy stays inside `dsp/` because iOS cannot bundle it today.
- **A second front end.** Phones need a touch interface in Qt Quick. Because the use cases live in
  `services/` without Qt, the second front end reuses them.

### 5.2 The document: the text is the truth

A score is a plain `.ly` file. Nothing else is stored.

- `Document` is the text plus everything derived from it: tokens, a syntax tree, the `Score` model
  and a list of diagnostics. `parse(text)` builds it. It is immutable. Every change to the text
  builds a new one, off the GUI thread, after a short pause in typing.
- Every editing action in the GUI is a pure function:
  `(Document, Selection, Command) -> list[TextEdit]`. The editor applies the edits as one undo step
  and the document is parsed again.
- The text view and the score view are two views of one text. They cannot disagree. Undo and redo
  are the undo history of the text.

Why not make the model the truth and write LilyPond from it? LilyPond is a programming language with
embedded Scheme. A model can only hold the part we understand, so writing the file back from the
model would destroy everything else: comments, layout tweaks, custom functions. Keeping the text as
the truth preserves all of it by construction, with no extra machinery.

The price is that each GUI edit has to be exact about the text. Two details matter:

- In `\relative` mode a change of one pitch moves every later note. An edit therefore also rewrites
  the octave marks of the next note so that no other note changes.
- A note without a written duration inherits the previous one. An edit that changes or removes a
  duration writes the inherited duration on the following note first.

Both are covered by property tests: after any edit, every untouched note keeps its pitch and length.

### 5.3 The LilyPond subset

Understood from the first milestone:

| Group | Syntax |
|---|---|
| File | `\version`, `\language` (Dutch and English note names), `\header`, `\score`, `\layout`, `\midi`, `\paper`, variables and their use. |
| Staves and voices | `\new` and `\context` with `Staff`, `PianoStaff`, `GrandStaff`, `StaffGroup`, `ChoirStaff`, `Voice`. Sequential `{ }`, simultaneous `<< >>`, the voice separator `\\`. |
| Pitches | Absolute, `\relative`, `\fixed`, accidentals, octave marks, `!` and `?`, `\transpose`. |
| Rhythm | Durations, dots, multipliers, inherited durations, rests `r`, skips `s`, full-bar rests `R`, chords `< >`, chord repeat `q`, ties `~`, `\tuplet` and `\times`, grace notes. |
| Bars | `\time`, `\partial`, `\key`, `\clef`, `\tempo`, `\bar`, bar checks, `\repeat unfold`, `\repeat volta` with `\alternative`. |
| Marks | Slurs, beams, articulations, dynamics, fingerings and text are recognised. The live view draws a basic set from M4. |

Kept in the text but not shown in the live view at first: lyrics, chord names, drum notation, figured
bass, markup, and Scheme code. Each such region gets a diagnostic that says "kept as written, not
shown here". Bar checks that fail are reported, as LilyPond itself does.

The parser never fails. Input it does not understand becomes a diagnostic with its position, and
parsing continues. A fuzz test feeds it random text to prove that.

### 5.4 The score model

Plain frozen dataclasses in `core/model.py`. Time is exact: positions and lengths are `Fraction`s of
a whole note.

| Type | Holds |
|---|---|
| `Pitch` | Step, alteration and octave. Gives MIDI numbers and staff positions. |
| `Span` | Start and end offsets in the text. Every note knows where it was written. |
| `Note` | A pitch, its tie, and the span of its token. |
| `Event` | Onset, length, notes (none for a rest), its notated shape for engraving, marks, voice and span. |
| `Voice`, `Staff`, `StaffGroup` | The structure of the score. |
| `Score` | Staves, time signatures, keys, clefs, tempo marks, bars, the play order of repeats, the header, diagnostics. |

Repeats are written once and played more than once. The model keeps written time. `timing.py` turns
it into performance time with the play order, and maps both ways. The cursor jumps back at a repeat
because it follows written time.

### 5.5 Two engravers

**The live engraver** is ours. `core/engraving/` turns a `Score` into a display list: glyphs, lines,
beams and curves with coordinates in staff spaces, plus where each note is and where each moment in
time is. It is pure Python. `ui/score_view.py` paints the list with the Bravura music font.

**The print engraver** is LilyPond, run as an external program by `adapters/lilypond.py` for PDF
export and for an engraved preview.

Why build a live engraver when LilyPond exists:

1. **It works out of the box.** No 127 MB external program before the first note appears. That
   matters for an intuitive program and for the Store.
2. **It is instant.** LilyPond starts a new process for every change. A live view has to follow
   typing and playing.
3. **It runs on phones.** LilyPond does not.
4. **It gives full control of geometry**, which constant-speed layout and practice marks need.
5. **It is fully testable here and on CI**, with no external program.

What it costs: an engraver is real work. Its scope stays deliberately small, and LilyPond remains
the reference for anything that goes on paper.

Scope of the live engraver in the first release: staves, clefs, key and time signatures, notes,
rests, chords, accidentals with the usual bar rules, ledger lines, stems, flags, automatic and
written beams, dots, ties, tuplets, bar lines and repeat signs, piano braces, several staves, line
breaking, title and composer. Later: slurs, articulations and dynamics (M4), lyrics, cross-staff
beams, finer collision handling.

Bravura is the reference font of the SMuFL standard, under the SIL Open Font License, which allows
bundling. Its metadata file gives glyph boxes and stem anchors, so the layout uses real metrics
without Qt. A small tool extracts just the glyphs we use into `resources/`.

### 5.6 The cursor and constant speed

The layout returns, for every system, a list of time stops: pairs of a moment and an x coordinate.

- **Engraved spacing.** Notes get the space that reads best, so a bar of semiquavers is wider than a
  bar with one long note. The cursor moves in a straight line between neighbouring time stops. Its
  speed changes from note to note, as in most programs.
- **Constant speed** (R11). The x coordinate is a linear function of performance time:
  `x = left + speed × (seconds − seconds at the start of the system)`. One speed applies to the
  whole score, so the cursor moves at the same number of pixels per second everywhere, tempo changes
  included. Systems break at bar lines and stay ragged on the right. Clef and key changes inside a
  system take no time-space.
- Later: an endless single-line strip with a fixed playhead, for the same option.

The LilyPond preview offers the matching option through a settings file passed with
`-dinclude-settings`, using proportional notation. That spacing is proportional to written duration,
not to seconds, so it matches exactly only where the tempo does not change. The preview maps drawn
notes to moments through the point-and-click links.

### 5.7 Time, playback and the metronome

- **One clock.** The sound card consumes samples at an exact rate. The count of samples delivered is
  the clock. The synthesiser, the metronome and the cursor all read it, so they cannot drift.
- **Scheduling ahead.** The audio thread only renders sound. A tick on the GUI thread, 60 times a
  second, hands it every note that starts within the next 100 ms, each stamped with its exact start
  sample. Playback is exact to the sample although the tick is not.
- **The transport** (`core/transport.py`) is a small state machine: play, pause, seek, loop a region,
  scale the tempo, and hold at a gate. It takes the clock as an argument, so tests drive it with a
  fake clock and check every event time.
- **The synthesiser** is a port. The first implementation is a small additive synthesiser in numpy.
  It needs no sound files and is easy to test (render a note, check the spectrum). FluidSynth with a
  SoundFont comes later behind the same port, for realistic instruments.
- **The metronome** clicks on the beats of the time signature, with an accent on the first, an
  optional count-in, and compound metres handled. It also runs alone, without a score, with tap
  tempo.
- When there is no `\tempo`, the tempo is 60 crotchets per minute, which is what LilyPond uses for
  its own MIDI output.

### 5.8 Practice

Both input kinds produce the same thing: a stream of `PerformedNote(onset, pitch, velocity, end)`.

- **MIDI** gives it directly.
- **The microphone** goes through pitch tracking (`dsp/pitch.py`, the YIN method) and then a
  segmenter (`core/practice/segment.py`) that turns stable pitch into notes. This handles one voice
  at a time: singing, wind, strings, a single line on any instrument.

The expected notes come from the part you choose to play. The rest of the score is the
accompaniment.

A **follower** connects the two streams to the transport. It is one interface with several
strategies:

| Mode | Behaviour | Milestone |
|---|---|---|
| **Wait for me** | The transport holds at each expected note until you play it. The accompaniment waits with it. Wrong notes are shown and do not advance. | M5 |
| **Keep tempo** | The music keeps going. Each note you play is matched to the nearest expected note of that pitch inside a time window. Notes are marked correct, early, late, wrong or missed. | M5 |
| **Follow me** | The tempo adapts to your playing, as in Metronaut. | M8 |

Feedback is drawn on the score: colours on the notes, a ghost note where a wrong pitch was played,
and a summary at the end. Practice aids come with it: slow the tempo, loop a passage, count in.

Timing judgements subtract the input delay. A short calibration (tap along with the click) measures
it and stores it.

Chords through the microphone are a research problem. The honest plan is to check whether the
expected chord is present in the sound, which is far easier than transcribing unknown notes. That
is M8, with a measured evaluation set, and until then chords go through MIDI.

Everything here is tested with recorded event lists and synthetic signals. No test needs a device.

### 5.9 Recognition and import

```text
image or PDF -> recognition engine (external) -> MusicXML -> our importer -> LilyPond text -> Document
```

- **Engines are external programs** behind one port: Audiveris first, then homr and oemer. The
  program finds them, says clearly when none is installed, and links to the download. Nothing with
  an AGPL licence is bundled.
- **The MusicXML importer is ours** (`core/musicxml.py`, standard library only). It writes clean
  LilyPond in the subset we understand. It is also a feature on its own: open MusicXML from
  MuseScore and others. `musicxml2ly` stays available as an alternative when LilyPond is installed.
- **Correction view.** Recognition is never perfect. The scan is shown beside the live score so
  mistakes are easy to see and fix.

### 5.10 The ports

All in `core/ports.py`. Small on purpose, one job each.

```python
class Clock(Protocol):
    def now(self) -> float: ...  # seconds, never goes back


class AudioOutput(Protocol):
    sample_rate: int

    def start(self, render: Callable[[int], Samples]) -> None: ...
    def stop(self) -> None: ...
    def stream_time(self) -> float: ...  # seconds of sound delivered: the master clock


class AudioInput(Protocol):
    sample_rate: int

    def start(self, on_block: Callable[[Samples, float], None]) -> None: ...
    def stop(self) -> None: ...


class MidiInput(Protocol):
    def port_names(self) -> list[str]: ...
    def open(self, name: str, on_message: Callable[[MidiMessage], None]) -> None: ...
    def close(self) -> None: ...


class Synth(Protocol):
    def note_on(self, pitch: int, velocity: int, channel: int, at: float) -> None: ...
    def note_off(self, pitch: int, channel: int, at: float) -> None: ...
    def click(self, accent: bool, at: float) -> None: ...
    def silence(self) -> None: ...


class PitchTracker(Protocol):
    def feed(self, block: Samples, time: float) -> list[PitchFrame]: ...


class PrintEngraver(Protocol):
    def find(self) -> EngraverInfo | None: ...
    def engrave(
        self, source: str, fmt: OutputFormat, out_dir: Path, options: EngraveOptions
    ) -> EngraveResult: ...


class OmrEngine(Protocol):
    name: str

    def find(self) -> EngineInfo | None: ...
    def recognise(
        self, pages: Sequence[Path], out_dir: Path, progress: Callable[[float], None]
    ) -> Path: ...  # a MusicXML file
```

### 5.11 Portability

| Layer | Windows (now) | Linux | Android | iOS |
|---|---|---|---|---|
| `core`, `services` | Same code | Same | Same | Same |
| `dsp` | numpy | numpy | numpy (to verify) | Needs a numpy build for iOS, or another implementation of two small ports |
| Sound | PortAudio | PortAudio | Qt Multimedia adapter | Qt Multimedia adapter |
| MIDI | RtMidi | RtMidi | Platform adapter | Platform adapter |
| Print engraver | LilyPond | LilyPond | Not available | Not available |
| Interface | Qt Widgets | Qt Widgets | Qt Quick, new | Qt Quick, new |
| Package | PyInstaller: zip, Inno Setup, MSIX | PyInstaller: AppImage, Flatpak | `pyside6-android-deploy` | `pyside6-ios-deploy` on a Mac |

### 5.12 Security and privacy

- **Opening a file never runs anything.** Our parser reads LilyPond. It does not execute Scheme.
- **LilyPond does run the Scheme in a file.** Before the first LilyPond run on a file the program
  did not create, it asks. Files produced by our own importer are safe by construction.
- **Imports are untrusted.** MusicXML is size-limited, entity declarations are refused, and
  compressed files are checked against decompression bombs.
- **External programs** are started with argument lists, never through a shell.
- **The microphone** is processed in memory. Sound is never written to disk or sent anywhere.
- **No telemetry.** The only network use is an optional update check in builds from outside the
  Store.

## 6. Repository layout

```text
euterpes/
  __init__.py            version, names and URLs, in one place
  __main__.py            python -m euterpes
  app.py                 composition root: logging, settings, wiring, --self-test
  paths.py               data, log and document folders per platform
  settings.py            preference keys and defaults (QSettings)
  i18n.py                _(), n_(), N_() and catalogue loading
  winintegration.py      taskbar identity, dark title bar, .ly association
  core/
    pitch.py             Pitch, intervals, MIDI numbers, key signatures
    duration.py          notated durations as exact fractions
    model.py             Score, Staff, Voice, Event, Note, signatures, spans
    events.py            a tiny observer for the services
    ports.py             Protocols for every outside dependency
    lilypond/
      lexer.py           lossless tokens with positions
      parser.py          tolerant syntax tree; unknown input is kept and reported
      commands.py        the table of known LilyPond commands and their arguments
      interpreter.py     syntax tree to Score: relative octaves, durations, voices, repeats
      writer.py          pitches, durations and whole scores as LilyPond text
      edits.py           GUI commands as lists of text edits
      document.py        Document: text, tokens, tree, score, diagnostics
    timing.py            tempo map, bars and beats, play order of repeats
    playback.py          Score to timed note events
    metronome.py         click schedule and count-in
    transport.py         play, pause, seek, loop, tempo scale, hold
    midifile.py          a minimal Standard MIDI File writer
    musicxml.py          MusicXML and .mxl to LilyPond text
    engraving/
      smufl.py           glyph names, metrics and engraving defaults
      primitives.py      Glyph, Line, Polygon, Curve, Text
      staff.py           pitch to staff position, clefs, ledger lines, accidentals
      rhythm.py          beam groups, stems, flags, tuplets
      spacing.py         engraved spacing and constant-speed spacing
      layout.py          systems, line breaking, display list, anchors, time stops
    practice/
      performed.py       PerformedNote, ExpectedNote, Verdict
      expected.py        the expected notes of the chosen part
      follower.py        WaitFollower and TempoFollower
      assess.py          verdicts and summary figures
      segment.py         pitch frames to performed notes
  dsp/
    synth.py             polyphonic additive synthesiser
    click.py             metronome click sounds
    pitch.py             YIN pitch tracking
  adapters/
    clock.py             the system clock
    audio.py             sound output and input through PortAudio
    midi.py              MIDI input through RtMidi
    lilypond.py          find and run LilyPond; read its SVG and MIDI
    omr.py               Audiveris, homr and oemer as external engines
  services/
    session.py           the open document: load, save, edit, select, diagnostics
    player.py            transport, synthesiser and metronome on one clock
    practice.py          input source, follower and assessment together
    importing.py         recognition and MusicXML import
  ui/
    main_window.py       menus, toolbar and panes
    editor.py            LilyPond text editor with highlighting and diagnostics
    score_view.py        paints the display list, the cursor and practice marks
    transport_bar.py     play, stop, tempo, metronome, constant-speed switch
    note_palette.py      note entry tools
    practice_panel.py    input, mode and results
    metronome_dialog.py  the stand-alone metronome
    settings_dialog.py   options
    theme.py             light and dark palettes
    icons.py             drawn icons
    workers.py           background tasks
  resources/             icon, Bravura font and metrics, locales
tests/                   mirrors the package; fixtures in tests/fixtures/
tools/                   website.py, build_site.py, site_content/, make_icon.py, i18n.py,
                         make_smufl_subset.py, screenshots.py
packaging/               euterpes.spec, build.ps1, launcher.py, make_version_info.py,
                         installer.iss, msix/AppxManifest.xml.in
docs/                    user and developer docs in Markdown; docs/adr/ for decisions
website/                 the exported site (generated and committed, as in ZettelApp)
.github/                 ci.yml, pages.yml, release.yml, dependabot.yml
```

Root documents: `README.md`, `LICENSE`, `CONTRIBUTING.md`, `SECURITY.md`, `ROADMAP.md`,
`CHANGELOG.md`, `THIRD_PARTY_NOTICES.md`, `CLAUDE.md`, `pyproject.toml`, `requirements.txt`,
`requirements-dev.txt`.

## 7. Milestones

The work still to do is listed task by task, each with what makes it done, in
[ROADMAP.md](ROADMAP.md). This section keeps the milestones and the reasoning.

| # | Milestone | What you get | Release |
|---|---|---|---|
| M0 | Foundation | Repository skeleton, tooling, CI, ports, the architecture test | |
| M1 | Score core | The LilyPond subset, the model, edits, timing, playback events | |
| M2 | Write, listen, follow | The first usable program: text editor, live score, playback, metronome, cursor, constant speed, Windows packages | 0.1 |
| M3 | LilyPond bridge | Engraved preview, PDF export, tests against LilyPond itself | 0.1 |
| M4 | Editing on the staff | Note entry and editing with mouse and keyboard | 0.2 |
| M5 | Practice with MIDI | Wait for me, keep tempo, feedback on the score, accompaniment | 0.3 |
| M6 | Practice with the microphone | One voice at a time, tuner, delay calibration | 0.4 |
| M7 | Scanning | Recognition engines, MusicXML import, correction view | 0.5 |
| M8 | Follow me, chords by microphone | Adaptive tempo, chord checking | 0.6 |
| M9 | Linux | Paths, packages, CI builds | |
| M10 | Android and iOS | Touch interface in Qt Quick, platform adapters | |
| M11 | Command-line interface | A scriptable `euterpes` CLI: import, export, convert and render scores without the GUI, for automation and batch pipelines | |
| M12 | Composition | A Composition tab: orchestration tooling (instrument staves, transposition, ranges) and a built-in soundfont with high-quality samples of the main orchestral and band instruments | |
| M13 | Tuner, in depth | Play the reference frequency, on any instrument's sound; a history chart of tuning accuracy over a session, over time | |

Every milestone is done only when: tests pass on Windows and Ubuntu, the coverage gate holds, ruff
and mypy are clean, the feature has its docs page and changelog entry, and the packaged program
passes its self-test.

I submit 0.1 to the Store early on purpose. Certification feedback on a small program is cheap, and
the installer and zip stay the main channel while that settles.

### M0 Foundation

- Root documents, `pyproject.toml`, pinned requirements, ruff, mypy and pytest configuration.
- Package skeleton with the names and URLs in `euterpes/__init__.py`.
- `core/ports.py` and the architecture test.
- The three workflows and Dependabot.
- `CLAUDE.md`, and decision records 1 to 5: the stack, the layers, text as truth, two engravers, one clock.

Done when the checks pass locally, and a test proves the architecture test catches a forbidden import.

### M1 Score core

- Lexer, parser, interpreter, model, writer, edits, document.
- Tempo map, bars and beats, repeats, playback events, metronome schedule, transport, MIDI file writer.

Done when:

- A corpus of at least twelve public-domain pieces gives the expected notes: a single line, a pickup
  bar, triplets, two voices on one staff, a piano score, a four-part chorale, repeats with
  alternatives, changes of tempo and metre, and a file full of things outside the subset.
- Joining the tokens gives back any input exactly (property test).
- The parser never raises on arbitrary text (fuzz test).
- After any edit, every untouched note keeps its pitch and length (property test).
- The transport and metronome give exact event times under a fake clock.
- `euterpes/core` has at least 90% branch coverage.

### M2 Write, listen, follow

- The live engraver and its painter.
- The text editor with highlighting, diagnostics and two-way selection with the score.
- New, open, save, recent files.
- Playback with the built-in synthesiser. Tempo scale. Loop.
- The metronome, with a score and alone.
- The cursor, and the constant-speed switch.
- Settings, light and dark themes, translation hooks, `--self-test`.
- Packaging: folder, zip, installer, MSIX. The website with its first pages.

Done when:

- Layout invariants hold: a higher pitch sits higher, x grows with time inside a system, no bar is
  wider than the line, and constant-speed x is linear in seconds to within 0.01 staff space. Five
  pieces have golden display lists.
- An offscreen test drives the real window: open, type, see the score change, click a note and land
  on its text, play with a fake sound card and see the cursor follow the transport.
- A rendered A4 peaks at 440 Hz within 1 Hz, and 32 voices do not clip.
- The packaged program passes its self-test.
- You have listened to it. Sound quality and delay need ears, not tests.

### M3 LilyPond bridge

- Find LilyPond (PATH, usual folders, Options). Run it with a timeout and cancellation.
- PDF export. Engraved preview from the SVG pages, with clicks mapped to the text.
- The constant-speed settings file. The trust question for foreign files.
- Oracle test: our reading of each corpus piece against the MIDI that LilyPond writes for it.

Done when the integration tests pass with a real LilyPond (CI installs it), the SVG reader is tested
against captured real output, and the oracle test agrees on pitch, onset and length for every piece
inside the subset.

### M4 Editing on the staff

- Note palette, keyboard entry (letters, digits, dot, arrows), mouse entry, delete, ties, chords,
  rests, range selection, copy and paste, transposition.
- Slurs, articulations and dynamics drawn in the live view.

Done when every command has unit tests and passes the property test, a UI test drives each one, and
a 16-bar melody can be entered with the keyboard alone.

### M5 Practice with MIDI

- MIDI adapter and device picker. Choice of your part. Hands separately for piano scores.
- Wait for me and Keep tempo. Marks on the score, summary, count-in, loop, delay calibration.

Done when the followers pass recorded cases (clean, wrong notes, missed notes, extra notes, rolled
chords, early and late), a UI test runs with a fake MIDI port, and you have played it on a keyboard.

### M6 Practice with the microphone

- Sound input adapter and device picker. YIN tracker. Segmenter. Tuner view. Octave tolerance.
- Advice to use headphones, because the accompaniment leaks into the microphone.

Done when synthetic signals (sine, sawtooth, vibrato, noise, slides) come out within 20 cents and
one analysis frame, recorded public-domain samples of real instruments give the expected verdicts,
and you have tried it with your instrument.

### M7 Scanning

- Engine adapters with discovery. A scan wizard for images and PDFs.
- The MusicXML importer, also offered as Open MusicXML. The correction view.

Done when the importer passes hand-written MusicXML and files exported from MuseScore, including
compressed ones, the adapters pass against a fake engine program, and you have scanned a real page
from start to finish.

### M8 to M10

- **M8** is research. It starts with a recorded evaluation set and target figures, and ends when
  the figures are met.
  - An idea to explore, not yet a commitment: for acoustic polyphonic instruments (a real piano
    or guitar, not a keyboard that already sends MIDI), chords are much harder to pick apart
    than single notes. One approach worth trying is a short calibration step, asked of the user
    once per instrument: play a few isolated notes, then a few chords, and learn from them the
    parameters of a sound decomposition mapping (in the manner of non-negative matrix
    factorisation, learning each note's spectral signature on *this* instrument, in *this*
    room), rather than assuming one generic model fits every acoustic instrument. Needs its own
    evaluation before it earns a place in M8's target figures.
- **M9** adds Linux paths, a desktop entry, AppImage and Flatpak. The tests already run on Ubuntu
  from M0, so this is packaging work.
- **M10** adds a Qt Quick interface over the same services, and the platform adapters. iOS needs a
  Mac to build.

### M11 Command-line interface

- A `euterpes` console-script entry point with subcommands: `import` (any supported format,
  including scans through an OMR engine), `export` (PDF, PNG, SVG, MIDI), `render` (render a
  score's audio with the built-in synthesiser), and `check` (parse a score and report its
  problems, exiting non-zero on any).
- Every subcommand is a thin wrapper over the existing `services` and `core` functions; no new
  logic lives in the CLI module itself, only argument parsing and formatting.
- Machine-readable output (`--json`) for scripting, human-readable output by default.
- Documented as the way to batch-process scores outside the GUI: for example, synthesising a
  library of pieces or converting a folder of scans in bulk, as used by the `manim_videos/`
  tooling.

Done when every subcommand has unit tests that run without Qt, the architecture test still
passes (the CLI module imports only `core` and `services`, never `ui`), and the packaged program
ships the console script.

### M12 Composition

- A Composition tab: a score meant to be written for an ensemble rather than only played back.
  Instrument staves added from a picker (name, clef, transposition, written range), automatic
  transposing display versus concert pitch, range warnings, and part extraction (one staff, or
  one line of a shared staff, as its own score).
- Sampled instrument sound, not bundled in the base install: a `SoundfontSynth` adapter behind
  the existing `Synth` protocol, so the rest of the program does not change whether it is in
  use. The Windows installer offers it as an optional step, with no soundfont as the default:
  - A standard tier (about 150 MB), covering every General MIDI instrument at a usable quality,
    close to what notation programs such as MuseScore ship.
  - A high-quality tier (over a gigabyte), a fuller orchestral sample library for a closer
    sound, for whoever has the bandwidth and disk space to want it.
  - Whichever is chosen downloads after install, into `local_data_dir()`, and is checked by its
    hash; the program runs with the built-in synthesiser alone if neither is present or the
    download is skipped. Linux, Android and iOS get the same choice from wherever they install
    or first run, since none of this is bundled.
- Mixing basics per instrument: level, pan, mute and solo, enough to hear a sketch of the piece.

Done when a sixteen-stave orchestral sketch transposes and plays correctly for every supported
instrument, part extraction round-trips through the existing score model, the program works
fully with neither tier installed, and both tiers' licences allow this redistribution.

### M13 Tuner, in depth

- Play the note the tuner is listening for: the reference tone already in `dsp/tone.py`, wired
  to a play button in the tuner page and into the mixed output alongside whatever else sounds.
- Play it with the sound of a chosen instrument, not only the reference tone's own sound, using
  the soundfont M12 brings; a picker next to the existing `TUNER_INSTRUMENT` setting.
- Automatic note detection stays the default (whatever is played is matched to its nearest
  note, as now), alongside a fixed mode that keeps comparing to one chosen note or string, for
  tuning by ear against a held reference.
- A history chart of tuning accuracy: cents off plotted over a practicing session, and session
  summaries over time, so for instance a flautist can see whether their pitch tends to flatten
  as a session goes on.

Done when the reference tone plays on demand in every mode, the chart draws from recorded
readings with a fake clock in a test, and a real practice session shows a believable trend.

## 8. Quality

### 8.1 Tests

| Kind | What it checks |
|---|---|
| Unit | Every module of `core`, `dsp` and `services`. |
| Property (Hypothesis) | Lossless lexing. A parser that never raises. Edits that leave other notes alone. A tempo map that converts both ways. Layout that grows with time. |
| Golden | Note lists and display lists for the fixture corpus. |
| Architecture | The import rules of 5.1. |
| Contract | Each fake and its real adapter pass the same test suite, so the fakes can be trusted. Real devices are opt-in. |
| Oracle | Our reading of a file against the MIDI that LilyPond writes. Runs where LilyPond is installed. |
| Signal | Synthetic sound in, numbers out. |
| Interface | The real main window, offscreen, through whole flows. |
| Site | Every page builds, no broken local links, the security policy is present, the output is not stale. |
| Package | The built program runs `--self-test`. |

Coverage gate: 85% of branches overall and 90% in `core`, raised as modules settle.

### 8.2 Documentation

- A docstring on every public module, class and function, enforced by ruff.
- `docs/architecture.md` and the decision records in `docs/adr/`.
- A user page for every feature, published on the site.
- `docs/development.md`: set up, run, test, build, release.
- `CLAUDE.md`: the commands and rules a future session needs.
- A code reference on the site, generated from the docstrings.

### 8.3 The principles, made concrete

| Principle | How it is enforced |
|---|---|
| Single responsibility | One job per module. A complexity cap of 10 per function in ruff. |
| Open and closed | A new engine, synthesiser, follower or input source is a new class behind an existing port. No existing code changes. |
| Liskov substitution | The contract tests of 8.1. |
| Interface segregation | Small ports, one job each (5.10). |
| Dependency inversion | Services depend on ports. Only `app.py` names concrete adapters. The architecture test fails otherwise. |
| DRY | One lexer serves parsing and highlighting. One event model serves playback, practice and engraving. Names and URLs live in `euterpes/__init__.py`. The glyph table is generated. |
| KISS | The text is the only document format. No plug-in framework and no injection container. One tick on the GUI thread instead of callbacks across threads. |

## 9. Packaging and distribution

### 9.1 Windows

| Output | Tool | Signed by | Channel |
|---|---|---|---|
| `dist/Euterpes/` and `Euterpes-Portable.zip` | PyInstaller, one folder | Your certificate, optional | GitHub release |
| `Euterpes-Setup.exe` | Inno Setup | Your certificate, optional. Unsigned shows the SmartScreen warning. | GitHub release |
| `Euterpes.msix` | `makeappx` from the Windows SDK | Microsoft, after certification | Microsoft Store |

`packaging/build.ps1` follows ZettelApp step by step and adds the MSIX step.

### 9.2 The Store package

- A full-trust packaged desktop program, with the microphone capability and the `.ly` file
  association, for Windows 10 version 2004 and later.
- `packaging/msix/AppxManifest.xml.in` is a template. The identity values come from the Partner
  Centre once the name is reserved, and reach the build through environment variables. Until then
  the build uses placeholders that the Store would refuse.
- `tools/make_icon.py` draws the logo sizes the Store needs.
- `build.ps1 -MsixTestCert` signs a copy with a self-signed certificate for testing on your own
  machine. The upload to the Store is the unsigned package.
- A packaged program gets a private view of AppData and the registry. All paths go through
  `paths.py` and all settings through `settings.py`, so nothing else changes.
- The Store delivers updates. The update check is off in that build.

### 9.3 Store steps

These need your account. I prepare everything around them.

1. Register as an individual developer at storedeveloper.microsoft.com. It is free.
2. Reserve the name.
3. Put the identity values into the build.
4. Build, and run the Windows App Certification Kit locally.
5. Submit the listing: text, screenshots, age rating and the address of a privacy page on the site.
6. Fix what certification reports.

### 9.4 Third parties

| Component | Licence | How it ships |
|---|---|---|
| Qt 6 and PySide6 | LGPL v3 | Separate libraries, loaded at run time |
| CPython | PSF | Bundled |
| NumPy | BSD 3-Clause | Bundled |
| sounddevice and PortAudio | MIT | Bundled |
| python-rtmidi and RtMidi, mido | MIT | Bundled |
| Bravura font | SIL OFL 1.1 | Bundled as a font file |
| LilyPond | GPL v3 or later | Never required. Detected. If bundled, as an unmodified separate program with its licence and a link to its source. |
| Audiveris, homr | AGPL v3 | Never bundled. Run as separate programs when you install them. |

`THIRD_PARTY_NOTICES.md` lists them, as in ZettelApp.

### 9.5 Later platforms

- **Linux:** PyInstaller, then AppImage and Flatpak.
- **Android:** `pyside6-android-deploy`.
- **iOS:** `pyside6-ios-deploy` on a Mac, once it can carry numpy or `dsp` has another implementation.

## 10. Website and docs

The mechanism is the one ZettelApp uses, with Rational Web 0.4.0a2:

- `tools/website.py` defines the site as a Rational Web app: components for the head, header,
  footer, landing page and documentation layout. Content is data.
- `tools/build_site.py` renders `docs/*.md` with markdown-it-py (raw HTML off), exports every page
  with `rational.export.export_site`, and writes `website/version.json`.
- `website/` is committed. CI fails when it is stale. `pages.yml` deploys it.
- No theme, no runtime, no inline style, a strict Content-Security-Policy.

Identity: marble white and Aegean blue with a terracotta accent, a meander border, a lyre for the
icon, and a serif display face from system fonts. No external fonts. Light and dark.

Pages:

- **Landing:** what it is, the three areas (write, listen, practice), screenshots, downloads.
- **Docs:** getting started, writing music (a short LilyPond primer), the editor, listening and the
  metronome, practicing, scanning, keyboard shortcuts, FAQ, privacy.
- **Development:** architecture, building, contributing, the decision records, the code reference.
- **Privacy policy**, which the Store asks for.

Screenshots come from the real program through `tools/screenshots.py`, as in ZettelApp.

If I hit a bug or a gap in Rational Web, I tell you instead of working around it quietly. It is your
framework and you will want to know.

## 11. CI and releases

- **`ci.yml`:** ruff check, ruff format check, mypy on `core`, pip-audit, the stale-site check.
  Tests on Windows (Python 3.12 and 3.14) and on Ubuntu (3.14, with LilyPond installed for the
  oracle tests). Then the Windows build with its self-test.
- **`pages.yml`:** builds and deploys `website/` when docs or site sources change on `main`.
- **`release.yml`:** on a `v*` tag, checks that the tag matches the version, runs every check,
  builds, and publishes the zip, the installer, the checksums and the MSIX.
- **Dependabot** for pip and Actions.

## 12. Risks

| # | Risk | Answer |
|---|---|---|
| 1 | The scope is large. | Each milestone ships something usable, and none depends on a later one. |
| 2 | The live engraver looks plain next to LilyPond. | It is simple on purpose. The LilyPond preview and PDF are one click away. Its quality grows piece by piece through the fixture corpus. |
| 3 | Our reading of a file differs from LilyPond. | The oracle tests compare against LilyPond itself. Everything outside the subset gets a visible diagnostic. |
| 4 | Real-time sound from Python clicks or drops out. | The audio thread only mixes numpy blocks. Notes are scheduled ahead. The block size is a setting. The self-test counts dropouts. FluidSynth later moves synthesis into C. |
| 5 | The microphone marks correct notes as wrong. | One voice first. Tolerance settings, delay calibration and an octave option. Chords only once measured evidence supports them (M8). |
| 6 | Phones. Qt for Python on iOS is new and cannot carry numpy yet. | The core stays pure Python. The decision waits for M10. The fallback keeps `core` and `services` and replaces the shell. |
| 7 | Store certification rejects or delays. | A small 0.1 goes in early to learn the process. The installer and zip remain the main channel meanwhile. |
| 8 | People and search engines read Euterpes as Euterpe, a crowded name in music software. | The exact form goes in the repository name, the site title and the Store listing. The site explains the name once. Decision D1. |
| 9 | Recognition is inaccurate and Audiveris needs Java. | The correction view, a clear set-up page, and a later look at bundling an MIT-licensed engine. |
| 10 | Large scores make the live view lag. | Measured from M2 with a 50-page fixture. Cache per bar. Incremental layout only if the figures demand it. |
| 11 | I could not run LilyPond on this machine. | The bridge is built in M3 against the documented formats, and CI runs the real program. If you allow me to run LilyPond here, I verify it locally as well. |

## 13. State of this machine

- **The repository** has one commit and no remote. I added `PLAN.md`.
- **`.venv/`** is a virtual environment in the repository folder, on Python 3.14. Git ignores it
  through the `.gitignore` that Python writes inside it. I also added `.venv/` to
  `.git/info/exclude`, which is a local-only ignore file.
- **Installed in `.venv` only:** PySide6-Essentials 6.12.0, numpy 2.5.5, sounddevice 0.5.6,
  mido 1.3.3, python-rtmidi 1.5.8, pyfluidsynth 1.4.0, pytest 9.2.0, pytest-cov 7.1.0,
  hypothesis 6.170.15, ruff 0.17.5, PyInstaller 6.22.3, pip-audit 2.10.1, rational 0.4.0a2 and
  markdown-it-py 4.3.0.
- **In my scratch folder, outside the repository:** the LilyPond 2.26.0 archive and its extracted
  folder, which I never ran, and two LilyPond source files that I downloaded to read.
- **A design review by three agents** was started and then stopped when you asked me to stop. It
  had produced nothing yet. This plan is my own analysis.
- Nothing was committed, pushed, published or installed outside `.venv`.

## 14. What happens next

You said I may continue once the plan is written. I continue with M0, then M1, then as much of M2 as
can be finished properly, on the defaults of section 3.

How I work:

1. Contracts first: the ports and the model, written by me, so that modules can be built in parallel
   without stepping on each other.
2. Modules in parallel, by small groups of agents on separate files, each with its tests.
3. Integration by me: run everything, fix what does not fit.
4. A separate review pass whose only job is to break the result.

Rules I keep:

- I do not commit or push unless you ask. The work stays in the working tree for you to review.
- I install nothing outside `.venv`.
- I do not run downloaded programs.
- I report what the tests prove and what still needs your ears or hands, separately.

## 15. Sources

- Qt for Python 6.12 release: https://www.qt.io/blog/qt-for-python-release-6.12-is-here
- Qt for Python iOS deployment: https://doc.qt.io/qtforpython-6/deployment/deployment-pyside6-ios-deploy.html
- LilyPond 2.26 command-line options: https://lilypond.org/doc/v2.26/Documentation/usage/advanced-command_002dline-options-for-lilypond.html
- LilyPond 2.26 point and click: https://lilypond.org/doc/v2.26/Documentation/usage/enabling-point-and-click.html and https://lilypond.org/doc/v2.26/Documentation/usage/selective-point_002dand_002dclick.html
- LilyPond 2.26 proportional notation: https://lilypond.org/doc/v2.26/Documentation/notation/proportional-notation.html
- LilyPond SVG backend source: https://gitlab.com/lilypond/lilypond/-/blob/stable/2.26/scm/output-svg.scm and https://gitlab.com/lilypond/lilypond/-/blob/stable/2.26/scm/framework-svg.scm
- MSIX package requirements: https://learn.microsoft.com/en-us/windows/apps/publish/publish-your-app/msix/app-package-requirements
- PyInstaller and MSIX, a write-up: https://82phil.github.io/python/2025/04/24/msix_pyinstaller.html
- Free Store registration for individuals: https://blogs.windows.com/windowsdeveloper/2025/09/10/free-developer-registration-for-individual-developers-on-microsoft-store/
- Free Store registration for companies: https://blogs.windows.com/windowsdeveloper/2026/05/07/publish-to-microsoft-store-as-a-company-now-with-free-registration-and-faster-onboarding/
- Store policy on open-source apps: https://www.windowscentral.com/microsoft/microsoft-removes-restrictions-on-generally-free-and-open-source-apps-in-microsoft-store
- Briefcase on Windows: https://briefcase.beeware.org/en/stable/reference/platforms/windows/
- Audiveris: https://en.wikipedia.org/wiki/Audiveris
- NoteLite: https://github.com/Lucas0623z/NoteLite
- Metronaut: https://metronautapp.com
- Rational Web on PyPI: https://pypi.org/project/rational/
- Projects named Euterpe: https://github.com/ironsmile/euterpe and https://github.com/Euterpe-org/App
- The earlier candidate name, in use: https://github.com/DiegoZC4/Melete
