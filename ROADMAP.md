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

**Who it is for:** a music student who **imports** a piece, **annotates** it and **practises** it: Windows first,
then Linux, then Android, with Android wanted as soon as the core path works. Every task is weighed against that path.

## How this page works

Only what is still to do, in three lists: **Now** (decided, scoped, start here), **Next** (waits for a named gate) and
**Later** (not planned). Finished work is in the [CHANGELOG](CHANGELOG.md); reasons are in the
[decision records](docs/adr/); open questions are in [DECISIONS.md](DECISIONS.md); manual checks are in
[CHECKS.md](CHECKS.md); how every page must behave is in [UX-SPEC.md](UX-SPEC.md); loose notes land in
[INBOX.md](INBOX.md). The old roadmaps are whole in [docs/archive/](docs/archive/), with
[the old-to-new ID map](docs/archive/ID-MAP.md).

**IDs are an area and a number** and never change once given: **IM** import · **ED** edit and annotate · **EN**
engraving · **PL** play and sound · **PR** practice · **SC** score text and formats · **CO** composition · **UI**
interface · **AN** Android · **LX** Linux and other platforms · **QA** quality and release · **LN** languages and docs.

**Every task has** what it is, **Done when** (a list a test or a person can tick; no vague words), and, where it
matters, **Needs** (what must be true first) and **Effort** (my estimate: *agent* = working days of the AI doing
it; *you* = hours of your hands and ears). A task is finished only when its tests pass, ruff and mypy are clean,
it has a CHANGELOG entry and its docs page says how to use it. Verification is never a task here; it is in CHECKS.md.

---

## Now

### QA1 Verification sprint
Walk [CHECKS.md](CHECKS.md) in the real window, one page per session. *Done when:* every Windows box is ticked and every
failure is a fixed bug (with a test and a CHANGELOG line) or a task on this page. *Effort:* you 8–10 h in five sessions;
agent about 1 week of fixes.

### PL1 Measure rendering on real hardware (tiers B to D)
How long it takes to turn a score into sound, on the machines students have. Method, tiers and budgets are in
[ADR 8](docs/adr/008-render-first-playback.md); **tier A (this PC) is measured: the slowest case renders 9.7× faster
than it plays**, and the benchmark is kept as `tools/bench_render.py`. *Done when:* the ADR 8 table is filled for tiers B (weak laptop), C and D (real phones) with the Light,
Standard and Best soundfonts at 100, 200 and 400 %, including time to the first 10 s of audio, peak memory and
soundfont load time; ADR 8 is confirmed or amended on the numbers. *Needs:* a weak laptop (or a one-core stand-in) and a real phone. *Effort:* agent 1
day; you 1 h to run it on the devices.

### ED1 Read and Edit
The two states, the selection model and click-to-set-the-start of [ADR 9](docs/adr/009-read-and-edit.md) §1–3. *Done when*
UI tests prove: a piece opens in Read; **no gesture in Read changes the text** (a test over clicks, drags and keys); a
click on a note or empty bar space moves the start marker and Space plays from it; **E** toggles Edit and the state is
always visible; in Edit a click selects the note, the bar or the mark; Shift extends, Tab and Shift+Tab step, Esc clears;
the status line names the selection and what Delete will do; the playback start never moves in Edit (it is placed in Read); the old Select and Write
modes are gone; `docs/writing.md` explains it. *Effort:* agent 3–4 days.

### ED2 Placing: stamp and drag-and-drop
[ADR 9](docs/adr/009-read-and-edit.md) §4. *Done when* each line is a UI test: clicking an icon arms it (icon pressed,
pointer miniature, status line); each click places one item and one Undo; it stops on the same icon, Esc, right-click
and Read; another icon changes the tool; dragging an icon shows a ghost, places once on release and disarms, Esc cancels,
and a press-release under 4 px is a click; a place that cannot take the item shows "not here" with the reason; sweeping
an armed *point* tool over notes marks each (span tools are ED16); the ghost snaps to the exact pitch and slot and **shows the stems**; with a tool
armed the arrow keys and Enter place; `docs/writing.md` says "click the icon, then the place, or drag it".
*Needs:* ED1. *Effort:* agent 4–5 days.

