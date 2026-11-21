# Diagnostics

Status of Euterpes as found by testing the real program, written so that an agent who picks the
work up later does not have to re-evaluate everything. Started 2026-11-21 on branch
`rebuild-core` at commit `a1b244a` (plus the user's uncommitted edit of `ROADMAP.md`).

**State of this file: IN PROGRESS.** The audit sections are filled in as the audit lands. If a
section says "pending", that part has not been verified yet: do not assume it works.

## 0. Read this first

- The user's verdict on earlier agents (Hermes and others): they ticked roadmap boxes for features
  that do not work in the real program. The tests pass (1117) and lint is clean, yet a single
  screenshot shows visible bugs. **A green test suite here proves very little.** Many UI tests
  check internal numbers, not what the user sees.
- Therefore: a feature counts as working only when it has been driven in the real window (or the
  real CLI) and looked at. Every claim in sections 3 and 4 says how it was checked.
- `CLAUDE.md` holds the hard rules (layers, the text is the truth, Fractions, ports, style, no
  commits unless asked, nothing installed outside `.venv`, no downloaded programs run).
- The user's standing preferences (from memory): no data leaves the machine except the update
  check; no memory growth over time (bounded queues, mic open only while needed); edit files with
  the Edit/Write tools, not Bash heredocs (Bash mangles backslashes, which breaks LilyPond text);
  interface modelled on ZettelApp (`C:/Users/quiia/Desktop/ZettelApp/zettelapp/ui`).

## 1. Baseline (2026-11-21, before any fix)

| Check | Result |
|---|---|
| `pytest` (whole suite, offscreen) | 1117 passed in 168 s |
| `ruff check .` | clean |
| `ruff format --check .` | clean (365 files) |
| `mypy` (core, services) | clean (65 files) |
| LilyPond | installed: `C:/Users/quiia/AppData/Local/Programs/LilyPond/2.26.0/bin/lilypond.exe` |
| Inno Setup 6 | installed: `C:/Users/quiia/AppData/Local/Programs/Inno Setup 6` |
| Python | 3.14.7 in `.venv`, PySide6 6.12.0, numpy 2.5.5, piper-tts 1.8.0, onnxruntime 1.32.0 |
| Machine | Windows 11, 8 logical CPUs |

## 2. How to test for real

### 2.1 Offscreen screenshots that can actually be read

Offscreen Qt on Windows draws every letter as an empty box unless it is told where the fonts
are. Always set **both**:

```
QT_QPA_PLATFORM=offscreen
QT_QPA_FONTDIR=C:/Windows/Fonts
```

### 2.2 Never touch the user's real settings

Preferences live in the registry (`HKCU\Software\Euterpes\Euterpes`). A probe must redirect them:

```
EUTERPES_SETTINGS_FILE=<scratch>/settings.ini
LOCALAPPDATA=<scratch>/local
```

**Defect:** `tools/live_shots.py` sets neither, so it reads and writes the user's real
preferences (it was run once on 2026-11-21 before this was noticed; it opened with the user's
saved page mode and theme). It must set both variables, and `QT_QPA_FONTDIR`, before it imports
Qt. `tests/conftest.py` does isolate the test suite correctly.

### 2.3 Driving the real window

```python
import os, sys
os.environ.update(QT_QPA_PLATFORM="offscreen", QT_QPA_FONTDIR="C:/Windows/Fonts",
                  EUTERPES_SETTINGS_FILE=SCRATCH + "/settings.ini", LOCALAPPDATA=SCRATCH + "/local")
sys.path.insert(0, "c:/Users/quiia/Desktop/Euterpes")
from PySide6.QtWidgets import QApplication
from PySide6.QtTest import QTest
from euterpes.services.player import Player
from euterpes.services.session import Session
from euterpes.ui.main_window import MainWindow, welcome_text
from euterpes.ui.score_view import load_music_font
from tests.fakes import FakeClock, RecordingSynth

app = QApplication.instance() or QApplication([])
clock, synth = FakeClock(10.0), RecordingSynth()
window = MainWindow(Session(welcome_text()), Player(clock, synth), load_music_font())
window.resize(1280, 800); window.show(); app.processEvents()
# drive: QTest.mouseClick / mousePress / mouseMove / mouseRelease / keyClick on real widgets
# animate playback: clock.advance(dt); then call the window's timer slot (MainWindow._tick)
# look: window.grab().save(path), then open the PNG and inspect it
```

Run probes with `.venv/Scripts/python` from the repo root. Write probe scripts with the Write
tool (see the Bash backslash quirk above).

### 2.4 What a real check looks like

1. Drive the feature the way a user would (mouse and keys on the real widgets, menus' actions).
2. Read the result back: the score text from the session, what `RecordingSynth` was asked to play
   and when, the files written.
3. Screenshot and look at it. Zoom in on details (`QImage.copy(...).scaled(...)`).
4. Try the edge cases: two staves, chords, rests, ties, tuplets, the first and last note, page
   mode vs continuous vs follow mode, zoom, another theme, a large library piece, undo and redo.

## 3. First-hand observations (lead, 2026-11-21)

Screenshot of the Write page at 1000x900 with the user's real settings (light paper, paginated,
"fit" paper):

- The clefs and the start of the first system are cut off at the left edge of the score.
- Only bars 1 to 5 of the 8-bar welcome Minuet are on screen; the second system is missing (the
  "fit" page is shorter than the viewport and holds one system).
- The palette strip under the toolbar is badly laid out: a small "Write" button, a bare "Select"
  label, a stray vertical rule, two loose rows of symbols. This is the "terribly formatted" Write
  page options the roadmap complains about.
- A purple disc sits half hidden at the top-left corner of the score: the text ribbon's pill,
  overlapping the music.
- Composition page: a large empty white box fills the page under "Staff 1 is Piccolo" with the
  two-staff welcome score loaded.
- Tuner dial: the scale labels may read "-50" on both sides (pending verification).
- Metronome page opens at "183 a minute", "Presto" (pending: is that a stale setting or a
  default?).

Code read by the lead in `euterpes/ui/score_view.py` (each needs a reproduction, pending):

- Page mode paints the cursor shifted twice: `cursor_rect()` subtracts the page shift
  (`score_view.py:359-360`) and `paintEvent` has already translated the painter by the same
  shift (`_shift_painter`, `score_view.py:537-540`) before `_paint_cursor` uses `cursor_rect()`.
- `_finish_band` (`score_view.py:955-975`) hit-tests rectangles and bare-staff clicks in raw
  widget pixels, ignoring the page shift and the follow shift that `_point()` undoes elsewhere.
  So in page mode (page 2 on, or any non-zero sheet top) and in follow mode, rectangle selection
  and clicking the bare staff (cursor placement, writing a note) should land in the wrong place.
- `_crossed_staff` (`score_view.py:910-926`) compares the mouse y in widget pixels with staff tops
  in layout space, again without the page shift.
- "Follow mode" (`set_follow_mode`, `_recentre_follow`, `_systems_in`) shows only the system that
  holds the cursor of a normally line-broken layout and slides it sideways. That is not the
  roadmap's infinite scroll (one endless line, clef/key/time pinned at the left, the bars moving
  past a fixed cursor): at each line break the view jumps to the next system.
