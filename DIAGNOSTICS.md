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

os.environ.update(
    QT_QPA_PLATFORM="offscreen",
    QT_QPA_FONTDIR="C:/Windows/Fonts",
    EUTERPES_SETTINGS_FILE=SCRATCH + "/settings.ini",
    LOCALAPPDATA=SCRATCH + "/local",
)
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
window.resize(1280, 800)
window.show()
app.processEvents()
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
  too, playing or practicing a score longer than one page shows a page with no cursor while the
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

An 11-slice audit was launched on 2026-11-21. Every auditor hit the account's usage limit before
writing its report; six of them had run real probes first. Their probe outputs and screenshots
were recovered from the transcripts and the scratchpad (`audit/<slice>/`, temporary) and are
summarised here. **Not audited at all (auditors died before probing): sound (playback,
soundfonts, WAV/MP3, tuner, metronome, mutes), import/export and CLI, interface (themes,
translations, library, composition page, options, tutorial, illustrations), packaging,
docs/website/coverage.** Treat those areas as unverified.

IDs below (SV-, ME-, KT-, PR-, EN-, WF-) are used by the plan in section 6.

### 4.1 Score view (SV) — probes `audit/score-view/p01..p08`, lead probes in `lead/`

- **SV-1 critical, CONFIRMED.** Fixed papers ten times too large (section 3.1). Units mix-up in
  `Paper.staff_spaces` / `MainWindow._paper_spaces`. With the units fixed, the screen's line
  breaks equal the PDF's ("same line breaks as PDF once fixed: True", A4 and A5). The PDF
  MediaBox is right for every paper (A3 842x1191 pt, A4 595x842, landscape, custom).
- **SV-2 critical, CONFIRMED.** Page mode: the cursor is invisible from page 2 on (double shift).
- **SV-3 critical, CONFIRMED.** Page mode: the page never turns during playback or practice
  (Mozart at t=54 s: cursor on system 2, `view.page=0`).
- **SV-4 major, CONFIRMED.** Page mode: the view is as tall as the whole stack of pages (1542 px
  for 3 pages) while only one page is painted, so the scroll bar scrolls into blank paper; Page
  Up/Down scroll instead of turning pages.
- **SV-5 minor, CONFIRMED.** The "Page n of m" label updates only on the next timer tick after a
  page turn (Ctrl+Right showed "Page 2 of 3" while on page 3).
- **SV-6 major, CONFIRMED.** Follow mode is not infinite scroll: clef off screen in 138 of 139
  frames; in 87 of 139 frames the line ends before 60 % of the view (empty paper on the right);
  the view jumps at every line break; the title slides with the music.
- **SV-7 critical, CONFIRMED.** Follow mode: from the second system on, the shown system is
  drawn at its layout height (y=298 px) in a view pinned to the viewport height (478 px), so its
  lower staff is cut off at the bottom.
- **SV-8 OK, CONFIRMED.** Continuous (scroll) mode: the cursor sits within 1 px of the note
  columns at every onset, for every cursor style, constant speed on and off.
- **SV-9 major.** The "bounce" cursor bobs on a wall-clock sine (`score_view.py:689`), not on
  the notes: this is "cursor bouncing doesnt align with notes". It should land on each onset.
- **SV-10 minor, CONFIRMED.** Bottom bar read-out squeezed to "B" when space is short.

### 4.2 Mouse editing (ME) — probes `audit/mouse-editing/p00..p11`

- **ME-1 critical, CONFIRMED.** Page 2 and later: a click on a bass note with 1 px of jitter
  moves the note to the other staff (`_crossed_staff` mixes widget and layout coordinates); on
  page 1 the same gesture changes nothing. Undo restores it.
- **ME-2 critical, CONFIRMED.** Page 2 and later: a bare-staff click in Write mode writes into
  the music of page 1 (`<f' g,>8` added in bar 1); a rectangle selects the wrong notes.
- **ME-3 critical, CONFIRMED.** Follow mode: rectangles select nothing or the wrong note; a
  Write click adds `<c c'''>4` to the first note of the piece. Same root cause: `_finish_band`
  and `_crossed_staff` ignore the page and follow shifts.
