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

This page lists the work still to do. Finished work is in the [CHANGELOG](CHANGELOG.md); the
reasons behind the main choices are in the [decision records](docs/adr/). A task is finished when
its tests pass, ruff and mypy are clean, it has a CHANGELOG entry and its docs page says how to
use it. Dates are not promised.

## How to read this page

`[ ]` to do, including work begun (its notes say how far). `[~]` built and tested, but not yet
seen working in the real window: see [PLATFORM_CHECKS.md](PLATFORM_CHECKS.md) and
[docs/development.md](docs/development.md#check-in-the-real-window-not-only-in-tests). Each
task keeps the letter and number it was given, so older notes still point at it. Screenshots
the user attached are in the repository root (`image.png` and on), not committed.

The groups come in the order they are best taken up.

**Count (2026-11-25):** 22 to check by hand, 34 to do.

## 1. Check by hand

Built and tested; each still wants a look, a listen or a click in the real window. What to try
is in the CHANGELOG entry named.

- [~] **A1, A3, A4 Writing on the staff:** the palette, selections, transposition, marks drawn.
  The user found parts of the palette doing nothing (A11 since).
- [~] **A11 Every symbol a score needs:** D.C. and D.S. heard as written; dynamics, hairpins
  and lyrics entry with the user's own steps.
- [~] **A14 Engraving:** `\espressivo`, trill lines and the staccato dots by the head (Chopin
  bars 6 to 10).
- [~] **A19 Dragging a note to another beat.**
- [~] **A23 Where a click on the staff puts the cursor**, and its pointers.
- [~] **B4 to B7 Practice switches, delay calibration, the loop's chosen bars, where it is
  hard.**
- [~] **B7a Practice effects in colour, and fireworks** (2026-11-24): shiny, many-coloured
  particles; the halo and glow keep the verdict's colour; *Fireworks* rise, arc over and fall.
- [~] **C14 The pendulum beats only once let go**, the metronome already running.
- [~] **C15 Playback at 400 %.**
- [~] **D2 Scans read through Audiveris** (PDF, PNG, JPEG, SVG), with Audiveris installed.
- [~] **D5 From any format to any other** (2026-11-24): the warning before a lossy export,
  JPEG export, recordings imported (WAV, MP3, FLAC, Ogg), and an exported file opened again.
- [~] **D6 What D5 left** (2026-11-24): pianists' dynamics on spacers, grace notes' marks
  and repeats through MusicXML; a recorded waltz in 3/4; a LilyPond PDF keeping the score.
- [~] **F4 The Store package's tiles**, and **F5 the installer's Library page.**
- [~] **G20 Undo and Redo above the ribbon**, **G21 scrolling while the music plays**, **G22
  colours of one's own.**
- [~] **G24 The Black theme and the link and selection colours** (2026-11-24), on the desktop.
  Still to do: the same themes and all four colours in the Android app, on `android-port`.
- [~] **G25 Small fixes of 2026-11-24:** the idle microphone icon as bright as the speaker's, a
  round handle on the sliders, a box round the swinging ball, the tuner's *Tune* and *Played as*
  labels.
- [~] **G26 Small fixes of 2026-11-25:** the wheel over drop-down lists, the Tempo box on
  Enter, one pendulum icon on the metronome button, practice colours left on the Practice
  page, effects applied at once, the save question before a library piece, whole ribbon tabs,
  the collapse tab near the sash's foot, the title bar's menus centred.
- [~] **G27 Small fixes and features of 2026-11-25 (evening)**, from the notes below; what to
  try is in the CHANGELOG entry of each:
  - the opening score named *The Epitaph of Seikilos*, not Untitled; **Start on the piece that
    was open last time** in Options; a window with no piece at all (tested to open and walk
    every page);
  - dragging a note: a diagonal pitch drag never read as a move in time, the ghost cleared on
    release (I could not make the plain drag fail in a test, so try it);
  - the speaker lit while the program makes sound; arrow keys, Home, End and Alt+arrows in
    paged view;
  - pointers: no text cursor over the staff, an open hand on the metronome stick;
  - the metronome independent of the page (stopped only by a practice run's end, the tuner or
    Stop), its bottom-bar pendulum also on the Metronome page, the Tempo % following only while
    a piece plays, a narrower Tempo box;
  - the **swinging ball** touching its walls and lighting them; a **bouncing emoji** cursor and
    a cursor size;
  - the **Practice page of Options in groups**, with an **Effect colours** palette;
  - the **symbols and emoji grid** (☺) beside the Text-above-a-note and Titles boxes;
  - the tuner's controls in two captioned groups, *Tuning for* and *Sounds like*;
  - **Note names** in solfège (Options ▸ General): the dragged note, Transpose, the tuner, the
    range list;
  - **Colour the notes to read them** (sharps and flats, notes by name) in Options ▸ View;
  - number boxes: no wheel changes and no wheel focus, room on the left of the text; the
    library's greyed-out Open button hidden; the *Page n of m* label of fixed width; the Pedal
    group in columns, not a taller ribbon.
- [~] **A24 Sostenuto and una corda** (the bracket style is still to do, section 3).
- [~] **I1, I2 The website and the docs**, read through in each language.
- [~] **K1 Composition on the Score tab** (2026-11-24): the Composition page is gone; *Add
  instrument*, *Check ranges…* (a window beside the score) and *Extract part*.
- [~] **M5 One window at a time**, from a file manager.

## 2. Interface and languages

- [ ] **G3 Translations.** The interface is English only, though the machinery is there
  (`euterpes/i18n.py`, `tools/i18n.py`, 945 strings in `messages.json`). Every string in the ten
  languages of the docs: Arabic, German, Spanish, French, Italian, Japanese, Korean, Brazilian
  Portuguese, Russian and Simplified Chinese. *Done when* a test finds no string untranslated in
  any of them, and the window is seen in Arabic (right to left) and Japanese.
- [ ] **A16 The ribbon at 150 %.** The ribbon was redesigned (G12); look at it at 100 % and
  150 %, light and dark, with the Instruments group added, and tidy what is uneven.

## 3. Writing on the staff

- [ ] **A22 Clutter in dense music** (user, 2026-11-22, Clair de lune bars 9 to 20). Done so
  far: rests clear of other voices, stem directions read, tempo marks above high notes. Left:
  Debussy's diminuendo hairpin between the staves (bars 13 and 14) must clear the notes that
  cross into that space; the mid-bar bass clef in bar 16 overlaps the *pp*; and collision checks
  for words, dynamics and tuplet numbers in general. *Done when* a screenshot of that page shows
  no collisions and a test asserts none there.
- [ ] **A5 Voices and instruments, one at a time.** Choose the voice to write in; select, show
  or play alone, edit, save, export and import each voice or instrument on its own. *Done when*
  UI tests write into a second voice, export one instrument of a two-instrument score and import
  it back as its own part.
- [ ] **A6 Bar tools.** Select whole bars (Alt already does), then duplicate, delete and move
  them.
- [ ] **A1.a Previews and modes.** A drag picture with its hotspot, the target note lit, Select
  and Write mouse modes, the cursor placed by clicking the bare staff; de-cluttering the view.
- [ ] **A24 More pedals:** sostenuto and una corda are done (CHANGELOG, 2026-11-25), to check
  by hand. Left: the bracket style (`\set Staff.pedalSustainStyle = #'bracket`), read from the
  text and drawn as a line under the notes.
- [ ] **A20 Chord accompaniment** (user, 2026-11-22): chord symbols over the staff (C, Am7, G/B)
  and, as an option, the chords written out as a part (block, broken, an Alberti bass).
  `\chordmode` and `ChordNames` are kept in the text but neither drawn nor played. *Done when*
  chord symbols are read, drawn, played and entered from the ribbon, and a part can be made from
  them.
- [ ] **A12 A freehand scribble tool:** draw on the score with the mouse or a pen, kept as a
  `\path` markup on the nearest note so it moves with it (ADR 6). *Done when* scribbles survive
  saving, reopening and zooming.
- [ ] **A13 Formulas, sections and tables in Write mode** (needs L3): mathematics in TeX
  notation as pictures, sections and tables as markup.

## 4. Composition

The Score tab's Instruments group adds staves, checks ranges and extracts parts (K1). Proposed
next steps, to be agreed with the user:

- [ ] **K2 A new score from a line-up:** solo, piano, voice and piano, string quartet, SATB
  choir, wind quintet; each staff named, with its clef, transposition and bracket.
- [ ] **K3 Concert pitch or written pitch:** a switch that shows transposing staves as they
  sound, without changing the text.
- [ ] **K4 Out of range while writing:** a note an instrument cannot play is coloured as it is
  written, with the reason in its tooltip.
- [ ] **K5 Staves in order:** move, rename and remove an instrument's staff from the ribbon, as
  text edits.
- [ ] **K6 Every part at once:** extract all parts to a folder, as `.ly` and PDF.

## 5. Practice and sound

- [ ] **C16 A sound for each instrument: labels in the score, sounds in Options** (decided with
  the user, 2026-11-23).
  - *The label is LilyPond's own `midiInstrument`*, in a staff's or voice's `\with` or as `\set
    Staff.midiInstrument = "violin"`, read per staff and voice; without one, the staff's
    `instrumentName`, then piano. A label that is not a General MIDI name plays as a piano in
    LilyPond's own MIDI (the docs say so).
  - *Options ▸ Sound: a table from label to sound*, listing the open score's labels and every
    General MIDI name. Each label gets the built-in synthesiser or one or more presets of the
    user's soundfonts, **layered**, each at its own level. Kept in the settings, not the score.
    A General MIDI label with no row plays the playback soundfont's matching preset.
  - *The bottom bar's drop-up*, beside the metronome's, **changes the score**: with one
    instrument, choosing a sound writes its `midiInstrument` (one Undo); with several, it offers
    "All staves as…" and "Voicing options…", the table.
  *Done when* two staves labelled differently play their own sounds (one of them two layered
  presets) in playback and in WAV and MP3 export; the drop-up rewrites the label and Undo takes
  it back; UI tests cover the table and the drop-up; docs/soundfonts.md and docs/playback.md say
  how.
- [ ] **B12 Follow me (M8):** the tempo follows the player, and chords are checked by microphone.
- [ ] **B10 Listening beyond one voice:** the player plays a few notes and chords to calibrate,
  then the microphone and recordings are split into several notes at once. Today the
  microphone, WAV and MP3 are written down as one voice (D3, D5); B11 is folded in here.

## 6. The score format: LilyPond, with mathematics as pictures

Decided in `docs/adr/006-score-format.md`: the score file stays plain LilyPond, whose job is the
score's appearance. Library data (practice logs, recordings, audio) stays outside it, in the
piece's folder. Everything must work on Windows, Linux, Android and iOS.

- [ ] **L2 Page furniture Euterpes' engraver reads:** headers, footers and page numbers from
  `\paper` (`oddHeaderMarkup`, `oddFooterMarkup`), margins and indents, simple sections and
  tables as markup columns, emoji in text.
- [ ] **L3 Mathematics** in TeX notation, typeset to a picture by a typesetter bundled with
  Euterpes (pure Python, so it runs everywhere; an installed TeX may be an optional better
  route), placed with `\image` or `\epsfile`, its TeX source kept in the text.
- [ ] **L4 Macros:** music and markup functions defined in the file, read by Euterpes.
- [ ] **L5 Export** to PDF with the same layout (done for what Euterpes draws), and the `.ly`
  for LilyPond.
- [ ] **L6 Write mode for it:** see A13.

## 7. Quality

- [ ] **D7 A steadier tempo for recordings.** `guess_tempo` (core/transcription.py) picks half
  the tempo when the notes stray 10 ms from the beat: a waltz at 120 heard 10 ms late in places
  came out at 60, every note written at half its length. Real playing strays more. *Done when*
  recordings played at 60 to 180 with notes up to 40 ms off the beat are written at their own
  tempo in a test, and a real recording is seen written right.
- [ ] **D8 The last marks MusicXML loses.** Two marks of the corpus do not come back
  (`tests/core/exporters/test_musicxml_marks.py` allows them): Chopin's Nocturne has a slur end
  with no start (bar 37, lower staff), a mistake in the library's copy to correct; and spacing
  inside a markup changes (`Andante ( ♪ =132)` comes back as `Andante (♪ =132)`). *Done when*
  the test asks for every mark to come back.
- [ ] **J8 Tests of long sessions** (the user's question: does the program only work on happy
  paths?). Scripted sessions that chain features in one window: open, add a staff, transpose,
  extract a part, the metronome, a practice run, the library, Options, close, with the state
  checked after each step.
- [ ] **J3 Audit what was never checked:** the sound devices, import and export beyond LilyPond,
  the command line, packaging, the docs. The first look at LilyPond found it broken with every
  supported version, so expect more.
- [ ] **J2 Coverage** at 85 % overall and 90 % for `core`, and CI green on Windows and Ubuntu.
- [ ] **J6 The full suite on `main`.** The branches are tidied (`main` for the desktop and the
  shared core, `android-port` for the Android app); the full suite on `main` was left for later
  at the user's word.

## 8. Website, docs, screenshots and videos

- [ ] **I3 Screenshots** of every page, light and dark, by `tools/screenshots.py`. They show the
  old interface ("Practise", the old bottom bar, the round button, the Composition page). Review
  the interface first, then redo them in every language with varied themes.
- [ ] **I4 Videos:** short clips of real use, narrated by a local neural voice (Piper in
  `.venv`, its voice model downloaded) in every language; `ffmpeg` may encode them.

## 9. Other platforms and devices

The Android and iOS app (M2) and its sound (C19) are planned in `MOBILE_ROADMAP.md`, on the
`android-port` branch with the app. Android's automatic picture delay (open in C17) is there.

- [ ] **M1 Linux packages (M9).** `packaging/build-linux.sh` builds the app folder, a `.tar.gz`
  and a `.deb`, checked on Debian 13; CI builds them and the AppImage. Left: build and test the
  Flatpak (offline, pinned sources for Flathub) and the Snap, and install the `.deb` on a clean
  Ubuntu 24.04.
- [ ] **M4 Linux desktops, the rest of the review:** fractional scaling (125 to 200 %),
  keyboard layouts and input methods, Orca, and sound and MIDI on PipeWire on real hardware.
- [ ] **M3 Instruments by USB and Bluetooth** for practice, writing and composition. USB MIDI
  works through the system; Bluetooth MIDI on Windows needs the WinRT MIDI interface, which the
  current MIDI library does not reach.


more tasks
playing prelude in c sharp with bouncing ball cursor at 140% speed with the best quality soundfonts is super laggy on my machine. we need to work on efficiency and performance optimizations for high-speed playback with high-quality soundfonts. also this needs to work on regular and low-end machines. WITHOUT SACRIFICING QUALITY AND FLUIDITY. it is happening a lot if the sound lagging mid piece. maybe we can add an "pre-render sound" option. wwould this help?


- lets silence-fill every "empty" space on bars, so we can do vertical dragging. this also helps cutting, copying, and pasting sections of music accurately.

- ![alt text](image-2.png)
this is what i see mid-drag. is it hard to also see the sticks?

-![alt text](image-3.png)
i dont get the difference, as all tools seem to work in both modes

![alt text](image-4.png)
i click this, then a note, nothing happens. i click a note, click this, nothing happens either.

- clair de lune still cluttered in constant speed mode

![alt text](image-7.png)
- can we do this? try to replicate this 2 page with all its features
The lines extending from the number 3 are tuplet brackets used to denote triplets. In standard music engraving, brackets are omitted when a continuous beam already defines the boundaries of the triplet, and they are included whenever the rhythmic values within the triplet are not connected by a single, unbroken beam.

In this score, the two notations appear for the following reasons:

No bracket (plain "3"): Starting on beat 2 of measure 1, the Flute part consists entirely of groups of three eighth notes connected by a single beam. Because the beam visually unites all three notes from start to finish, a bracket is redundant.

With bracket ("┌─ 3 ─┐"): Brackets are required wherever a continuous beam does not span the entire duration of the triplet:

Flute (Measure 1, Beat 1): The triplet begins with an eighth rest followed by two beamed eighth notes. Because the beam does not extend over the rest, a bracket is necessary to show that the rest is included in the triplet grouping.

Piano Right Hand (throughout): Each triplet consists of a quarter note followed by a single eighth note. Because quarter notes do not have beams and the eighth note uses a flag rather than a connecting beam, a bracket is required to group the two notes into a single rhythmic unit.

- select bars, delete bars and duplicate bars dont work. maybe we should have three modes: view mode that allows for panning etc, bar edit mode for adding a new bar between two bars (hover in the division: a circle with a plus appears and can be clicked), bar dragging and dropping, del for delete, adding a new bar in the end etc; and note edit mode for adding, moving, and deleting individual notes, moving them across bars etc.

- a new practice effect that is not just a head throb: the whole note grows and shakes, then returns to normal (the rest of the Options groups note, image-8, is done)

![alt text](image-10.png)
ff overlapping. why is it so hard for you to prevent this? cant we treat render blocks as rectangles and calculate collisions to avoid overlaps?

clicking and dragging the metronome stick now is super laggy, but before was fluid. what changed? investigate performance regression and optimize dragging behavior.

in clair de lune, it appears that only the g clef is affected by the pp. is this how this should be, considering the intended dynamics and the layout of the score? 

![alt text](image-13.png)
i selected this bar and clicked decrescendo

articulations, ornaments, and expression subsections works ok

it's still hard for me to understand if i should click on the staff, then a thing i want to insert, or click the thing then the staff. lets make it so you click the staff to select a position, then click the thing (actually this seems like a good idea for adding articulations and other marks above notes, but isnt very intuitive for adding new notes, hmmm idont know). also allow for drag and drop (important: show symbol mid-drag. PAY ATTENTION TO THEME AND COLORS)

![alt text](image-20.png)
what this count in is not intuitive

in general, your ui presents the options in a very confusing and unintuitive way. consider grouping related options together and providing clearer labels or visual cues to indicate their purpose.

options is a mess, terribly categorized and hard to navigate, no subsections divisions, like thing were just thrown together without any logical grouping.

in practice, the dot ghosts appear as soon as the key is pressed. nice. but the duration ghosts only appear after release, so i dont get the "charging" feel. also why are they below the correct duration bar? make this very charging bar-like

when the app boots for the first time, propose to the user a few configurations he may set, and explain what they mean. this should be a pop up window guiding the initial setup. like "woud u like to set up your program or skip for now?" if yes, page 1: "should we use A B C or Do Re Mi for note names?" etc for the important settings. JUST ONCE, IN THE FIRST LAUNCH, IN THE MAIN PAGE, NO CLUTTERING THE USER WITH ADOBE LIKE ONE THOUSAND POP UPS. the intro quest should stay in its lower right corner waiting for this quietly. (hm maybe its too clutered to have both the intro and this pop up, maybe this should be the first task of the intro quest? or the last?)

i should be able to click the metronome slider bar and have the pointer jump to that position

in metronome page, the lower bar metronome and the big metronome need to swing in the same direction

the swinging ball view highlights the wall that was NOT hit? lol

in nav rail, use the correct metronome icon

i think i thought of a way we can keep text as source of truth while implementing all the features we want without abandoning .ly as default. what if we used lilypond comments to store latex commands/our custom commands? is this a terrible idea? our parser/builder/compiler/interpreter/whatever is the right name can check if a comment is a real comment or a hiding command and apply it. lilypond will still have all features it can support and we can convert to latex, jpg etc carrying to them all the features they can handle. is this a bad choice?

go over each page and subpath in the application and evaluate critically the design, accessibility, ux etc. could you understand it if you where an old music teacher with limited tech skills? then draft an anti-regression document detailing in excrutiating detail how each element should behave, how interactions should work, and what the expected outcomes are for every possible user action. this document should serve as a reference to ensure that future changes do not break the established user experience. (UML?)