### IM1 OMR bake-off
What we use Audiveris for: turning a scan, PDF or photo into MusicXML (`euterpes/adapters/omr.py`). It needs Java and is
AGPL, so it cannot be bundled or run on Android. *Done when:* at least 10 real pages (print, scan, phone photo; piano and
one line; at least three of your own pieces) go through **Audiveris, oemer and homr**; each result is compared note by
note with a hand-corrected MusicXML; DECISIONS holds a table of error rate, seconds per page, install size, **licence read
from each repo's LICENSE file** (homr is AGPL-3.0 by two listings; oemer's was not confirmed) and whether it runs on
Android; one **portable** engine is chosen behind the existing `OmrEngine` port (bundled only if its licence allows;
Audiveris stays an optional extra). *Effort:* agent 3 days; you about 3 h to choose the pages and correct the references.

### QA2 One student's whole path, end to end
Import a MusicXML file and a scanned PDF; correct what the import got wrong; annotate; loop a hard passage and practise
it; record a run; export. *Done when:* a written list of every break exists and each is a fix or a task here. *Effort:*
you 2 h; agent 1 day.

---

## Next

Each waits for the gate named.

### ED3 Tool kinds, arming and the hint line
[ADR 9](docs/adr/009-read-and-edit.md) §3 (amended 2026-11-27: the selection never wins). *Done when:* the ribbon keeps the four kinds (Place, Mark, Move, Change) and **every changing tool arms** (pressed, pointer miniature) — a Mark tool clicked **with** a selection still arms and waits for the point; the duration tools arm and rewrite the clicked note's length; the Move tool shows a **grabby hand**, the armed cursor is the **hand**, and dragging a grabbed note of the selection carries the selection; armed tools stop on the same icon, **Esc**, a **right-click** or **Read**, and another tool switches; **Copy, Paste, Delete and Transpose** sit in their own group **above the ribbon**, never arm, and are greyed with "Select notes first" when nothing is selected; the hint line under the ribbon states what is armed or what the commands will do; each behaviour has a UI test; **every ribbon button is classified in the table of UX-SPEC, "The four kinds of tool"**. *Needs:* ED1.

