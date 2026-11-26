# Roadmap

> **Build command** (Windows PowerShell, from the repo root; the releases are built with it):
>
> ```powershell
> powershell -ExecutionPolicy Bypass -File packaging\build.ps1
> ```
>
> Runs pytest first, builds the PyInstaller folder and proves it (`--self-test` and a CLI check),
> then makes the portable zip and the Inno Setup installer: `dist\Euterpes-Portable.zip`,
> `dist\Euterpes-<version>-setup.exe`, `dist\SHA256SUMS.txt`. Flags: `-SkipInstaller`, `-SkipZip`.
> The installer's soundfont page is driven by `packaging\test_installer.ps1` (needs Inno Setup 6
> at `%LOCALAPPDATA%\Programs\Inno Setup 6`).

**Who it is for:** a music student who **imports** a piece, **annotates** it and **practises** it, on
Windows first, then Linux, then Android. Android is wanted as soon as the core path works. Every item below
is weighed against that path.

**What this page is:** only what is still to do, in three lists. Finished work is in the
[CHANGELOG](CHANGELOG.md); reasons are in the [decision records](docs/adr/); open questions are in
[DECISIONS.md](DECISIONS.md); manual checks are in [CHECKS.md](CHECKS.md); how every page should behave is
in [UX-SPEC.md](UX-SPEC.md); loose notes land in [INBOX.md](INBOX.md). The previous roadmap is kept whole in
[docs/archive/](docs/archive/ROADMAP-2026-11-26.md).

**Rules.** An item is **Now** only when it is decided, scoped and has a *done when*. Verification is never
a roadmap item. A task is finished when its tests pass, ruff and mypy are clean, it has a CHANGELOG entry
and its docs page says how to use it. Items keep their old letter and number (`A25`, `C16`); new ones are
`V`, `S`, `N`, `R`, `E`, `P`. Dates are not promised.

## Now

- **V1 Verification sprint.** Walk [CHECKS.md](CHECKS.md), one page per session, in the real window; each
  line ticked or turned into a fix. *Done when* every box on Windows is ticked and every failure is a fixed
  bug or an item below.
- **S1 Render spike** (the gate of [ADR 8](docs/adr/008-render-first-playback.md)). Measure how many times
  faster than real time the synthesiser renders, with the Light, Standard and Best soundfonts, at 100, 140
  and 400 %, for Prelude in C♯, Clair de lune and the Beethoven sonata, on this PC and on a real phone; also
  measure numpy's size on Android. *Done when* the numbers are in ADR 8 and its status is accepted, amended
  or rejected. Reproduces N1.
- **S2 One student's whole path.** Import a MusicXML file and a scanned PDF; correct what the import got
  wrong; annotate; loop a hard passage and practise it; record a run; export. *Done when* a written list of
  every break exists and each is a fix or an item here.
- **N2 Constant-speed cursor** (Beethoven: fast in bar 14, slow in 15). Space-by-time must make x a linear
  function of time between tempo changes. *Done when* a test asserts it on the golden pieces and a
  screenshot of bars 13 to 16 agrees.
- **N3 Legato in the ribbon** does nothing, or its use is unclear. *Done when* it slurs the selection, and
  is greyed with a reason when nothing is selected.
- **N4 Dynamics between staves.** Check Clair de lune's text: a dynamic written between the staves must
  apply to both hands; one written in a staff applies to that staff. *Done when* the engraver follows the
  source and the library's copy is right.
- **N5 Tuplet brackets:** drawn unless one unbroken beam spans the whole group. *Done when* a test covers
  both cases.

## Next

Waiting for a gate; the gate is named.

- **R1 Render-first playback** (gate: S1 accepted). One engine for the desktop, Android and the exports,
  with the content-addressed cache. Version 1 per staff, then chunks. Fixes N1. *Done when* a 10-minute piece
  plays at 140 % with the best soundfont with no underrun, an edit that changes no sound renders nothing, and
  a test proves each audible edit changes a key.
- **E1 Play, Annotate, Edit** (gate: [ADR 9](docs/adr/009-three-modes.md) signed off and prototyped on a
  real import). Carries **A25** (one way to place a mark), **A6** and N6 (bar select, delete, duplicate),
  **A1.a**, N7 (stems while dragging) and the ghost grid for empty bar space. *Done when* each path in
  UX-SPEC §2.2 and §2.3 is a UI test and `docs/writing.md` says which to use.
- **N8 Follow the cursor** in the Pages and Scroll views (check G21 first; it may exist). *Done when* the playing position stays visible, scrolling by hand pauses it, and one click resumes it.
- **A5 Voices and instruments, one at a time** (after R1: stems make it cheap). Show, play alone, edit and
  export each voice or instrument. *Done when* a second voice can be written into and one instrument of two
  exported and imported back.
- **C16 A sound for each instrument** (after R1; decided 2026-11-23, see the archive for the full design).
- **D8 The last marks MusicXML loses** (matters to import). *Done when* `test_musicxml_marks.py` asks for
  every mark to come back.
- **P1 One core, every platform** ([ADR 11](docs/adr/011-one-core-every-platform.md); gate: S1's phone
  numbers). Audit the Kotlin duplicates, run `dsp` on Android, keep a Kotlin port only with a row and a parity
  test. *Done when* the ADR's table has no row without a measurement and a test.
- **Android: Practice, then import** (after P1). Practice first; for import, scanning needs a way other
  than Audiveris (Java); see DECISIONS. The rest of the gaps are in `MOBILE_ROADMAP.md` on `android-port`.
- **Release hygiene:** **J6** the full suite on `main`; **J2** coverage 85 % overall and 90 % for `core`, CI
  green on Windows and Ubuntu; **J8** scripted long sessions; **J3** audit of what was never checked
  (sound devices, formats, the command line, packaging, docs).
- **Linux:** **M1** Flatpak and Snap, `.deb` on a clean Ubuntu 24.04; **M4** fractional scaling, input
  methods, Orca, PipeWire. Needs the GNOME and KDE rows of [PLATFORM_CHECKS.md](PLATFORM_CHECKS.md).
- **I3 Screenshots** of every page, light and dark (after the interface stops changing, so after E1).

## Later

Not before the Android alpha, and not planned.

- The document-format subsystem: **A13** formulas, sections and tables in Write mode; **L2** page furniture;
  **L3** mathematics; **L4** macros; **L5** exports with the same layout ([ADR 6](docs/adr/006-score-format.md)
  and [ADR 10](docs/adr/010-extending-the-score-text.md) say how it must be written).
- **A12** freehand scribble; **A20** chord accompaniment; **K2** a new score from a line-up; **K3** concert or
  written pitch; **K4** out-of-range colour while writing; **K6** every part at once.
- **B10** listening beyond one voice; **B12** Follow me; **D7** a steadier tempo for recordings.
- **M3** Bluetooth MIDI; **I4** videos; **G3** the eight further languages.
- The metronome mini-game; more practice effects.
