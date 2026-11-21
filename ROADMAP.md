# Roadmap

> **Build command** (Windows PowerShell, from the repo root — what the releases are built with):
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

The plan, with the reasoning behind every choice, is [PLAN.md](PLAN.md). This page is the list
of work: each task says what it is and when it counts as done. A task is finished only when its
tests pass, ruff and mypy are clean, it has a CHANGELOG entry, and its docs page says how to use
it. Dates are not promised.

## Where things stand

Done and working: the LilyPond reader (it reads real editions, including the six pieces the
library ships, with no errors), the live engraver, playback with the built-in synthesiser and a
metronome, practice with a MIDI keyboard, the on-screen piano or a microphone, the tuner (with
its tone, fixed mode and session history), import of MusicXML, MIDI, LaTeX and scans through
Audiveris, export as PDF, PNG, SVG, MIDI and LilyPond, the library, the Composition tab, five
themes, the error window, the update notice and the first version of the adventure.

# IMPORTANT

Hermes tried to implement most of the things here, and most of them dont work. Re-double-triple check everything before relying on it.
Do major ui and usage testing before considering any feature reliable.
Try edge cases thoroughly.
Check for regressions after every change.
Keep an eye on performance and memory usage, especially for large scores.
Report any inconsistencies or crashes immediately.
Keep detailed notes on how to reproduce issues.

Additional tasks:
-[] the inital music should be seikilos epitaph
- [x] Uninstaller is oddly shaped, preventing clicking to delete library.
- [x] guitar-hero sparks crash (references are guitar hero and trombone champ)
- intaller should give a few options of soundfont download: none (pure tones only), lightweight fonts, normal, and the best high quality available fonts for free.
- visual effects when playing should pertain to all partiture pages: [x] done.
- [x] partiture should have a page layout mode, allowing for proper pagination and navigation between pages (pages are sheets of paper now: A3 to Tabloid, custom, sideways; PDF export prints the same paper).
- [~] infinite scroll mode: the clef, time and key signatures stay still while bars scroll horizontally towards the cursos, which stays fixed (maybe bouncing up and down according to user options).
- current cursor bouncing and jumping doesnt align with notes positions
- Write page options are terribly formatted, make it pretty like MS Word tools header.
- easy lyrics insertion
- support for multiple voices per staff
- [x] better handling of tuplets and complex rhythms
- [x] improved support for articulations and dynamics placement
- [x] better handling of slurs and ties
- [x] improved support for ornaments and grace notes
- [x] better handling of ties across system breaks
- [~] ghost notes showing what was played in practice mode should also have the elongated duration visible
- support for usb and bluetooth connection with digital instruments both to assess practice and to write and composition pages
- check the images i created, see if they match the intended layout and design. point out anything that may need adjustment or improvement.
- default theme should be system's for the app and light for the score background.
- [x] uma nota da clave de sol indo para a clave de fá não precisa de linhas adicionais
- in metronome page, allow for clicking and dragging the stick to start it
- we'll port this to linux, android and iOS. make sure we can bumdle the needed dependencies and assets for each platform.
- [~] bar selection tools: duplicate, delete, move, and select entire bars easily. also other things
- dragging, placing, selecting still arent quite there yet


## A. Writing on the staff (M4)

- [x] **A1 Point-and-click editing.** Word-processor-like editing next to the text: click a
  note to select it; drag it up or down to change its pitch; a palette of note values, rests,
  dots, ties, accidentals, articulations, dynamics, clefs, keys and time signatures whose items
  apply to the selection when clicked, or when dropped on a note; with a note value chosen, a
  click on the staff writes a note there (into a rest, or after the last note).
  *Done when* every command is a pure text edit with unit tests, a property test shows that an
  edit never changes the pitch or length of a note it did not touch, a UI test drives each
  command, and each is undone by one Undo.
- [~] A1.a: drag-and-drop preview (drag pixmap has a hotspot, target note lights up, ghost note during pitch drag); click-on-toolbar then click-on-staff applies the symbol; cursor bar is placed by clicking the bare staff; Select and Write mouse modes in the palette; staccatissimo, mordent, prallprall, turn, respiration, segno and text/emoji annotations (`-\markup`) added. Still open: freehand drawing on the staff, adaptive viewer de-cluttering.
- [x] **A2 Keyboard entry.** Arrows move the selection or the note (Ctrl for an octave),
  letters A to G add a note after the selection, digits choose the note value, `.` a dot, `+`
  and `-` accidentals, Delete makes a rest. *Done when* a 16-bar melody can be entered with
  the keyboard alone in a UI test.
