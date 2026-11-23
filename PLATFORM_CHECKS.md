# Checks to do on Windows, GNOME and KDE

Everything in Euterpes that only a person at a real desktop can confirm, in one place, so each
platform session can be done start to finish without asking what to look at. It replaces
`WINDOWS_CHECKS.md` and is kept up to date with every change that touches the interface, theming,
files, sound or packaging. Checked items are removed once the release they belong to ships.

Last updated: 23 November 2026 (the Linux port, the GNOME and KDE fixes, the tutorial card's
paragraphs).

## How to work through it

- Branch **`linux-port`** (pull it first; made from `write-titles`).
- Run from source unless an item says *built program*: `.venv\Scripts\python -m euterpes` on
  Windows, `.venv/bin/python -m euterpes` on Linux. The built program: `packaging/build.ps1` on
  Windows, `packaging/build-linux.sh` on Linux.
- GNOME and KDE mean a **Wayland** session on Debian 13 (Ubuntu 24.04 where an item says so).
- Under each platform box, write the result: "as before", what you saw instead, or a screenshot
  path. Tick the box (`[x]`) once it is checked, even if it failed: the result says how it went.
- A bug found: fix it with a test and a CHANGELOG line under *Unreleased*, or describe it under the
  item. Commit and push to `linux-port` when done.

## 1. On all three desktops

### 1.1 Tests, lint and the built program

`pytest` all passing (Linux: 1,392 passed, hardware tests left out with `-m "not hardware"`; one
known order-dependent failure, roadmap J5, may show in a full run and passes alone), `ruff check .`,
`ruff format --check .`, `python tools/i18n.py extract` leaving no change, `python
tools/build_site.py`. The built program installs (Windows installer; `.deb` on Linux), starts with
its icons and passes `--self-test`.

- [ ] Windows
- [ ] GNOME
- [ ] KDE

### 1.2 The tutorial card (changed, H5)

Start *Orpheus' Journey* (the offer on a fresh settings file, or from Help). The story above each
task is in **justified paragraphs with a gap between them**: the prologue, a chapter's story, a
clue, the finale. In English, Arabic (justified right to left) and Japanese or Chinese, at 100 % and
150 %, light and dark; nothing cut at the card's bottom.

- [ ] Windows
- [ ] GNOME
- [ ] KDE

### 1.3 Dark and light followed live (fixed on every OS)

With the theme on *Follow Windows* / *Follow the system*: switch the desktop from dark to light and
back while Euterpes runs. The whole window follows, both ways, **the tutorial card included** (it
kept its old colours before: nearly invisible text). Euterpes keeps its own purple accent on
purpose, whatever the desktop's.

- [ ] Windows (*Settings ▸ Personalisation ▸ Colours ▸ Choose your mode*)
- [ ] GNOME (re-check)
- [ ] KDE (re-check)

### 1.4 Choose your library ▸ Browse (fixed on every OS)

On a fresh settings file, the first start's *Choose your library* dialog: **Browse** opens in the
folder shown in the box (Documents), not an unrelated one. On KDE it is KDE's own folder chooser.

- [ ] Windows
- [ ] GNOME
- [ ] KDE

### 1.5 New features to try

- **Tuner ▸ Strike:** sounds the chosen note once and lets it die away; with a soundfont, in the
  instrument's own sound. The sound box beside it offers only sounds that hold; choosing the
  violin, viola or cello chooses its sound.
- **Metronome ▸ View:** pendulum, bar of beats, swinging ball and circle, each in step with the
  clicks; the choice is remembered.
- **Score ▸ Key:** a key from the bar of the selected note; the new signature cancels only what the
  new key drops (G to D major: no natural). One Undo takes it back.
- **Score ▸ Repeats ▸ the boxed letter:** a rehearsal mark, the next letter bold in a box.
- **Options ▸ Sound:** a General MIDI soundfont starts on its piano; the list is in General MIDI
  order.
