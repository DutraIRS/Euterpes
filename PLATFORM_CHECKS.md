# Checks to do on Windows, GNOME, KDE and XFCE

Everything in Euterpes that only a person at a real desktop can confirm, in one place, so each
platform session can be done start to finish without asking what to look at. It replaces
`WINDOWS_CHECKS.md` and is kept up to date with every change that touches the interface, theming,
files, sound or packaging. Checked items are removed once the release they belong to ships.

Last updated: 24 November 2026 (small roadmap items, section 1.6).

## How to work through it

- Branch **`main`** (the old `linux-port`, `desktop-feats` and `android-port` branches were merged into it).
- Run from source unless an item says *built program*: `.venv\Scripts\python -m euterpes` on
  Windows, `.venv/bin/python -m euterpes` on Linux. The built program: `packaging/build.ps1` on
  Windows, `packaging/build-linux.sh` on Linux.
- GNOME and KDE mean a **Wayland** session on Debian 13 (Ubuntu 24.04 where an item says so).
- XFCE means an **X11** session on Debian 13.
- Under each platform box, write the result: "as before", what you saw instead, or a screenshot
  path. Tick the box (`[x]`) once it is checked, even if it failed: the result says how it went.
- A bug found: fix it with a test and a CHANGELOG line under *Unreleased*, or describe it under the
  item. Commit to `main` when done.

**The script first:** `python tools/platform_checks.py` (with the `.venv` python) runs the tests
behind 1.2 and 1.6 on the real desktop and takes the same pictures on every system, into
`platform-check/<system>/` with a `report.md`. Compare the folders side by side; the report lists
what still needs a person. The folders are not in git.

## 1. On all desktops

### 1.1 Tests, lint and the built program

`pytest` all passing (Linux: 1,392 passed, hardware tests left out with `-m "not hardware"`; one
known order-dependent failure, roadmap J5, may show in a full run and passes alone), `ruff check .`,
`ruff format --check .`, `python tools/i18n.py extract` leaving no change, `python
tools/build_site.py`. The built program installs (Windows installer; `.deb` on Linux), starts with
its icons and passes `--self-test`.

- [x] Windows — *2026-11-23 (Windows 11, Python 3.14), before the merge of the GNOME and KDE
  fixes:* 1,408 passed; ruff, mypy, `extract` and the site clean (`lang.js` reordered itself on
  every build: fixed). `build.ps1` built, its packaged self-test and CLI check passed;
  `test_installer.ps1` passed all 16 checks (install, installed self-test, shortcut, uninstall,
  data kept, the real install untouched); the built program starts with its icons.
  *2026-11-30, after the engines were bundled:* `build.ps1` ran the whole suite and built; the
  packaged self-test and CLI check passed; `test_installer.ps1` passed 18 checks keeping data and
  18 deleting it; ruff, format, mypy and `extract` clean. The built program imported the three PDF
  extracts with its own Audiveris (25 s, 117 s, 406 s). `build_site.py` runs, but the committed
  `website/` is older than `docs/` and changes when built.
- [ ] GNOME — *2026-11-30, Debian 13 Wayland:* the Linux CI test selection passed
  (2,278 passed, one deselected), as did the source self-test, ruff and mypy.
- [ ] KDE — *2026-11-30, KDE Plasma 6.3.6 on Debian 13 Wayland:* the source-program
  self-test, 11 desktop-theme tests, ruff and mypy passed. The Linux CI selection had
  2,277 passed, one deselected and one failure: the single-instance subprocess timed out
  in the full run, but its test group and 44 tests including preceding UI tests passed on
  rerun. An isolated build produced the `.deb`, archive and AppImage; checksums and the
  packaged app and AppImage self-tests passed. The `.deb` was not installed.
- [ ] XFCE — *2026-11-30, Debian 13 X11, commit `f5ca0e2`:* the Linux CI selection had
  2,309 passed, one deselected and three failures: the German app catalogue is not in
  `LANGUAGES`, and the German site catalogue lacks the `videos` block (two tests). An isolated
  build produced the `.deb` and `.tar.gz`; their checksums and the packaged self-test passed.
  The `.deb` was not installed.

### 1.2 The tutorial card (changed, H5)

Start *Orpheus' Journey* (the offer on a fresh settings file, or from Help). The story above each
task is in **justified paragraphs with a gap between them**: the prologue, a chapter's story, a
clue, the finale. In English, Arabic (justified right to left) and Japanese or Chinese, at 100 % and
150 %, light and dark; nothing cut at the card's bottom.

- [x] Windows — *2026-11-23, in English:* the offer and the first chapter, at 100 % and 150 %,
  light and dark: two justified paragraphs with a gap, the clue box below, nothing cut, the card
  inside the window. Arabic and Japanese could not be seen: there is no interface translation yet
  (G3), so the card is English in every language.
- [ ] GNOME — *2026-11-30, by `tools/platform_checks.py`:* 13 tutorial tests passed;
  light and dark screenshots were captured at Qt scale factors 1 and 1.5. Visual and
  language checks remain.
