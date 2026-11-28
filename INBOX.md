# Inbox

Loose notes, screenshots and pasted chats go here and nowhere else. After each session each one becomes a task in
[ROADMAP.md](ROADMAP.md), an entry in [DECISIONS.md](DECISIONS.md), a line in [CHECKS.md](CHECKS.md), or is deleted.
**Nothing here is a plan.**

*(Empty.)* The notes of 2026-11-26 were all triaged into the roadmap and decisions; the verbatim text, with the pasted AI
discussion, is in [docs/archive/ROADMAP-2026-11-26.md](docs/archive/ROADMAP-2026-11-26.md) under *more tasks*. The screenshots
(`image-*.png`, `tuner.jpg`) are in `scratch/evidence/` (git-ignored).

## AN2 spike, measured on 2026-11-27 (Windows build host, no device yet)

- numpy resolves for Android through Chaquopy's own wheel repository: `numpy 1.26.2` has
  `cp312` wheels for `android_21_arm64_v8a` and `android_21_x86_64` (5.0 and 6.5 MB), pulled with
  `chaquopy-openblas 0.2.20`, `chaquopy-libgfortran 4.9` and `chaquopy-libcxx`. ADR 11's open
  question ("the version for Python 3.12 is to be confirmed") is answered.
- Debug APK with `pip { install("numpy") }`: 47 MB → 68 MB, so the app-size increase is about
  **21 MB** (OpenBLAS included). The Gradle build succeeds end to end with the wheel.
- Caveat found: Chaquopy's `buildPython` is this machine's Python 3.14.7, which it refuses to
  compile `.pyc` with ("incompatible") — the app still builds, shipping `.py` sources. For the
  real AN2 build, point `buildPython` at a 3.12 interpreter and regain compiled bytecode.
- The spike was reverted after measuring; bundling numpy is AN2's audited decision.
- The debug APK also builds clean from a fresh worktree (`gradlew assembleDebug`, JDK 21 at
  Eclipse Adoptium; `android/local.properties` is git-ignored and must be copied into a new
  worktree). AN1's build path is proven; 22 Kotlin files, practice is still a `LaterPage` stub.

## Session note, 2026-11-27 (evening): Legato span

User report, verbatim: "legato seems to only work for notes of the same name (A, B, C) and on the
same bar". Not yet diagnosed. What a first look found: no tool named "legato" exists in the code
(`grep legato euterpes/` finds only MusicXML "detached-legato" and the transcription engine); the
slur the Legato tool makes is written as `(`/`)` (parser L1598) and drawn by
`core/engraving/layout.py::_slurs`, which pairs each `slur_ends` with the nearest open
`slur_starts` in its voice. The suspicion is in the tool's span logic (how the two clicked notes
become one `(...)`), not in the drawing: start by reading how the Legato command writes the slur
ends in `note_edits.py` and what the drag-sweep path (`_sweepable`, `_stamp_many`) does across a
barline or a pitch change. Add a failing test with two differently named notes across a bar first.