- [x] **A3 Selections and transposition.** Select several notes with a rectangle or with
  Shift-click; move them up or down, delete, duplicate, copy, cut and paste them (as LilyPond
  text); transpose the selection or the whole score by an interval or to a key. *Done when*
  each works on a two-staff score in tests and the result reads back as expected.
- [x] **A4 Marks in the live view.** Slurs, ties, articulations and dynamics are drawn on the
  staff, not only kept in the text. *Done when* golden display lists show them.

## B. Practice (M5, M6)

- [x] **B1 What you played, as a shadow.** The notes you play are drawn faintly under each
  staff, at the time you played them, so early, late and wrong notes can be seen.
- [x] **B2 The current note throbs.** When the cursor reaches a note, its head grows and
  shrinks back once.
- [x] the throbbing so far is just the note head, maybe create a few other modes and allow for customization under options.
- [x] **B3 Duration bars.** A bar after each note head whose length is the note's length, as
  in a piano roll.
- [x] Allow for sparks and other visual effects to indicate note events under options.
- [x] **B4 Each switch on its own.** B1 to B3 are separate switches in the practice panel,
  remembered between sessions, in both Wait for me and Keep tempo. *Done when* each has a UI
  test with a fake clock and the drawing is checked on a screenshot.
- [x] **B5 Delay calibration.** Tap along with clicks to measure the delay of a keyboard or a
  microphone; the measured delay is subtracted. *Done when* a recorded tap sequence gives the
  expected delay in a test.
- [x] **B6 Loop.** Choose bars on the score to repeat, optionally starting slower and speeding
  up each time.
- [x] **B7 Where it is hard, and what to practise.** Practice notices patterns in what goes
  wrong across sessions: particular bars, a hand, leaps, accidentals and keys, dotted or
  syncopated rhythms, fast passages, notes on ledger lines. It suggests what to practise
  next ("the left hand of bars 9 to 12, slowly", "dotted rhythms", "scales in E flat"), with
  one click to loop those bars. Only counts are kept, on this computer. *Done when* recorded
  sessions with known weak spots give the expected suggestions in tests.
- [] microphone calibration. ask the player to play a few notes and chords, make a model to
decompose sound into notes and into partiture.
- [] transcribe audio (mic/wav/mp3) into notation (only single instrument for now).

## C. Sound

- [x] **C1 Your own soundfonts.** Options ▸ Sound adds an SF2 file from disk, lists its
  instruments, chooses one for playback and one for the tuner's tone, and removes it. A
  `SoundfontSynth` behind the existing `Synth` port plays it; the built-in synthesiser stays
  the fallback. *Done when* a small SF2 file in the tests plays the right sample for each
  pitch and velocity, and the program works fully with no soundfont.
- [x] **C2 Export audio.** Export ▸ WAV and Export ▸ MP3 render the performance with the
  built-in sound (the chosen soundfont, once C1 is done), in the background; MP3 through LAME
  (`lameenc`, LGPL).

## D. Import and export

- [x] **D1 MusicXML export.** *Done when* exporting and importing again gives back the same
  notes for the corpus.
- [x] musicxml import, pdf/png/jpg/svg ocr import/export.
- [x] **D2 Record into notation.** Play on a MIDI keyboard or into the microphone and get a
  new score, quantised as the MIDI importer does. (Triplet grids are not offered yet.)
- [x] **D3 LilyPond engraving, when installed.** Export ▸ PDF engraved by LilyPond, and a
  preview, through `adapters/lilypond.py` (M3). *Done when* tests pass against a fake
  LilyPond program and the menu item appears only when LilyPond is found.

## E. Command line (M11)

- [x] **E1 `euterpes-cli`.** Subcommands `check`, `convert` (MusicXML, MIDI, LaTeX to
  LilyPond), `export` (PDF, PNG, SVG, MIDI, MusicXML, WAV) and `render`; `--json` output; exit
  codes. *Done when* every subcommand has tests that run without a window, the packaged
  program ships `euterpes-cli.exe`, and the docs have a page for it.

## F. Installing and uninstalling

- [x] **F1 Test the installer and the uninstaller.** A script installs silently into a temp
  folder, runs `--self-test`, checks the shortcuts and the file association, uninstalls, and
  checks that nothing is left but what the user chose to keep. *Done when* it passes on this
  machine and its log is kept with the release.