- **Import a MusicXML file from another program** (MuseScore, Finale, Sibelius): every staff stays
  in time to the end. With Audiveris installed, also a scanned page.
- **Composition page:** add a clarinet in B flat (written a tone higher), check a staff against a
  tuba and click a result, extract a part and open it.

- [ ] Windows
- [ ] GNOME
- [ ] KDE

## 2. Windows only: shared code changed for Linux, Windows must be as before

- [ ] **Icons still Segoe Fluent Icons** (`ui/icons.py` draws bundled Fluent SVGs only where those
  fonts are missing): rail, ribbon and bottom bar as before.
- [ ] **Interface font still Segoe UI** (`ui/theme.py` falls back to the desktop's font otherwise).
- [ ] **The rail** sizes its buttons to the longest label: no wider than before, nothing cut, in
  English and at 150 %.
- [ ] **Documents folder**: the library and file dialogs default to the real Documents folder,
  also when it is redirected to OneDrive.
- [ ] **LilyPond found** in Program Files and `%LOCALAPPDATA%\Programs`; Export ▸ PDF engraved by
  LilyPond works.
- [ ] **Sound and the microphone**: Play, the tuner's tone and Listen work as before.
- [ ] **The error report** hides the home folder: trigger one, no user name shows.
- [ ] **Theme menu** says *Follow Windows* (on Linux, *Follow the system*).
- [ ] **Docs**: `docs/getting-started.md` (all languages) names Linux in the requirements and
  install; `docs/tuner.md`, `docs/playback.md`, `docs/composition.md` describe the new features.
  Skim them for anything wrong on Windows.

## 3. GNOME only

- [ ] **Sound and MIDI on real hardware** (PipeWire): Play, the metronome's clicks in time, the
  tuner's Strike and held tone, Listen with the microphone, a USB MIDI keyboard in practice.
- [ ] **Fractional scaling** (*Settings ▸ Displays ▸ Scale* 125 %, 150 %, 200 %): the score and the
  music font sharp, rail and ribbon not cut, the tutorial card inside the window.
- [ ] **Input methods**: with IBus and a Japanese or Chinese input method, type lyrics (Score ▸
  Lyrics) and titles; the candidate window sits at the caret. Also a dead key (é, ñ).
- [ ] **Orca** (Super+Alt+S): reads the rail, the ribbon's buttons, the bottom bar and dialogs.
- [ ] **Ubuntu 24.04**: the `.deb` installs and starts from the app grid with its icon; a `.ly`
  file double-clicked in Files opens in Euterpes.

## 4. KDE Plasma only

- [ ] **Sound and MIDI on real hardware** (PipeWire), as for GNOME.
- [ ] **Fractional scaling, input methods (Fcitx 5) and Orca**, as for GNOME.
- [ ] **KDE's file dialogs** everywhere: Open, Save as, Export, Import, Options ▸ Sound's
  soundfont, the library chooser (checked for the library chooser and Open only).
- [ ] **A `.ly` file double-clicked in Dolphin** opens in Euterpes (installed `.deb`).

## 5. Flatpak and Snap (when built)

On GNOME and KDE, in the Flatpak and the Snap:

- [ ] Starts with its icon; dark/light at start and live.
- [ ] Sound plays and the microphone works (the sandbox asks for it).
- [ ] File dialogs are the desktop's own and reach `~/Documents`; the library is kept between
  starts.
- [ ] LilyPond: found when bundled, or the program says how to get it.

## Known, not to report again

- A second launch opens a second window (no single-instance logic yet, roadmap M5).
- The accent is Euterpes' own purple on every desktop, on purpose.

## Already confirmed (no need to repeat)

GNOME and KDE (23 November 2026): native Wayland with the desktops' title bars, app id and icon,
dark at start, live switching both ways (after the fixes), the tutorial card following a theme
change, KDE's folder chooser starting in the right place.
