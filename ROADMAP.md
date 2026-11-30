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

python tools/i18n.py extract # updates messages.json


we have drowned in slop documentation which is very startup ceo-sounding and useless. down to earth now. no more bull
shit, no more slop, no more running after our tails. fix the issues in C:\Users\quiia\Desktop\coordination\reports\eute
rpes-clean-code.md. then lets finish v1.0.0 features

- ~~the tutorial quest of moving a note above or below fails because the user is in view mode and cannot move in this mode.~~
- do we have good heuristics to suggest the user what to practice next in the practice page left panel?
- ~~there's no way to remove rehearsal marks and emojis? re-applying them on the same note should delete, like already is with other marks~~
- ~~"Repeat the selected bars" and "Repeat with two endings" dont seem to work at all~~
- ~~score -> Key seems to be selection first, we need to correct. also drag and drop~~
- ~~"Show next problem in text" should maybe show a dialog explaining what the problem is (or add lilypond comments next to the problem, whatever is easiest)~~
- ~~accidentals treat chords as one note, i should be able to say that only one note in the chord is sharp (apparently it only modifies the lowest note)~~
- ~~![alt text](image.png) chopin's nocturne is full of collisions. why are we incapable of preventing this?~~
- do we have all the cannonical marks, tools, accidents, annotations etc of music notation? do they all work, both writing them and in the playback? i think we dont have and octave (ottava 8va/8vb) tool and bow up/bow down annotations for example. let's not worry about super weird stuff like microtonality signs, but let's have all the common stuff.
  - done: ottava, bow marks, dashed hairpins, arpeggio; playback of hairpins, accents, ornaments. Left: tremolo, glissando, caesura, fingering, hearing fermatas.
- try to import C:/Users/quiia/Downloads/bach-orchestral-suite-no-2-badinerie.pdf. non-existent tenuto marks appear, there's no title, author, corpus number (lets add this option to titles), the fermatas and trilss get lost, we dont have the dashed (de)crescendos (lets make), for some reason we presumed the piece is for voice ("voice", not baritone, not soprano, "voice"). we got wrong some grace notes. check the other library's pdf and what we made of them

## 1. Codebase Remediation & UI Terminology

* **Static Analysis & Clean-Code Audit:** Resolve all defects, code smells, and architectural violations documented in `C:\Users\quiia\Desktop\coordination\reports\euterpes-clean-code.md`.
* ~~**Sound Source Nomenclature ("Built-in sound" vs. "Pure tone"):** Audit the audio synthesis backend for both options. If they share the same synthesis implementation, consolidate them into a single option; if they differ (e.g., sampled/wavetable synthesis versus a raw sine-wave oscillator), rename and document them so the distinction is self-explanatory in the UI.~~

## 2. Feature Implementation & Interaction Refinements

* **Freehand Annotations & Arbitrary Text/LaTeX Blocks:**
* *Phase 1 (Block Reservation):* Implement freehand scribble overlays and reserve fixed layout blocks on the score page for arbitrary plain-text or LaTeX-formatted paragraphs.
* *Phase 2 (Relative Positioning):* Allow text/LaTeX blocks to be anchored and positioned arbitrarily relative to individual staves and systems (above, below, or interleaved between systems).


* **Bar Manipulation Tools (`This staff` / `All staves`):** Complete the implementation of the bar-level editing tools beyond single-measure selection. Provide intuitive, discoverable workflows for inserting, deleting, duplicating, and reordering measures on either an isolated staff or across all staves simultaneously.
* **Lyrics, Chords, and Armed-Tool Cursor Feedback:**
* ~~Shift lyrics and chord symbols from a selection-first workflow to a tool-armed workflow: clicking **Lyrics** or **Chord** arms the tool and changes the score cursor to an I-beam (`IBeamCursor`), after which clicking any note opens the inline entry field at that note.~~
* ~~Support dragging and dropping the **Lyrics** or **Chord** ribbon buttons directly onto a target note.~~
* ~~Fix `Palette.miniature` so that arming the **Emoji** or **Text** mark tools displays the corresponding cursor-follower ghost preview alongside the pointer.~~


* **Instruments Management UX:** Streamline the Instruments dialog and ribbon controls so users can add new staves, bind an unassigned staff to an instrument, and reassign an existing staff's instrument (updating clef, transposition, and playback patch) in minimal steps.

