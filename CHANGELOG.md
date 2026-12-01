# Changelog

All notable changes to Euterpes are documented here. The format follows
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/) and the project follows
[Semantic Versioning](https://semver.org/).

## [Unreleased]

### Added

- **Android:** Practice, with the on-screen piano: your part, waiting for you or keeping tempo,
  loops that speed up, marks on the score, results and what to practice next. It also takes a
  MIDI keyboard or the microphone, measures the input delay, and has the desktop's shadow, pulse,
  length bars, effects and cursor styles. Runs can be recorded, watched and heard again, and
  exported as WAV.
- **Android:** write notes by tapping the staff, choose several notes (press and hold, or hold
  and drag a box), and delete them. The Move tool drags notes to another pitch, beat or staff, and
  the Bar tools add, move, duplicate, empty and delete bars.
- **Android:** lyrics and chord names are typed in a box under the note tapped, going note by
  note as on the desktop.
- **Android:** Options has the desktop's pages, with note names, paper and spacing, coloured
  notes, own colours, the score's theme, the text editor's choices, starting on the last piece,
  the warning before an export that loses something, and a copy of the score in exported files.
  A Black theme.
- **Android:** MP3 export, of a score and of a practice recording.
- **Android:** the piano's C labels follow the note names chosen in Options (Do5, not C5).
- **Android:** the screen stays on while music plays or practice listens.
- **Android:** the View tab's page turning sits with the three views, greyed out outside Pages.
- **Android:** Options is laid out as Tools is: its pages side by side, a swipe from one to the
  next, under a pill title that marks the page shown and switches by a tap.
- **Android:** linked words in a score (as the Seikilos epitaph's Wikipedia line) open in the
  browser when tapped; the adventure's card can be dragged by its title; the Move tool takes a
  note grabbed within a finger's width, so that a drag near it no longer scrolls the page.
- **Android:** the score shows as pages, as one long scroll or as one line that slides past
  the cursor, and notes can be spaced by time (*Constant speed*).
- **Android:** *Orpheus' Journey*, the desktop's adventure, with its story and pictures and its
  tasks worded for touch; offered at the first start and kept under *Options*.

### Changed

- **Android:** editing is the desktop's: a symbol arms and each tap applies it, instead of
  choosing a note first. The repeats arm too; only Cut, Copy, Paste, Delete and Duplicate act
  on the notes chosen.
- **Android:** the Write tab is the desktop's: the *Pitch* and *Add a note* buttons are gone
  (Move and the note values do their work), and the clipboard has the desktop's icons.
- **Android:** on a phone each ribbon tab has a row of sections (Marks: Articulations,
  Ornaments…) and shows the symbols of one at a time.
- **Android** (alpha) carries the program's version, and its tuner listens from 40 to 4300 Hz, as
  the desktop's.
- **Android:** the Metronome and the Tuner share a Tools page, switched by a swipe or its title.
- **Android:** the Composition page is gone; an Instruments tab on Write adds instruments and
  changes them.
- **Android:** the Tuner is the desktop's, with its note wheel, goal note, and the chart and summary
  of the session. The Metronome clicks with the score while it plays, and has a count-in.
- **Android:** the Library is the desktop's, with search, a preview of each piece, categories to
  make, rename, move and remove, and *Add a piece…* for LilyPond, MusicXML, MIDI and LaTeX files.

### Fixed

- **Android:** Legato and Emoji work; hairpins, octave signs and repeats with two endings take a
  first and a last note; the unfinished Scribble tile is gone.
- **Android:** instrument names are no longer cut off at the edge of a phone's page, nor wide
  symbols such as *D.S. al Coda* in the ribbon.
- **Android:** letting go of a dragged note no longer says that something went wrong.
- *Rest of the same length*, clicked on a note, now makes it a rest instead of doing nothing.

## [0.9.0] - 2026-12-01

The first public beta, for Windows and Linux.

### Added

- **Writing.** A score is a LilyPond text file, edited as text or on the staff: notes, rests,
  chords, ties, slurs, tuplets, grace notes, articulations, dynamics, fingering, pedal, lyrics,
  chord symbols, repeats and more, with undo throughout.
- **Reading and engraving.** A built-in engraver with page, scroll and follow views, and
  print-quality PDF through LilyPond when it is installed.
- **Playback.** A built-in synthesizer or a SoundFont, a sound for each instrument, rendered ahead
  of playing, with tempo from 25 to 400 per cent, loops, count-in and a metronome.
- **Practice.** With a MIDI keyboard, the on-screen keys or a microphone: wait for me or keep
  tempo, delay calibration, loops with a tempo ramp, and suggestions for what to practice next.
- **Tuner** and **metronome** pages.
- **Library** of pieces with eight to start with, and a composition page for fourteen instruments.
- **Import** of MusicXML, MIDI, LilyPond in LaTeX files, printed scores in PDF (experimental,
  through the included Audiveris) and recordings (experimental).
- **Export** to PDF, PNG, JPEG, SVG, MIDI, MusicXML, WAV, MP3 and LilyPond.
- **Command line:** `euterpes-cli` checks, converts, exports and renders scores.
- **Interface and documentation in eleven languages**, six colour themes, and *Orpheus' Journey*,
  an adventure that teaches the program.

### Known limitations

- The built-in engraver spaces and breaks lines differently from LilyPond, and leaves out some
  rarer constructs. In places, hairpins cross notes.
- Large scores use much memory while rendering, and edits to them take a few seconds to appear.
- Imported scans and recordings need checking.