### ED4 Bars: create, read, update, delete — under the two Bar tools
[ADR 9](docs/adr/009-read-and-edit.md) §6 (amended 2026-11-27: **two Bar tools** beside the Move hand —
"Bars, every staff" and "Bars, this staff"; the bar sequence stays shared, a this-staff operation moves
only that staff's content and **silence fills the rest**). *Done when* the core answers scoped plans
(`BarPlan.staff`) for all five operations plus the drag reorder, with tests that a this-staff operation
on a **two-staff** piece moves that staff only and silence fills; and UI tests show: arming either Bar
tool shows the **⊕** handles on the barlines and none appear without one; ⊕ on a barline inserts an
empty bar (every staff, or that staff with silence filling); the ⊕ after the last bar appends; Ins
inserts before the selected bar; an armed drag of a bar sideways reorders it to the drop position
(different lengths refuse with the reason); an armed click on a bar (or a plain click on its empty
space) selects it — tinted, status "Bar 14 of 32"; Ctrl+D duplicates; Alt+←/→ moves; Delete (the
selection command) removes it and closes the gap; *Clear bar* makes rests; the ribbon changes the time
signature, key or repeat at the selected bar; each is one Undo; the staves stay aligned and the text's
bar checks still pass. *Needs:* ED1.

### ED5 Overwrite placement rules
[ADR 9](docs/adr/009-read-and-edit.md) §5. *Done when* tests show: a placed note replaces the time it covers; the uncovered
part of a note becomes a rest; a note longer than the space left in its bar is refused with the reason in the ghost; Delete
on a note leaves a rest of the same length; Delete on a rest does nothing; marks on a deleted note go with it and Undo
restores them; the bar's length never changes; paste overwrites from the selection start and, if it does not fit, is refused with
the reason and a button *Insert N bars first*. *Needs:* ED2.

### ED6 Empty space as a ghost grid
Faint rest positions at the current snap while editing, so vertical dragging, cut, copy and paste have targets; **nothing is
written to the text until a note lands**. *Done when:* a note can be dragged vertically in empty bar space and a copied
passage can be pasted at a chosen slot, by test; the text has no added rests until then. *Needs:* ED5.

### ED7 Live preview while hovering and dragging
[ADR 9](docs/adr/009-read-and-edit.md) §4. *Done when:* the ghost snaps within one frame (16 ms) and after 150 ms the
affected line shows the result within 50 ms on tier A (PL1); if that cannot be met, only the ghost ships and ADR 9 says
why. *Needs:* ED2.

### ED8 Chord symbols above the notes
Annotation, not accompaniment. *Done when:* the Chord icon (a stamp) opens a text box above the clicked note; "Am7" and
Enter write it as text above that note in the score; Tab goes to the next note's box; Esc cancels; names follow the
note-name setting (letters or Do Re Mi); it draws in Euterpes' engraver and in the LilyPond PDF; double-click edits it;
Undo takes it back. (Real `ChordNames`, transposing and played, is in Later.) *Needs:* ED2.

### ED15 Move tool
Click the tool, then drag notes: in time and pitch, snapping to slots; Shift keeps one axis; across bars too. With the tool
at rest the pointer never moves notes (ADR 9 §3). *Done when:* a note dragged to another slot or bar is replaced there and
leaves a rest where it was; a note that does not fit is refused with the reason in the ghost; a selected block of notes moves
together keeping its spacing; the ghost shows the stems; one Undo per move; Esc cancels. *Needs:* ED2, ED5.

### ED16 Span tools: legato, hairpin, pedal, 8va, trill line
Arm the tool, then click the first and last note or drag across them: **one mark over the range** (every tool arms
first; the selection never applies a mark). Includes the **Legato button that does nothing today**. *Done when:* each tool writes one correct
mark across a swept range of 2, 5 and 12 notes, across a barline and across both staves of a piano system where it makes
sense; it draws in Euterpes' engraver and in the LilyPond PDF; Undo takes it back; Legato is greyed with the reason when it
cannot apply. *Needs:* ED2, ED3.

### ED10 Voices and instruments, one at a time
Show, play alone, edit, save, export and import each voice or instrument. *Done when:* a second voice can be written into
and one instrument of two is exported and imported back as its own part. *Needs:* PL3 (stems make it cheap).

### EN3 No overlaps on the golden list
Define the golden list (DECISIONS 7); finish what the 2026-11-26 fix did not (Clair de lune bars 9 to 20 still cluttered in
constant-speed mode; clefs, tuplet numbers). *Done when:* a test asserts no overlapping boxes on every piece of the list,
and a screenshot of each agrees.

### PL3 Render-first playback
[ADR 8](docs/adr/008-render-first-playback.md). *Done when:* a 10-minute piece plays at 140 % with the Standard soundfont
on tier A with no underrun; an edit that changes no audible event renders nothing and every audible edit changes a chunk
key (tests); the cache is bounded and has *Render everything again*; the WAV and MP3 export use the same engine; the
render runs in a worker process, parallel per staff; first audio meets the PL1 budget; ADR 5 is amended to match.
Version 1 caches per staff; chunks of about 4 bars follow. *Needs:* PL1's tier B to D numbers (the desktop gate has passed). *Effort:* agent 6–8 days.

### PL4 A sound for each instrument
*(Was C16.)* Labels in the score (`midiInstrument`), a table in Options ▸ Sound from label to soundfont presets (layered),
and the bottom bar's drop-up that rewrites the label. *Done when:* two staves labelled differently play their own sounds
(one of them two layered presets) in playback and in the WAV and MP3 export; the drop-up rewrites the label and Undo takes it
back. *Needs:* PL3.

### PL5 Follow the cursor in Pages and Scroll views
*Done when:* the playing position stays visible; scrolling by hand pauses following; one click resumes it. (Check CHECKS
G21 first; it may already exist.)

### SC3 The last marks MusicXML loses
Matters to import. *Done when:* `tests/core/exporters/test_musicxml_marks.py` asks for every mark to come back (Chopin's
slur end with no start, bar 37, corrected in the library's copy; spacing inside a markup kept).

### IM2 Correction view
The scan beside the live score so mistakes are easy to see and fix. *Done when:* an imported scan shows page and score side
by side, a click on a note highlights its place on the scan, and fixes use the Edit tools. *Needs:* IM1, ED1.

### PR1 Practice listening for the student's instruments
*Needs:* DECISIONS 1 (which instruments). *Done when:* Practice judges a real recording of each of the first two named
instruments, by test, with the latency measured and written down.

### CO3 Out of range while writing
*(Was K4.)* A note an instrument cannot play is coloured as it is placed, with the reason in the tooltip. *Done when:* a test
shows it for a violin and a flute.

### UI1 The ribbon and pages at 150 % scale
*(Was A16.)* *Done when:* every page and ribbon tab, light and dark, at 100 and 150 %, has no clipped or overlapping control
(screenshots checked). *Needs:* ED3 (the ribbon changes first).

### QA3 Release hygiene
*Done when:* the full suite passes on `main` (**it was run on 2026-11-26: see the CHANGELOG**), CI is green on Windows and
Ubuntu, coverage is 85 % overall and 90 % for `core`.
### QA4 Long sessions
Scripted sessions that chain features in one window (open, add a staff, transpose, extract a part, metronome, practice,
library, Options, close) with the state checked after each step. *Done when:* ten such sessions run in the suite.
### QA5 Audit what was never checked
The sound devices, formats beyond LilyPond, the command line, packaging, the docs. *Done when:* each has a written list of
what was tried and what broke.
### QA7 Screenshots of every page
Light and dark, by `tools/screenshots.py`, **after** ED1–ED4 settle. *Done when:* every docs page shows the current interface.

### AN1 First sideloaded alpha
An APK from `main` to 3–5 students, as it is, with the known gaps in the release note. *Done when:* three students have
used it for a week and their notes are in INBOX. *Effort:* agent 1 day; you to find the students.

### AN2 One core on Android
[ADR 11](docs/adr/011-one-core-every-platform.md). *Done when:* `dsp` (numpy) runs in the app; the ADR's table has no row
without a measurement and a golden-vector parity test; the app-size increase is written down. *Needs:* PL1's phone numbers.

### AN3 Soundfonts on Android through the shared engine
*(Was C19.)* *Done when:* a piece plays in a downloaded soundfont with the cursor exact; saving then playing starts at once;
an unsaved edit renders before playing; the metronome switches mid-play without a render; Options offers the downloads (sizes
per DECISIONS 3), any `.sf2` through Android's file picker, Use and Delete. *Needs:* PL3, AN2.

### AN4 Practice on Android
*Needs:* PR1, AN2. *Done when:* the Practice page judges a run on a phone, with a real instrument, as on the desktop.

### AN5 Import on Android
Files are already in storage: the app reads them through Android's file picker and *Open with*. *Done when:* a MusicXML and a
MIDI file open from device storage both ways; a PDF or photo is read by the engine IM1 chose (or the page says plainly that
the phone cannot, and how to scan on the desktop). *Needs:* IM1.

### AN6 Touch version of Read, Edit and placing
[ADR 9](docs/adr/009-read-and-edit.md) §4. *Done when:* on a phone and a tablet, tap arms an icon (badge), press and hold shows
the preview, lift places, dragging an icon works, and Read cannot change the score. *Needs:* ED2.

### LX1 Linux packages
Flatpak (offline, pinned sources for Flathub) and Snap; the `.deb` installed on a clean Ubuntu 24.04. *Done when:* each
installs, starts and passes `--self-test`.
### LX2 Linux desktops, the rest of the review
Fractional scaling (125–200 %), input methods, Orca, sound and MIDI on PipeWire on real hardware. *Done when:* the GNOME and
KDE rows of [PLATFORM_CHECKS.md](PLATFORM_CHECKS.md) are ticked.

---

## Later

Not planned until after the Android alpha. Each keeps its old design in the archive.

- **ED11 Tie a long note across the barline** instead of refusing it (ED5).
- **ED12 Freehand scribble**, stored as `\path` on a note (ADR 6). **ED13 Metronome mini-game.**
- **SC2 The managed block's writer** (ADR 10), when a command first needs it. **SC4 The document-format subsystem:**
  formulas, sections and tables, page furniture, macros, export with the same layout (ADR 6 and 10 say how it must be written).
- **ED14 Real chord symbols and accompaniment:** `ChordNames` read, transposed and played, with a part made from them.
- **CO1** a new score from a line-up · **CO2** concert or written pitch · **CO4** every part at once.
- **PR2** a steadier tempo for recordings · **PR3** listening beyond one voice · **PR4** Follow me.
- **AN7** the remaining Android gaps: lyrics and titles, Composition, Scroll and Follow, the automatic picture delay (MP3 is
  impossible on Android: no encoder).
- **LX3** Bluetooth MIDI (needs the WinRT MIDI interface).
- **LN1** English and Brazilian Portuguese first, then the other eight languages · **LN2** videos narrated by a local voice.
- **QA6 The first release** (what 1.0 means, the Store listing, the tag): parked by the user.
- More practice effects.
- Add to library the exercices from famous public domain method books (e.g., Czerny, Hanon, Burgmüller, Taffanel). The installer should ask which ones to include.

## Problems:

CollapseButton: my god what a terrible design, the element knows about the pages and its position on the page is inside the button class??? we just threw Clean Code in the trash bin. This is a terrible code small, all classes need to be rechecked and refactored because of this.