## 3. Repertoire & Library Verification

* **Library Management:** Verify all library workflows end-to-end, including custom directory initialization, piece indexing, search/filtering, importing external files into the library, and opening library items as unsaved working copies.
* **Existing Library Engraving Audit:** Inspect all seeded and imported library scores against their reference PDFs to identify and fix glyph collisions, layout overlaps, and unparsed musical markings.
* **Multi-Instrument Showcase Repertoire:** Add and verify two multi-staff orchestral/concertante scores to demonstrate multi-instrument layout, transposition, and playback:
* Sergei Rachmaninoff — *Piano Concerto No. 2 in C minor, Op. 18* (at least Movement I).
* Ludwig van Beethoven — *Symphony No. 5 in C minor, Op. 67* (Movement I opening / full multi-staff exposition).



## 4. I/O Round-Trips, Audio Stability & Performance

* **Format Import, Export & Round-Trip Verification:**
* Verify bidirectional import and export across all supported symbolic, graphical, and audio formats: LilyPond (`.ly`/`.ily`), MusicXML, MIDI, PDF, PNG, JPG, WAV, and MP3 (and evaluate whether additional formats such as SVG import, MEI, ABC, or lossless FLAC/OGG should be supported).
* Confirm that exporting to formats incapable of representing specific score features (e.g., MIDI, audio, or raster images) triggers explicit, accurate loss-of-information warnings.
* Validate round-trip fidelity (export followed by re-import) across each supported format category (symbolic notation, OMR image/PDF scanning, and audio-to-score transcription).


* **Microphone Pitch Detection:** Verify real-time pitch tracking accuracy, latency, and mute/device state handling in both the **Tuner** and **Practice** modes.
* **Core Writing, Composition & Real-Time Playback:**
* Verify continuous editing, LilyPond re-parsing, and multi-staff playback stability.
* Eliminate audio dropouts, crackling, or tempo drift under high CPU load—evaluating pre-rendered PCM audio buffering against real-time synthesis during playback.


* **Resource & Performance Profiling:** Profile the application for memory leaks, unclosed file/audio device handles, redundant UI repaints, and unnecessary background CPU/RAM consumption.

## 5. Documentation, Pedagogical Media & Release Specification

* **Localization & Documentation Suite:**
* Complete all `i18n` string extractions and locale translations.
* Finalize the project website, end-user manual, and interactive in-app tutorials.
* Publish contributor and fork guides containing UML diagrams (component, class, and sequence diagrams) and module-level technical reports explaining the architecture (`core`, `adapters`, `services`, `dsp`, `ui`) for third-party developers.


* **Pedagogical Walkthrough Videos:** Produce Manim-animated tutorial videos narrated with an upbeat Hugging Face text-to-speech voice, using UI highlights, callouts, and zoom-ins to demonstrate core features and workflows for non-technical users.
* **Exhaustive Feature Specification (`FEATURE_FREEZE.md`):** Author a comprehensive, strictly factual `FEATURE_FREEZE.md` documenting every feature, UI control, state transition, keyboard shortcut, interaction path, and expected behavior across the entire application.

if we have this and you dont break anything, we have v1.0.0. we'll then port to linux, polish a few more things, make it prettier and have a solid release. next step is android. enough philosophy, enough trash docs, enough pretty talk. JUST FUCKING DO IT.

## Now

### IM1 OMR bake-off
What we use Audiveris for: turning a scan, PDF or photo into MusicXML (`euterpes/adapters/omr.py`). It needs Java and is
AGPL, so it cannot be bundled or run on Android. *Done when:* at least 10 real pages (print, scan, phone photo; piano and
one line; at least three of your own pieces) go through **Audiveris, oemer and homr**; each result is compared note by
note with a hand-corrected MusicXML; DECISIONS holds a table of error rate, seconds per page, install size, **licence read
from each repo's LICENSE file** (homr is AGPL-3.0 by two listings; oemer's was not confirmed) and whether it runs on
Android; one **portable** engine is chosen behind the existing `OmrEngine` port (bundled only if its licence allows;
Audiveris stays an optional extra). *Effort:* agent 3 days; you about 3 h to choose the pages and correct the references.