- [ ] KDE — *2026-11-30, by `tools/platform_checks.py`:* 13 tutorial tests passed and
  screenshots were captured at Qt scale factors 1 and 1.5, in light and dark. The screenshots
  and language cases still need a person's review.
- [ ] XFCE — *2026-11-30, by `tools/platform_checks.py`:* 13 tutorial tests passed and
  screenshots were captured at Qt scale factors 1 and 1.5, in light and dark. Visual and
  language checks remain.

### 1.3 Dark and light followed live (fixed on every OS)

With the theme on *Follow Windows* / *Follow the system*: switch the desktop from dark to light and
back while Euterpes runs. The whole window follows, both ways, **the tutorial card included** (it
kept its old colours before: nearly invisible text). Euterpes keeps its own purple accent on
purpose, whatever the desktop's.

- [x] Windows (*Settings ▸ Personalisation ▸ Colours ▸ Choose your mode*) — *2026-11-23:* the
  app mode flipped from dark to light and back while Euterpes ran (the setting written and
  announced as Settings does), the tutorial card open: the whole window and the card followed both
  ways within a second; the purple accent kept.
- [ ] GNOME (re-check)
- [ ] KDE (re-check)

### 1.4 Choose your library ▸ Browse (fixed on every OS)

On a fresh settings file, the first start's *Choose your library* dialog: **Browse** opens in the
folder shown in the box (Documents), not an unrelated one. On KDE it is KDE's own folder chooser.

- [x] Windows — *2026-11-23:* Browse asks the dialog to open at the folder in the box
  (`Documents\Euterpes\Library`, which exists on this machine); a missing one starts at its
  nearest existing parent (tested). Roadmap F5 moves this question into the installer.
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

- [x] Windows — *2026-11-23, all work.* Strike with TimGM6mb: the guitar's A2 in its own sound,
  dying away; 62 holding sounds offered, no piano or guitar; the violin chooses its sound. The four
  metronome views drawn and remembered. Key: right signature and one Undo, **but it changed only
  the clicked staff: fixed**, every staff now (a transposing one gets its written key). Rehearsal
  mark boxed and bold. TimGM6mb starts on Piano 1, in General MIDI order. MusicXML written by
  Audiveris (no MuseScore here) from three seed PDFs: every staff in time to the end. Composition:
  its window test passes and the page draws right.
- [ ] GNOME
- [ ] KDE

### 1.6 Since 24 November (branch `roadmap-small-items`)

- **Tempo up to 400 %:** the bottom bar's Tempo box reaches 400 %; play the minuet there and the
  notes stay even, none dropped or bunched (C15).
- **Undo and Redo with the quick tools:** two arrows right of Save at the top right of the
  ribbon, on every tab (Write, Marks, Score, View) and on the Practice page; greyed out until a
  change, then each takes one step. The History group is gone from the Write tab. Icons crisp at
  100 % and 150 %, light and dark (G20).
- **One window at a time (M5):** with Euterpes open (and minimised once, behind another window
  once), double-click a `.ly` file in the file manager (Explorer, Nautilus, Dolphin): no second
  window or second sound; the running window comes to the front and opens the file, asking
  first if the score has unsaved changes. Launching Euterpes from the menu again only brings it
  forward. On GNOME and KDE Wayland, check it really comes to the front (activation token). Also
  the built program (installer or `.deb`), and on Windows two accounts at once do not share it.
- **Scroll while playing (G21):** play a long score in scroll mode and in page mode; while it
  plays, scroll away with the wheel (and a touchpad's two-finger scroll, which comes in many
  small steps), drag the scroll bar, middle-drag, use the page arrows: the view stays put; four
  seconds after the last move, or as soon as the cursor is on screen again, it follows again.
- **The held stick is silent (C14):** Metronome page, Start; while it swings and clicks, press
  the stick, drag it up or down and hold still for a few seconds: no clicks; let go: it clicks at
  the new tempo from the side it was let go on. A plain click on the swinging stick still stops
  it. Try with the mouse and, where there is one, a touchpad or touch screen.
- **Loop the selected bars (B6):** on the Write page, click a note in bar 2, Shift-click one in
  bar 3, press the Loop button (bottom bar): bars 2 and 3 shaded, Play starts at bar 2 and only
  those bars are heard, round and round. With nothing selected, Loop repeats the bars chosen
  with Alt and a drag. Rest the mouse on the Loop button: the tooltip says both ways.
- **Where a click puts the cursor (A23):** stopped, Select mode: move over the bare staff (text
  cursor I-beam), over a note (arrow); click the bare staff in bar 3: the red cursor stays there
  and Play starts from it. Choose a note value (Write mode): the pointer is a cross on the staff
  and a click writes. While playing, a click on the bare staff does not jump. Pointer shapes as
  the desktop draws them (Windows, GNOME, KDE cursor themes).