- [x] **F2 The uninstaller asks about data.** It asks whether to delete the library folder
  and all data (settings, logs, caches); the default keeps them. This must be a checkbox in the uninstaller. *Done when* F1 tests both
  answers.
- [x] installer asks whether to download high-quality soundfonts. This should be a checkbox in the installer.
*Done when* the installer respects the user's choice.
- [ ] **F3 The Store package (MSIX).**

## G. Interface

- [x] **G1 Colours with a meaning.** Play is green, Donate pink, recording red, the microphone
  in the accent colour while it listens, in all five themes. *Done when* a test checks the
  contrast of each against its background in every theme.
- [x] **G2 Empty staves hidden.** Staves with nothing to play in a line are left out of it,
  as LilyPond's `\RemoveEmptyStaves` asks.
- [x] **G3 Translations.** Every string in the ten other languages. *Done when* a test finds
  no untranslated string.
- [x] tex panel has auto break line option
- [x] double click on library items to open them.
- [x] the ribbon that hides the tex panel should be a rounded rectangle poping out of the side of the window. also the vertically stacked three dots showing the panel can be expanded or retracted must be clearly visible and interactive.
- [x] tuner should also be able to play using an instrument soundfont.
- [x] easily switch between installed soundfonts.
- [x] **G5 The score can have its own theme.** The paper and ink of the score can follow the program or be set independently to any of the five themes. *Done when* the score keeps its theme when the program's changes.
- [x] **G4 The text slides away.** The LilyPond text hides to the left (toolbar, Ctrl+T, or
  the splitter) and comes back at its width; Composition sits above Library in the rail.

## H. The adventure (tutorial)

- [x] **H1 The card, as in ZettelApp.** An illustration across the top, painted progress dots,
  hint, skip and close; the text never clipped; the card keeps clear of what it points at and
  follows the theme. *Done when* screenshots at 100 % and 150 % scaling, light and dark, show
  nothing clipped.
- [x] **H2 A spotlight.** A soft pulse around the control a chapter is about.
- [ ] **H3 Illustrations.** One per chapter, prologue and finale, shipped in the program, with
  a page of prompts to draw better ones. the images are in ./euterpes/resources/quest . convert them to png, rename and check if they are correct according to what was wanted content-wise.

## I. Website, docs, screenshots and videos

- [x] **I1 The website on Rational Web,** in the manner of ZettelApp's: landing page with
  screenshots, download and privacy; docs with a sidebar and a language menu; the Rational
  Web footer; shared assets; eleven languages. Footer says "Proudly developed with RationalWeb", RationalWeb being a link to its website.
  *Done when* `tools/build_site.py` builds with
  no warnings and a test finds no broken link.
- [x] **I2 The docs.** A tutorial for the first thirty minutes with screenshots; getting
  started; writing in text and on the staff; playback and metronome; practice; tuner;
  library; composition; import and export; command line; privacy; keyboard shortcuts; FAQ;
  architecture and development. *Done when* English is complete and the overview, tutorial,
  getting started and FAQ are in every language.
- [x] **I3 Screenshots** of every page, light and dark, rendered from the real program by one
  command (`tools/screenshots.py`). First, a full ui review and double check is necessary, make sure that every element and feature behaves as expected. redo screenshots in all languages. use varied themes.
- [ ] **I4 Videos.** Short clips of real use (the cursor following the music, dragging a
  note, practice marks, the tuner), rendered from the program, with narration made by speech
  synthesis. local neural voice such as Piper in `.venv` (natural, needs a voice model downloaded). `ffmpeg` is installed and may encode the clips. redo narrations in all languages.

## J. Quality

- [ ] **J1 Engraver tests:** a higher pitch sits higher, x grows with time, no bar is wider
  than its line, constant-speed x is linear in seconds; golden display lists for five pieces.
- [ ] **J2 Coverage** at 85 % overall and 90 % for `core`, and CI green on Windows and Ubuntu.

## Need to be better described:

| Milestone | What |
|---|---|
| M8 | Follow me (adaptive tempo) and chord checking by microphone |
| M9 | Linux packages (.tar.gz, .deb, flatpak, snap) |
| M10 | Android and iOS |
| M12 | A bundled orchestral soundfont, offered by the installer (C1 comes first) |