### ED3 Tool kinds, arming and the hint line
[ADR 9](docs/adr/009-read-and-edit.md) §3 (amended 2026-11-27: the selection never wins). *Done when:* the ribbon keeps the four kinds (Place, Mark, Move, Change) and **every changing tool arms** (pressed, pointer miniature) — a Mark tool clicked **with** a selection still arms and waits for the point; the duration tools arm and rewrite the clicked note's length; the Move tool shows a **grabby hand**, the armed cursor is the **hand**, and dragging a grabbed note of the selection carries the selection; armed tools stop on the same icon, **Esc**, a **right-click** or **Read**, and another tool switches; **Copy, Paste, Delete and Transpose** sit in their own group **above the ribbon**, never arm, and are greyed with "Select notes first" when nothing is selected; the hint line under the ribbon states what is armed or what the commands will do; each behaviour has a UI test; **every ribbon button is classified in the table of UX-SPEC, "The four kinds of tool"**.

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
first; the selection never applies a mark). *Done when:* each tool writes one correct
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

### SC3 The last marks MusicXML loses
Matters to import. *Done when:* `tests/core/exporters/test_musicxml_marks.py` asks for every mark to come back (Chopin's
slur end with no start, bar 37, corrected in the library's copy; spacing inside a markup kept).

### IM2 Correction view
The scan beside the live score so mistakes are easy to see and fix. *Done when:* an imported scan shows page and score side
by side, a click on a note highlights its place on the scan, and fixes use the Edit tools. *Needs:* IM1, ED1.

### PR1 Practice listening for the student's instruments
*Done when:* Practice judges a real recording of each of the first two named
instruments, by test, with the latency measured and written down.

### CO3 Out of range while writing
*(Was K4.)* A note an instrument cannot play is coloured as it is placed, with the reason in the tooltip. *Done when:* a test
shows it for a violin and a flute.

### UI1 The ribbon and pages at 150 % scale
*(Was A16.)* *Done when:* every page and ribbon tab, light and dark, at 100 and 150 %, has no clipped or overlapping control
(screenshots checked). *Needs:* ED3 (the ribbon changes first).

### QA4 Long sessions
Scripted sessions that chain features in one window (open, add a staff, transpose, extract a part, metronome, practice,
library, Options, close) with the state checked after each step. *Done when:* ten such sessions run in the suite.
### QA5 Audit what was never checked
The sound devices, formats beyond LilyPond, the command line, packaging, the docs. *Done when:* each has a written list of
what was tried and what broke.
### QA7 Screenshots of every page
Light and dark, by `tools/screenshots.py`, **after** ED1–ED4 settle. *Done when:* every docs page shows the current interface.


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
Fractional scaling (125–200 %), input methods, Orca, sound and MIDI on PipeWire on real hardware. *Done when:* the XFCE, GNOME and
KDE rows of [PLATFORM_CHECKS.md](PLATFORM_CHECKS.md) are ticked.

## Later

- **ED11 Tie a long note across the barline** instead of refusing it (ED5).
- **ED12 Freehand scribble**, stored as `\path` on a note (ADR 6). **ED13 Metronome mini-game.**
- **CO1** a new score from a line-up · **CO2** concert or written pitch · **CO4** every part at once.
- **PR2** a steadier tempo for recordings · **PR3** listening beyond one voice · **PR4** Follow me.
- **ED14 Real chord symbols and accompaniment:** `ChordNames` read, transposed and played, with a part made from them.
- **AN7** the remaining Android gaps: lyrics and titles, Composition, Scroll and Follow, the automatic picture delay (MP3 is
  impossible on Android: no encoder).
- **LX3** Bluetooth MIDI (needs the WinRT MIDI interface).
- **LN1** English and Brazilian Portuguese first, then the other eight languages · **LN2** videos narrated by AI voice.

- Add to library the exercices from famous public domain method books (e.g., Czerny, Hanon, Burgmüller, Taffanel). The installer should ask which ones to include.
- **SC2 The managed block's writer** (ADR 10), when a command first needs it. **SC4 The document-format subsystem:**
  formulas, sections and tables, page furniture, macros, export with the same layout (ADR 6 and 10 say how it must be written).