- **ME-4 major, CONFIRMED.** Write mode: a quarter into a quarter rest does nothing, silently;
  a whole note into a quarter rest does nothing, silently (should fill/refuse with a reason).
- **ME-5 major, CONFIRMED.** "Click a palette symbol, then click a note" does nothing (flash:
  "Click a note first..."): the A1.a claim is false. With a note selected, marks apply and a
  second click removes them (works).
- **ME-6 major, CONFIRMED.** Palette glyphs use wrong code points: staccato U+E0A2 is
  `noteheadWhole`, tenuto U+E0A4 `noteheadBlack`, accent/marcato/fermata/mordent/turn/
  prallprall/breath/segno/hairpins point at empty or unrelated code points. Correct SMuFL:
  articStaccatoAbove E4A2, articStaccatissimoAbove E4A6, articAccentAbove E4A0,
  articTenutoAbove E4A4, articMarcatoAbove E4AC, fermataAbove E4C0, ornamentTrill E566,
  ornamentMordent E56D, ornamentTremblement E56E, ornamentTurn E567, breathMarkComma E4CE,
  segno E047, dynamicCrescendoHairpin E53E, dynamicDiminuendoHairpin E53F. The metrics subset
  (`resources/smufl/bravura.json`) has only 92 glyphs.
- **ME-7 minor, CONFIRMED.** Hit tolerance 0.4 sp: a click 0.5 sp beside a head or on the
  stem selects nothing.
- **ME-8 works, CONFIRMED.** Drag a note up/down: right pitch in the key, ghost and flash name,
  following notes keep their pitch in `\relative`, one Undo restores. Rectangle select, Up on
  a selection, Ctrl+C (`\fixed c' { d'4 g8 a8 b8 c'8 }`), marks toggle: work on page 1.
- **ME-9 major, CONFIRMED.** Two voices on a staff: a Write click on the lower voice's rest adds
  a chord note to the upper voice (`<c e,>2`) instead of filling the lower voice's rest.

### 4.3 Keyboard and text (KT) — probes `audit/keyboard-text/p01..p06`

- **KT-1 major, CONFIRMED.** Octave or step moves of one chord note in `\relative` move the
  chord's later notes too: `<c e g>` with E up an octave gives `<c e' g>` = C4 E5 G5. Breaks the
  "untouched notes keep their pitch" rule (the property test does not cover chords).
- **KT-2 major, CONFIRMED.** A letter typed with a rest selected does nothing, silently.
- **KT-3 major, CONFIRMED.** Right arrow gets stuck in multi-voice music (Rachmaninoff right
  hand: stuck on event 2 after 120 presses).
- **KT-4 major, CONFIRMED.** The view does not follow the keyboard selection: page mode stays
  on page 1 while the selection is on page 2; scroll mode does not scroll (selection at
  y=1995 px, view shows 0-601).
- **KT-5 note.** Typing 77 keys: mean 19 ms, max 38 ms per key on a small score (fine).
- **KT-6 unknown.** The undo probe (`p06_undo.py`) hung past 300 s: probably a modal dialog
  waiting offscreen, possibly a real hang. Reproduce.

### 4.4 Practice (PR) — probes `audit/practice/p01..p09`

- **PR-1 works, CONFIRMED.** Wait for me with the on-screen piano (wrong note marked, right
  note advances), Keep tempo with a fake MIDI port (correct/early/late/wrong/missed with
  milliseconds), count-in, the fake microphone in both modes, both hands awaited together.
- **PR-2 critical.** Pages do not turn during practice (= SV-3); cursor invisible on page 2
  (= SV-2).
- **PR-3 major, CONFIRMED.** During practice, after a click on the score, typed letters edit
  the score (`e'4 d4 r4 c8...` inserted) instead of playing the on-screen piano.
- **PR-4 minor, CONFIRMED.** Changing the effects in Options does not reach the score until
  the Practice page is entered again.
