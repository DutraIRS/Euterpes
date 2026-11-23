# Checks needed on Windows

For whoever works on the Windows machine. Euterpes was ported to Linux on branch **`linux-port`**
(made from `write-titles`), and some roadmap items were done there. Shared code changed, so
Windows must be confirmed unchanged where it should be, and the new features tried. This file is
temporary: delete it when the branch is merged.

## Setup and how to report

- Pull `linux-port` and work from source (`.venv\Scripts\python -m euterpes`) unless an item says
  *built program* (`powershell -File packaging/build.ps1`).
- Tick each item (`[x]`) and write the result under it: "same as before", what you saw, or a
  screenshot path. If you fix something, say what and add a CHANGELOG line under *Unreleased*.
- Commit and push to `linux-port` when done.

## 1. Run everything

- [ ] **Full test suite:** `.venv\Scripts\python -m pytest`, all passing (on Linux: 1,378 passed,
  hardware tests left out). Report any failure with its traceback.
- [ ] **Lint, types, strings, site:** `ruff check .`, `ruff format --check .`, `mypy`,
  `python tools/i18n.py extract` leaving no change, `python tools/build_site.py`.
- [ ] **Built program:** `packaging/build.ps1` builds; the installer installs; `--self-test` passes;
  the program starts with its icons.

## 2. Shared code changed for Linux: Windows must look and work as before

- [ ] **Icons still come from Segoe Fluent Icons** (`euterpes/ui/icons.py` draws bundled Fluent
  SVGs only where those fonts are missing): rail, ribbon and bottom bar as before.
- [ ] **The interface font is still Segoe UI** (`ui/theme.py` now falls back to the desktop's font
  instead of Noto Sans).
- [ ] **The rail** now sizes its buttons to the longest label (`ui/nav_rail.py`): check it is no
  wider than before and nothing is cut, in English and at 150 % scaling.
- [ ] **Documents folder** (`paths.py`): the library and file dialogs still default to the real
  Documents folder (also when it is redirected to OneDrive).
- [ ] **LilyPond is still found** in Program Files and `%LOCALAPPDATA%\Programs` (the search was
  reorganised in `adapters/lilypond.py`); Export ▸ PDF engraved by LilyPond works.
- [ ] **Sound and the microphone** (`adapters/audio.py` now reports a missing PortAudio as a sound
  error): Play, the tuner's tone and Listen work as before.
- [ ] **The error report** hides the home folder (`ui/error_dialog.py` now replaces both slash
  spellings): trigger an error report and check no user name shows.
- [ ] **Theme menu** still says *Follow Windows* (on Linux it says *Follow the system*).

## 3. New features: try them on Windows

- [ ] **Tuner ▸ Strike:** sounds the chosen note once and lets it die away; with a soundfont, in
  the instrument's own sound (a guitar for the guitar's strings). The sound box beside it offers
  only sounds that hold (organs, bowed strings, winds); choosing the violin, viola or cello
  chooses its sound.
- [ ] **Metronome ▸ View:** pendulum, bar of beats, swinging ball and circle, each in step with the
  clicks; the choice is remembered.
- [ ] **Score ▸ Key:** a key from the bar of the selected note (seven buttons and *Another key…*);
  the new signature cancels only what the new key drops (G to D major: no natural). One Undo
  takes it back.
- [ ] **Score ▸ Repeats ▸ the boxed letter:** a rehearsal mark, the next letter (A, B, ...) bold in
  a box above the note.
- [ ] **Options ▸ Sound:** adding a General MIDI soundfont starts on its piano; the list is in
  General MIDI order (piano first).
- [ ] **Import a MusicXML file made by another program** (MuseScore, Finale, Sibelius): every
  staff stays in time to the end (a note lasting other than it looks used to push its staff out
  of step). If Audiveris is installed, also import a scanned page (D2, never re-checked).
- [ ] **Composition page:** add a clarinet in B flat (named, written a tone higher), check a staff
  against a tuba and click a result, extract a part and open it.

## 4. Docs

`docs/getting-started.md` (all languages) now names Linux in the requirements and install, and
`docs/tuner.md`, `docs/playback.md` and `docs/composition.md` describe the new features. Skim them
for anything wrong on Windows.

## Not part of this round

Flatpak and Snap are built on Linux (`packaging/flatpak/`, `packaging/snap/`); GNOME and KDE
sessions are not being tested.
