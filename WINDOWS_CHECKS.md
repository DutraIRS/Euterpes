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

**Done 2026-11-23** on Windows 11 (Python 3.14, LilyPond 2.26.0, Audiveris installed), from
source at `a879b4d` plus the fixes below. "Probe" means the real window driven offscreen or
on the native `windows` platform with throwaway settings, and its picture looked at; the probe
scripts and pictures are not committed. Four bugs were found and fixed (CHANGELOG, *Fixed*):
the Score tab's key and time changes went to one staff only; the error window showed the
home folder; LilyPond exports failed for scores with a picture beside them; the command line's
built-in PDF, PNG and SVG drew every word as a box on Windows. Nothing heard by ear: sound was
checked by its streams and rendered samples.

## 1. Run everything

- [x] **Full test suite:** `.venv\Scripts\python -m pytest`, all passing (on Linux: 1,378 passed,
  hardware tests left out). Report any failure with its traceback.
  *1,398 passed* (E2's tests since), 8 min 38 s; and again after the fixes below.
- [x] **Lint, types, strings, site:** `ruff check .`, `ruff format --check .`, `mypy`,
  `python tools/i18n.py extract` leaving no change, `python tools/build_site.py`.
  *All clean.* `extract` changed nothing (815 strings). `build_site.py` wrote `assets/lang.js`
  with its languages in a new order on every run (a set iterated with randomised hashing):
  fixed in `tools/build_site.py`, now byte-identical between runs.
- [x] **Built program:** `packaging/build.ps1` builds; the installer installs; `--self-test` passes;
  the program starts with its icons.
  *Built:* tests, PyInstaller, the packaged `--self-test`, the packaged CLI check, the zip and
  `dist\Euterpes-Setup.exe` (Inno Setup, 40 s). *Installed* by `packaging\test_installer.ps1`
  (a probe install under another name): PASSED, all 16 checks (installed, the installed
  program's self-test, Start menu shortcut and uninstall entry, uninstalled with the library,
  settings and logs kept, the real install and settings untouched). *Started* `dist\Euterpes\Euterpes.exe`
  with throwaway settings: the window icon, Fluent icons on the rail, ribbon and bottom bar,
  Segoe UI, the Seikilos opening score and the adventure's offer.

## 2. Shared code changed for Linux: Windows must look and work as before

- [x] **Icons still come from Segoe Fluent Icons** (`euterpes/ui/icons.py` draws bundled Fluent
  SVGs only where those fonts are missing): rail, ribbon and bottom bar as before.
  *Same as before:* `_icon_family()` is "Segoe Fluent Icons", so the bundled SVGs are not used.
- [x] **The interface font is still Segoe UI** (`ui/theme.py` now falls back to the desktop's font
  instead of Noto Sans).
  *Same as before:* resolves to Segoe UI Variable Text on the native platform (Segoe UI
  offscreen).
- [x] **The rail** now sizes its buttons to the longest label (`ui/nav_rail.py`): check it is no
  wider than before and nothing is cut, in English and at 150 % scaling.
  *Wider by 6 px (78 to 84), on purpose:* at the old fixed width Windows cut two labels to
  "Met…ome" and "Comp…tion" (old and new rails drawn side by side at 100 % and 150 %); now every
  label is whole. Same at 150 %.
- [x] **Documents folder** (`paths.py`): the library and file dialogs still default to the real
  Documents folder (also when it is redirected to OneDrive).
  *Same as before:* `documents_dir()` equals the shell's `MyDocuments`
  (`C:\Users\<user>\Documents`). This machine's Documents is not redirected to OneDrive, so
  that case was not seen; the Windows code path (the known-folder call) is unchanged.
- [x] **LilyPond is still found** in Program Files and `%LOCALAPPDATA%\Programs` (the search was
  reorganised in `adapters/lilypond.py`); Export ▸ PDF engraved by LilyPond works.
  *Found:* `%LOCALAPPDATA%\Programs\LilyPond\2.26.0\bin\lilypond.exe`, version 2.26.0; the minuet
  engraved to PDF. *Fixed:* a score with a picture beside it (the Seikilos opening score)
  failed, because LilyPond ran on a copy in a temporary folder; the score's folder is now on
  its search path (window export, preview and `euterpes-cli export --engraver lilypond`).
- [x] **Sound and the microphone** (`adapters/audio.py` now reports a missing PortAudio as a sound
  error): Play, the tuner's tone and Listen work as before.
  *Same as before:* sounddevice 0.5.6 loads; the output stream ran 168 callbacks a second
  (256-sample blocks at 44.1 kHz), the microphone 84 blocks a second with signal. Not listened
  to by ear.
- [x] **The error report** hides the home folder (`ui/error_dialog.py` now replaces both slash
  spellings): trigger an error report and check no user name shows.
  *The copied report hid it, but the window showed the traceback in full,* user name included.
  *Fixed:* the window shows the same private text; a test checks both.
- [x] **Theme menu** still says *Follow Windows* (on Linux it says *Follow the system*).
  *Same as before.*

## 3. New features: try them on Windows

- [x] **Tuner ▸ Strike:** sounds the chosen note once and lets it die away; with a soundfont, in
  the instrument's own sound (a guitar for the guitar's strings). The sound box beside it offers
  only sounds that hold (organs, bowed strings, winds); choosing the violin, viola or cello
  chooses its sound.
  *Works,* with TimGM6mb (the installer's light font, hash checked): the guitar's A2 struck at
  110 Hz in the font's guitar, dying away (RMS 0.13 to 0.016 over 4 s); the pure tone fades in
  2.5 s. The box offers 62 holding sounds, no piano or guitar; the violin chooses preset 0:40,
  the guitar keeps it. A struck violin holds for the 2.5 s and is then released by its own
  envelope: expected for a bowed sound.
- [x] **Metronome ▸ View:** pendulum, bar of beats, swinging ball and circle, each in step with the
  clicks; the choice is remembered.
  *Works:* each view drawn and stored in the settings; their in-step UI tests pass here.
- [x] **Score ▸ Key:** a key from the bar of the selected note (seven buttons and *Another key…*);
  the new signature cancels only what the new key drops (G to D major: no natural). One Undo
  takes it back.
  *The signature and Undo work, but the key went to the selected staff only:* on the minuet the
  treble changed to D major and the bass stayed in G. *Fixed:* a key or time change goes to every
  staff at the start of that bar, a transposing staff getting its written key (E major for a
  clarinet in B flat); a clef still changes one staff.
- [x] **Score ▸ Repeats ▸ the boxed letter:** a rehearsal mark, the next letter (A, B, ...) bold in
  a box above the note.
  *Works:* a boxed bold A above the first note; one Undo removes it.
- [x] **Options ▸ Sound:** adding a General MIDI soundfont starts on its piano; the list is in
  General MIDI order (piano first).
  *Works:* TimGM6mb starts on Piano 1 (0:0) for playback and the tuner; the list runs Piano 1,
  Piano 2, Piano 3, Honky Tonk, E.Piano 1...
- [x] **Import a MusicXML file made by another program** (MuseScore, Finale, Sibelius): every
  staff stays in time to the end (a note lasting other than it looks used to push its staff out
  of step). If Audiveris is installed, also import a scanned page (D2, never re-checked).
  *Works:* no MuseScore here, so Audiveris (installed) wrote the MusicXML from three seed PDFs
  (15 to 20 s each), which were then imported. Every staff ends together. Petzold: 49 of 49
  notes; Mozart KV 2: 130 of 130; Bach's polonaise: 222 of 235 (Audiveris' misreadings, not
  the importer's).
- [x] **Composition page:** add a clarinet in B flat (named, written a tone higher), check a staff
  against a tuba and click a result, extract a part and open it.
  *Works:* the page draws right; its window test (a clarinet added, named and transposing, a
  range checked against a tuba, a part extracted and read back) passes here.

## 4. Docs

`docs/getting-started.md` (all languages) now names Linux in the requirements and install, and
`docs/tuner.md`, `docs/playback.md` and `docs/composition.md` describe the new features. Skim them
for anything wrong on Windows.

*Skimmed: nothing wrong on Windows.* `docs/writing.md` still said key signatures are written
only in the text; it now describes the Score tab's Key group and that a key goes to every staff.

## Not part of this round

Flatpak and Snap are built on Linux (`packaging/flatpak/`, `packaging/snap/`); GNOME and KDE
sessions are not being tested.