- **PR-5 minor, CONFIRMED.** Practice with the microphone muted starts silently (no message).
- **PR-6 minor.** The practice panel needs scrolling at ordinary window sizes (content 196 px
  taller than the panel at 1280x800).
- **PR-7 open.** Ghost-note durations, microphone calibration, audio transcription, M8: not
  audited.

### 4.5 Engraving (EN) — renders in `audit/engraving/shots`, inspected by the lead

- **EN-1 major, CONFIRMED visually.** Only `\trill` is drawn. `\mordent`, `\turn`, `\prall`,
  `\prallprall`, `\reverseturn`, `\upbow`, `\downbow`, `\espressivo`, `\portato`,
  `\snappizzicato`, `\open`, trill spans: nothing on the staff. The palette's mordent, turn and
  prallprall write text that never shows.
- **EN-2 major, CONFIRMED visually.** A `\clef` change in the middle of a bar: the notes of
  that bar BEFORE the change are drawn in the new clef (F3 drawn on the bass clef's F line in a
  treble bar), and no small clef is drawn at the change; the clef glyph appears only at the next
  bar. Cause: the "fewer ledger lines" heuristic in `analysis.positions` (commit 9478d8d). Notes
  must be placed in the clef in force at their onset, with a cue-size clef before the note where
  it changes.
- **EN-3 major, CONFIRMED visually.** Grace notes collide with their main note (no space
  reserved); grace groups (`\grace { a16 b }`) get separate flags instead of a beam.
- **EN-4 minor.** Nested tuplet brackets: the inner number sits on the outer bracket.
- **EN-5 OK.** Articulation sides follow the stems, chord ties, ties over bar lines, slurs above
  and below, tuplet numbers 3/5/6: acceptable.

### 4.6 Writing features (WF) — probes `audit/writing-features/`

- **WF-1.** Lyrics: not in the reader, the model or the engraver (to confirm in code).
- **WF-2.** Voices: read and played; editing goes to the wrong voice (ME-9).
- **WF-3.** MIDI on this machine: python-rtmidi 1.5.8 on the WinMM API, no input ports
  connected at the time. Bluetooth MIDI shows up in WinMM only through Windows MIDI Services or
  a vendor driver; nothing to do in the app beyond listing ports again when devices change.
- **WF-4.** The palette strip is the "terribly formatted" Write page options: a lone "Write"
  button, a bare "Select" label, a stray rule, two loose rows of mostly wrong glyphs (ME-6).

### 4.7 Interface (IN) — found by the lead

- **IN-1 major, CONFIRMED.** G3 "Every string in the ten other languages" is false: no interface
  catalogue exists, `LANGUAGES` lists English only, and the completeness test passes vacuously.
  (The website and the docs do have eleven languages; that is separate.)

## 6. Plan and progress log

Work packages in order. Each is done only when: the defect is reproduced by a probe, fixed,
proven by a new test that fails before the fix, the real window is screenshotted and looked at,
and the gate (pytest, ruff, format, mypy) is green. Update the log line when a step lands.

| WP | What | Findings | State |
|---|---|---|---|
| 1 | Score view geometry: paper units; one widget-to-layout transform used by painting, hit tests, bands and drags; page mode sized to one page, turning with the cursor and the selection, Page Up/Down, label at once; follow mode as a true endless line with the clef, key and time pinned; the bounce cursor landing on onsets; scroll to the selection; bottom read-out width | SV-1..7, SV-9, SV-10, ME-1..3, KT-4, PR-2 | done |
| 2 | Editing correctness: palette code points; armed palette symbol then click; writing into rests; hit tolerance and stems; chord-note moves in `\relative`; letters on a rest; arrow keys in many voices; the voice a click writes into; keys go to the piano while practicing | ME-4..7, ME-9, KT-1..3, PR-3 | done |
| 3 | Engraving: ornaments and bowings; clefs changing inside a bar; grace-note room and beams | EN-1..3 | done |
| 4 | The Write page ribbon, in the manner of Word: tabs, captioned groups, big and small buttons | WF-4 | done |
| 5 | Lyrics in the reader, model, engraver; easy lyrics entry; Seikilos as the initial music | WF-1 | done |
| 5b | User request 2026-11-21: larger page margins, configurable margins and line spacing | — | done |
| 6 | Several voices on a staff: choosing the voice to write in | ME-9, WF-2 | todo |
| 7 | Installer: soundfont tiers none / light / standard / best | roadmap | done |
| 8 | Audit the unaudited areas: sound, import/export/CLI, interface, packaging, docs | section 4 | todo |
| 9 | Practice leftovers: effects applied at once, muted-mic message, panel height, ghost durations | PR-4..7 | todo |
| 10 | Real interface translations: G3 was ticked with none at all (see 4.7) | IN-1 | todo |