- The "bounce" cursor style bobs on `time.monotonic()` (`score_view.py:689-697`), unrelated to
  the notes, which matches the complaint "cursor bouncing and jumping doesnt align with notes
  positions". A bounce should land on each note at its onset and arc between notes.
- `MainWindow` defines `_zoom` twice (`main_window.py:792` and `:1242`); the second silently
  replaces the first.

### 3.1 Confirmed by the lead's own probe (`scratchpad/lead/probe_page_mode.py`, 2026-11-21)

Mozart Menuet KV 2 from the library seed, window 1280x900, isolated settings.

- **CONFIRMED, critical: fixed paper sizes are ten times too large.** With A4 chosen,
  `ScoreView.page_size` is `(1199.4, 1697.4)` staff spaces. A4 at the printed 1.75 mm staff is
  120 x 169.7 staff spaces. `Paper.staff_spaces(zoom)` (`euterpes/ui/papers.py:36-44`) returns
  `mm * zoom / 1.75`, which is pixels, and `MainWindow._paper_spaces` (`main_window.py:1220`)
  hands that to `ScoreView.set_page_size`, which treats it as staff spaces. Result on screen: the
  whole piece is laid out as ONE system about 12,000 px wide running off the right edge, no sheet
  edge visible, the title far off screen, "Page 1 of 1". Every named paper (A3 to Tabloid),
  custom and landscape is affected; only "fit" escapes. The fix is to return
  `mm / STAFF_SPACE_MM` (zoom-independent) and stop re-sending the size on every zoom
  (`MainWindow._zoom` at `main_window.py:1242`). `tests/ui/test_papers.py` must be checked: it
  probably asserts the wrong formula.
- **CONFIRMED, major: follow ("infinite scroll") mode is not what the roadmap asks.** Frames of
  a playback in follow mode: the cursor does stay at a fixed x (80 px), but the clef, key and time
  signature scroll away to the left with the music, the title slides along and is cut off
  ("...noforte, Köch. Verz. N°2"), and the shown line is an ordinary line-broken system that ends
  at its last bar with empty paper after it; at the line break the view jumps to the next system.
  Needed: one unbroken line for the whole piece, the clef/key/time of the current place pinned at
  the left over an opaque strip, no header, the bars sliding under a fixed cursor.
- **RESOLVED, the lead's first screenshot (clefs cut off, only bars 1-5 shown) was follow
  mode.** The user's real preferences (registry, read-only query) are `score/follow=true`,
  `score/pageMode=false`, `write/textPanel=false`, `metronome/perMinute=183`,
  `playback/metronome=true`, `tutorial/state=declined`, library at
  `C:\Users\quiia\Documents\Euterpes\Library`. So the user meets broken follow mode every time
  the program opens: `_recentre_follow` (`score_view.py:313-322`) shifts the music left until the
  cursor is 8 staff spaces from the edge, which at position 0 already pushes the clef partly off
  screen. With fresh default settings ("fit" pages) the same window shows both systems, clefs and
  brace correctly. The metronome's "183 a minute" is the user's stored value, not a default.