- **Espressivo and trill lines drawn (A14):** open the Chopin nocturne from the library: bar 7
  (and 23) shows "tr" with a wavy line up to the grace notes; type `c''4\espressivo` in a score:
  a small `<>` by the head. Both clear and crisp at 100 % and 150 %, light and dark, and in the
  PDF export.
- **Staccato dots by their notes (A14):** the Chopin nocturne's left hand, bars 6 to 10: each dot
  just above its low note, not over the staff; dots inside the staff sit in a space, not on a line.
- **Colours of your own (G22):** Options ▸ General ▸ Accent colour: pick a green; tabs, checked
  boxes, accent buttons turn green at once; switch theme (light, dark, sepia, midnight, contrast):
  the green stays; Text colour likewise; close and restart: kept; **Use the theme's colour**
  undoes it. The colour picker is the desktop's own (Windows, GNOME, KDE) and opens on the
  current colour; a very light accent gets black text on it, a dark one white.
- **Drag a note to another beat (A19):** Select mode, the minuet's bar 2: drag the D sideways onto
  the next G: the D is on beat 2, a rest on beat 1, the text changed to match; drag it back; Ctrl+Z
  undoes one move. A drag of different lengths says why it is refused. With a touchpad and a
  mouse; a slightly slanted drag should still count as sideways.

- [x] Windows — *2026-11-30, by `tools/platform_checks.py` (Windows 11, screen at 125 %, and
  150 % on top):* the tests behind every item pass on the real desktop (the three Undo and Redo
  tests first failed: the tests looked for the menus outside the title bar; corrected; one
  pointer-shape test failed in one of the runs and passed when run again), and the
  pictures show the trill, espressivo, staccato dots, loop shading, own accent and ribbon whole.
  Not seen or heard by a person: the sound, a touchpad, pointer shapes, the colour picker, a file
  double-clicked in Explorer, two accounts at once.
- [x] GNOME — *2026-11-30, by `tools/platform_checks.py`:* all 11 scripted groups passed
  on Wayland and 16 screenshots were captured at Qt scale factors 1 and 1.5. The manual
  sound, input, cursor, file-manager and live-theme checks remain.
- [x] KDE — *2026-11-30, by `tools/platform_checks.py`:* all 11 scripted groups passed
  on Wayland; 16 screenshots were captured at Qt scale factors 1 and 1.5. Sound by ear,
  touchpad, cursor shapes, colour picker, Dolphin activation and live theme switching remain
  to be checked by a person.
- [x] XFCE — *2026-11-30, Debian 13 X11, by `tools/platform_checks.py`:* all 11 scripted
  groups passed; 16 screenshots were captured at Qt scale factors 1 and 1.5. Sound by ear,
  touchpad, cursor shapes, colour picker, file-manager activation and live theme switching
  remain to be checked by a person.

## 2. Windows only: shared code changed for Linux, Windows must be as before

Checked 2026-11-23 on Windows 11, from source and with the window driven on the native platform.

- [x] **Icons still Segoe Fluent Icons** (`ui/icons.py` draws bundled Fluent SVGs only where those
  fonts are missing): rail, ribbon and bottom bar as before. *As before.*
- [x] **Interface font still Segoe UI** (`ui/theme.py` falls back to the desktop's font otherwise).
  *As before* (Segoe UI Variable Text).
- [x] **The rail** sizes its buttons to the longest label: no wider than before, nothing cut, in
  English and at 150 %. *6 px wider (78 to 84), on purpose:* the old width cut "Met…ome" and
  "Comp…tion" on Windows; now every label is whole, at 100 % and 150 %.
- [x] **Documents folder**: the library and file dialogs default to the real Documents folder,
  also when it is redirected to OneDrive. *As before;* matches the shell's Documents. Not
  redirected to OneDrive on this machine, so that case was not seen (its code is unchanged).
- [x] **LilyPond found** in Program Files and `%LOCALAPPDATA%\Programs`; Export ▸ PDF engraved by
  LilyPond works. *Found (2.26.0 in `%LOCALAPPDATA%\Programs`), PDF works;* **a score with a
  picture beside it failed** (the Seikilos opening score): fixed, LilyPond now searches the
  score's folder.
- [x] **Sound and the microphone**: Play, the tuner's tone and Listen work as before. *As before*
  by their streams (output and microphone running at their block rates); not heard by ear.
- [x] **The error report** hides the home folder: trigger one, no user name shows. **The window
  showed it** (only the copied report hid it): fixed, both hide it.
- [x] **Theme menu** says *Follow Windows* (on Linux, *Follow the system*). *As before.*
- [x] **Docs**: `docs/getting-started.md` (all languages) names Linux in the requirements and
  install; `docs/tuner.md`, `docs/playback.md`, `docs/composition.md` describe the new features.
  Skim them for anything wrong on Windows. *Nothing wrong on Windows;* `docs/writing.md` still
  said keys are typed only in the text: corrected.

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