Log (newest last):

- 2026-11-21 16:50 Audit salvaged into section 4. Starting WP1.
- 2026-11-21 WP1 done. `euterpes/ui/score_view.py` rewritten around *panes*: each pane moves
  some lines of the layout into place by one offset (scroll: one pane; pages: one pane per sheet,
  sheets stacked down the view with gaps, grown when a line is taller than the sheet; follow:
  one endless line from `LayoutOptions(single_line=True)` slid left by `x_shift`, with
  `pinned_signs()` drawn over an opaque strip at the left). Painting, the cursor, clicks, drags,
  rectangles, drops and Alt-bar choosing all convert through `_to_layout()` / the pane offsets;
  `view_point()`, `event_rect()`, `cursor_rect()` and `reveal()` are the public geometry.
  Playback and keyboard selection scroll with `reveal()` (whole sheets when they fit the window).
  `Paper.staff_spaces()` no longer takes a zoom (A4 = 120 x 169.7 staff spaces). The bounce
  cursor rises with `sin(pi * share)` between two onsets and lands on each. New tests:
  `tests/ui/test_page_mode.py`, `tests/ui/test_follow_mode.py` (24 behaviour tests, including
  every SV/ME regression above). `tools/live_shots.py` now isolates settings and sets the fonts.
  Probes: `scratchpad/lead/probe_wp1.py` (Mozart A4, Beethoven A5: pages 1..7 visited during
  playback with the cursor in sight; clicks on page 2 and in follow mode select the right note).
- 2026-11-21 WP2 done.
  - Palette glyphs are explicit SMuFL escapes named in comments
    (`tests/ui/test_palette.py` pins each one and checks it draws ink; 14 were wrong).
  - A palette symbol clicked with nothing selected is *armed* (`StaffEditor.armed`,
    `Palette.set_armed`): the next note clicked, or the note sounding where the bare staff is
    clicked, gets it; Esc or the same symbol again lets it go.
  - `set_pitch` respells the next chord note so `\relative` chords keep their other pitches
    (example test plus a Hypothesis chord property test, both failing on the old code).
  - The arrow keys walk the staff in time across voices that start and stop (`_neighbour`).
  - A Write click goes to the voice with a rest there (upper voice for steps at or above the
    middle line), else the chord nearest in pitch (`_target`). In Write mode a click on a rest
    writes into it instead of selecting it (`ScoreView.writes_on_rests`). A value longer than
    the rest fills the rest and says so.
  - Clicks find a head 0.6 sp to its side and find a note by its stem (`Layout.stems`).
  - During a practice run keys typed on the score go to the on-screen piano
    (`ScoreView.key_sink`) and staff edits are refused with a message
    (`StaffEditor.locked`, `PracticeController.running_changed`). Practice with the microphone
    muted is refused with a message.
  - `key_command` reads letters and digits from the key code when the event carries no text.
  - Not reproduced: KT-2 (a letter on a rest works when the key reaches the view) and ME-4 as
    reported (writing into a rest works; the auditor most likely had no note value chosen).
    The real problem found was the rest glyph catching the click, now fixed.