- **CONFIRMED, critical: in page mode the cursor vanishes from page 2 on**
  (`scratchpad/lead/probe_shifts.py`, welcome score with the text panel shown, 1000x900, "fit"
  paper giving two pages). Cursor set inside bar 7 on page 2: it should be drawn from y=108 to
  y=288 in the view; no cursor pixel exists anywhere in the view. Cause: the doubled page shift
  (`cursor_rect()` subtracts it, `_shift_painter` already translated the painter). Practice marks
  and effects that use `cursor_rect` coordinates are suspect for the same reason.
- **CONFIRMED, critical: page mode never turns the page during playback.** Nothing calls
  `turn_page` except the arrow buttons and Ctrl+Left/Right; `_follow_playback`
  (`main_window.py:845`) only calls `ensureVisible`. With the cursor invisible on later pages
  too, playing or practising a score longer than one page shows a page with no cursor while the
  music goes on elsewhere.
- **CONFIRMED, major: in follow mode a click on the bare staff lands at the wrong moment.**
  Clicking on screen where bar 3 starts (position 3/2) reports `place.position == 0`, because
  `_finish_band` (`score_view.py:955-962`) divides raw widget pixels by the zoom without undoing
  `x_shift`. Writing a note by clicking (Write mode) and placing the cursor use that place, so
  both go to the wrong bar in follow mode. Rectangle selection uses raw pixels the same way.
- **CONFIRMED, minor: the bottom bar's bar/time read-out is squeezed** to a single "B" at
  1280 px wide in page mode (`window_write_page`); it reads "Bar 3 · 0:06.0" only when there is
  room. It needs a minimum width.

Defaults (`euterpes/settings.py`): `THEME = "system"`, `SCORE_THEME = "light"`,
`SCORE_PAGE_MODE = True`, `SCORE_PAPER = "fit"`. So the open item "default theme should be
system's for the app and light for the score background" is already the default in the settings
table; whether "system" really follows Windows' light/dark choice is pending.

## 4. Audit findings by area

Pending: an 11-slice audit is running (each slice driven offscreen by one agent and re-checked
by a second agent who tries to break every "works" verdict). Probes, screenshots and long
reports are under the session scratchpad `audit/<slice>/` (temporary; the findings that matter
are copied here).

## 5. Research notes

### 5.1 The Seikilos epitaph (for "the initial music should be seikilos epitaph")

Source: the LilyPond `<score>` block in the English Wikipedia article "Seikilos epitaph" (raw
wikitext, fetched 2026-11-21), cross-checked against the article's text: the transcription is "in
two sharps", the pitch centres are A and E, Winnington-Ingram: "The scale employed is the
diatonic octave from e to e (in two sharps). The tonic seems to be a; the cadence is a f# e."

- Key D major signature (two sharps; the mode is the octave E to E, tonic A), time 6/8, eight
  bars (each line of the poem is twelve quavers, written as two 6/8 bars).
- The wiki code has an octave slip on the first leap: `\relative c'' { a8 e'4 ...` gives A4 then
  E6. The leap is a fourth (A4 to E5); with that fixed the melody spans E4 to E5 and ends on the
  cadence A4 F#4 E4, as the article describes.
- Melody (absolute pitches, quaver = 1): bar 1 A4(1) E5(2) E5(3); bar 2 C#5 D5 E5 (1 each,
  slurred) D5(3); bar 3 C#5(2) D5(1) E5(1) D5 C#5 (slurred); bar 4 B4(1) A4(2) B4 G4 (1+2,
  slurred); bar 5 A4 C#5 E5 D5 C#5 D5 (C#5-D5 slurred); bar 6 C#5(1) A4(2) B4 G4 (1+2,
  slurred); bar 7 A4 C#5 B4 D5 E5 C#5; bar 8 A4(1) A4(2) A4 F#4 E4 (slurred), final bar line.
- Syllables: Hó-son zêis, phaí-nou / mē-dèn hó-lōs sù lu-poû / pròs o-lí-gon és-ti tò zên /
  tò té-los ho khró-nos ap-ai-teî. Greek: Ὅ-σον ζῇς φαί-νου / μη-δὲν ὅ-λως σὺ λυ-ποῦ /
  πρὸς ὀ-λί-γον ἔσ-τι τὸ ζῆν / τὸ τέ-λος ὁ χρό-νος ἀπ-αι-τεῖ. Melismas: phaí (3 notes), lōs (2),
  poû (2), és (2), zên (2), teî (3).
- Translation (Landels 1999): "As long as you live, let the world see you, and don't make yourself
  miserable; life is short, and Time demands his due."
- Tempo: the wiki's MIDI uses quaver = 150, i.e. `\tempo 4. = 50`.
- Licence: the melody and the Greek text are ancient (public domain). Write our own LilyPond
  encoding from the pitches above rather than copying the CC BY-SA wiki code verbatim.
- The welcome score can only show the lyrics once the reader supports lyrics (roadmap "easy
  lyrics insertion"); see section 4 for what the reader does with `\lyricmode` today.