- 2026-11-21 WP3 done.
  - Ornaments, bowings, mutes, harmonics, snap pizzicato, portato, fermata lengths, segno, coda
    and the breath mark are drawn (`drawing.ARTICULATIONS`, stacked above by their ink boxes).
    The glyph metrics were added to `resources/smufl/bravura.json` from upstream Bravura 1.482,
    the same version as the bundled font (no existing entry differed), and the names were added
    to `tools/make_smufl_subset.py`.
  - The reader keeps `\breathe`, `\segno` and `\coda` written after a note: the palette's breath
    mark and segno had been writing text that was thrown away.
  - Clefs: notes are read in the clef in force at their onset (the "fewer ledger lines"
    heuristic of 9478d8d removed); a clef change inside a bar gets a small clef and room before
    the notes it governs (`Column.clef`); a bar line only repeats a clef when the clef *just
    before* it differs (`clef_before`, `key_before`), so a mid-bar change is no longer drawn
    again at the next bar.
  - Grace notes: stems up (lower voices down), a clear gap before the main note, and a group of
    beamable graces shares one beam with the slash on its first stem.
  - Golden display lists regenerated after checking every changed system (Bach: mordents and
    short trills appear; Chopin: trills, a turn, mid-bar clefs, graces, 23 -> 25 lines;
    Rachmaninoff: ledger lines of notes before clef changes; Mozart: fermata moved 0.01 sp).
  - Still not drawn: `\espressivo`, trill spans (`\startTrillSpan`). Minor: staccato dots of
    some low notes in beamed chord groups sit oddly (Chopin bar 7 left hand).
- 2026-11-21 WP4 done. `euterpes/ui/ribbon.py` (`Ribbon`, `RibbonPage`, `RibbonGroup`): Write
  (Mouse, Note, Accidentals, Clipboard, Words, History), Marks (Articulations, Ornaments,
  Dynamics, Signs), Score (Clef, Time, Transpose), View (Zoom, Show the score, Pages, Text);
  quick tools at the right of the tabs; folds to its tabs on a double-click
  (`RIBBON_COLLAPSED`). `Palette` is now a `QObject` that fills ribbon groups
  (`SymbolGroup`). Editing tabs are hidden while practicing. Tests: `tests/ui/test_ribbon.py`.
  Known: the window cannot be narrower than about 877 px because of the transport bar.
- 2026-11-21 WP5 done. Lyrics: `LyricsNode`/`LyricToken` in the syntax tree, parsed from
  `\addlyrics` (also postfix after any music), `\lyricsto`, `\new Lyrics`, `\lyricmode`
  variables; aligned after assembly by `euterpes/core/lyrics.py:singable`; `Event.lyrics`,
  `Score.lyrics` (`LyricLine` with the braces' span for editing); engraved under the staff
  (`drawing._lyrics`, columns widened by `analysis.lyric_width`); edited by
  `core/lilypond/lyric_edits.set_syllable`; typed in `ui/lyric_entry.py` (Ctrl+L). The
  welcome score is the Song of Seikilos (section 5.1); the Minuet moved to
  `tests/fixtures/scores/minuet.ly` with `tests.builders.minuet()`.
- 2026-11-21 Margins and spacing: `SCORE_MARGIN` (mm, 20), `SCORE_LINE_SPACE` (8),
  `SCORE_STAFF_SPACE` (7) in Options ▸ General; `ScoreView.set_layout_spacing`,
  `export_pdf(margin_mm=, line_space=, staff_space=)`. Gate: 1181 passed, ruff, mypy clean.
- Remaining, in order: WP6 voice choice UI, WP7 installer soundfont tiers, WP8 audits of the
  areas never audited (sound, import/export/CLI, interface, packaging, docs), WP9 practice
  leftovers, WP10 real translations, `\espressivo` and trill spans, translated docs that still
  mention the Minuet.
- 2026-11-21 FOUND: G3 is false. `euterpes/i18n.py` has `LANGUAGES = {"en": "English"}`, there is
  no `<code>.json` catalogue in the repo or anywhere in its history, and
  `test_every_catalogue_is_complete_and_sound` passes because it loops over no catalogues. The
  interface is English only (642 strings in `messages.json`). Added as WP10.
- 2026-11-21 User questions: the "3" (a real triplet, Mozart KV 2 bar 7), the soundfont
  download, the rhythm-game practice, the tuner, the metronome; requests: the bottom bar's
  metronome as a shortcut to its page, the text panel's tab as a rounded rectangle, and
  "practice" rather than "practice" everywhere (now a saved preference).
  - Soundfont download (WP7 done). FOUND: the installer wrote `sound\soundfont` etc. as value
    *names* in `HKCU\Software\Euterpes\Euterpes`; QSettings reads `sound/soundfont` as the
    value `soundfont` of the subkey `sound` (proved on a scratch key with `winreg` and
    QSettings: `scratchpad/lead/probe_registry.py`). So a downloaded soundfont was never used,
    and `test_installer.ps1` checked the same wrong name. The link itself worked. Now: tiers
    Light TimGM6mb (pretty-midi commit c58acef), Standard GeneralUser GS 2.0.3 (the author's
    repo, commit 9704918), Best MuseScore General (osuosl mirror), each with its SHA-256; Inno's
    download page with progress; silent installs only with `/SOUNDFONT=`. The script takes
    `/DAppName /DAppGuid /DSettingsKey /DSourceDir` so a probe copy installs as
    "EuterpesProbe": `scratchpad/inst/probe_installer.ps1` installed the light tier silently
    (file and hash right, the `sound` key right, the app's `soundfonts.apply` switched playback
    and the tuner tone to it: `probe_app_reads.py`), a silent install without the option
    downloaded nothing, a corrupted hash was refused ("File hash is incorrect") with the install
    still completing, and `/DELETEDATA` uninstalls left nothing. All three files open in
    `dsp/sf2.py` and play middle C from preset 0:0. The real `test_installer.ps1` was updated
    but not run: it backs up and restores the user's real settings.
  - Practice "like Guitar Hero / Trombone Champ": it ran (follow mode, every effect, bounce
    cursor, bars, shadow; 8 ms a frame), but the effects fired when the *cursor* reached a note,
    played or not, were 2 to 6 px small, and were clipped at the pane's lines in page mode.
    Now `PracticeDisplay.hit()` bursts notes judged CORRECT (green) or EARLY/LATE (amber),
    `ScoreView._paint_effects` paints them per pane over the sheet, sized from 0.9 sp; follow
    mode centres its line (`FOLLOW_TOP`, pinned signs moved with it). `pulse_events` removed.
  - Tuner: features of PLAN M13 present (tone, strings, fixed mode, A4, charts) but
    FOUND: `TuningLog` kept the last 6000 readings (about 100 s at 60 per second), so a long
    session's summary and drift described only its end; the chart showed the last 2 minutes;
    fixed-mode readings hundreds of cents off skewed the drift; the needle crossed the note's
    name; the tone's soundfont picker the plan asked for "next to TUNER_INSTRUMENT" was only in
    Options. All fixed: running sums plus a chart of doubling slices (`CHART_POINTS` 600),
    `TUNING_RANGE` 50 ¢, an outer-ring needle (`NEEDLE_FROM`), a Sound box on the page.
  - Metronome: start, accents, tap, drag-to-start all worked. FOUND: the Start/Stop label
    stayed "Stop" after Play stopped the pulse; a running metronome was invisible off its page;
    the page's 30 to 250 range and the stick's 40 to 208 disagreed. Fixed; the bar button now
    only opens the page (`TransportBar.metronome_clicked`), the click and count-in moved to the
    page (`MetronomePage.click_toggled`, `count_in_changed`), the bar's pendulum swings for any
    metronome. Tutorial chapter "pulse" updated.
  - Text panel: FOUND the old `PanelSash._drag_to` read sash-local positions as parent ones, so
    dragging moved the divide the wrong way (probe: +120 px drag shrank 399 to 264); the test
    passed compensated coordinates. Now `drag_to()` maps to the parent; the tab
    (`CollapseButton`) is 20 x 56, square on the wall, grip dots and chevron, click or drag;
    sash and tab hidden on the Practice page.
  - "Practice" everywhere (user's choice; memory `spell-practice`): 598 replacements by
    `scratchpad/lead/respell_practice.py` (line endings kept), `PRACTISE` -> `PRACTICE` in code,
    the screenshots and `tools/video_scripts/practise.json` renamed. The website was rebuilt;
    every page also picked up the site tool's current CSP (`media-src 'self'`). The
    screenshots themselves still show the old interface: rerun `tools/screenshots.py`.
  - The Minuet: the user wants it kept in the library, Seikilos first. Added as seed piece
    `petzold-minuet-in-g` (the eight welcome bars, MIDI from the CLI, PDF from LilyPond 2.26).
    Translated docs no longer say the Minuet opens first, nor list the old click and count-in.
  - FOUND (WP8, LilyPond, D3): every LilyPond engraving failed with LilyPond >= 2.23.12, i.e.
    every version the docs support: the adapter always passed `-dsafe`, which those versions
    reject with a fatal error ("safe mode was removed in version 2.23.12"). The tests' fake
    accepted it. Now `reported_version()` asks `lilypond --version` once per program and
    `-dsafe` is passed only before 2.23.12; the code warning no longer promises a safe mode;
    the fake answers `--version` and refuses `-dsafe` like 2.26. Proven on the installed
    LilyPond 2.26.0 (the Minuet's PDF).
  - Side effect: the window's narrowest width is now 548 px on Write and 592 px on the other
    pages (it was about 877 px with the old bottom bar).
  - Gate: full suite 1204 passed, 1 failed (the corpus test wanted over 100 events from every
    seed piece; the eight-bar Minuet has 47, now `EXCERPTS` in that test), which then passed
    with the corpus, seed, site and i18n tests; ruff, format and mypy clean.
- Remaining, in order: WP6 voice choice UI; WP8 the rest of the never-audited areas (sound
  output, import/export beyond LilyPond, CLI, packaging, docs); WP9 practice leftovers (ghost
  notes with their lengths, panel height, mic calibration and transcription designs, M8);
  WP10 real translations; screenshots and videos redone with the new interface
  (`tools/screenshots.py`, `tools/videos.py`); `\espressivo` and trill spans.
- 2026-11-22, the user's list at the end of ROADMAP.md, worked in the roadmap's "Next, in
  order", one commit per task (fe51d9a .. 6991c88):
  - Fixed: soundfont silence (a synth chosen mid-stream started at position 0; now catches up)
    and soundfonts about 15 dB quieter; practice ghosts (rings in the theme's "shadow" colour,
    held bars, none for count-in notes); the practice panel lost after opening a library item;
    the text tab's arrow direction; the Text button hidden on Practice; one metronome switched
    from the bottom bar or its page; A4 with 2 cm margins by default; words and emoji at notes
    (`^"..."`, `-\markup`) read and drawn in lanes; a dragged treble note crosses to the bass
    staff of its piano, and every dragged note shows mid-drag; ribbon captions on one line.
  - Added to Write mode: double sharp and flat, reminder (`!`) and courtesy (`?`)
    accidentals, rests of every value; Repeats (`\repeat volta`, two endings via
    `\alternative`, in every staff), segno, coda, D.C. al Fine, D.S. al Coda, Fine; the
    sustain pedal (read, drawn as Ped. and a star, played by holding notes until the pedal
    lifts, a piano's staves together; the Pedal group). Pedal glyph metrics were measured
    from the bundled Bravura.otf with QRawFont (they match the stored segno metrics to 0.01
    staff space) rather than downloaded.
  - Unexplained once: the Rachmaninoff golden display list failed in one combined run and
    passed in fourteen more (several hash seeds, alone and combined). Watch for it.
  - Gate: full suite 1247 passed; ruff, format and mypy clean.
- Remaining from that list, in order: A11 rehearsal marks and key changes at the selection
  (time changes exist; `\mark` is skipped by the reader today); A10 tempo and expression
  directions (`\tempo` is not drawn at all); A9 titles in Write mode; A16 Write ribbon design;
  G9 Options with every option; K1 Composition page; C6 tuner sessions (the user's decision);
  C5 struck tone; A5 voices one at a time; B9 constant speed without clutter; D.C./D.S. in
  playback.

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
