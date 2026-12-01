# Changelog

All notable changes to Euterpes are documented here. The format follows
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/) and the project follows
[Semantic Versioning](https://semver.org/).

## [Unreleased]

### Added

- **Playback ▸ Solo** plays one staff alone.
- Double-click a chord name above a note to change it.
- Notes a staff's instrument cannot play are drawn in red on the screen.
- Drag a note across and up or down at once to move it in time and pitch; selected notes that
  follow each other move as a block.
- Tremolos between two notes (`\repeat tremolo`) are drawn as one, with a tool to make them, and sound as the two notes in turn.
- Practice suggestions also tell of a part that goes wrong far more than the others, and of a habit of playing early or late.
- Lines of words such as *poco ritard. - - -* (`\startTextSpan`) are drawn, and `euterpes-cli check --left-out` lists what the text keeps without showing.
- Cadenzas (`\cadenzaOn` to `\cadenzaOff`) are one bar, set on one line even when the music has to be packed tight.
- A dynamic written inside words (*sempre pp*) is set on the words' line, as LilyPond sets it.
- Two orchestral scores join the library: the openings of Beethoven's Fifth Symphony and Rachmaninoff's Second Piano Concerto.
- Laying out a large score is ten times faster: a seventeen-staff concerto takes half a second, so edits to big scores appear sooner.
- PDF import joins a part name printed over two staves (*3 Tromboni e Tuba*).
- **2nd** gives a bar a second voice, with a rest to click and write notes into.
- Tools that draw a pedal line or a trill line from one note to another.
- *rit.*, *rall.*, *accel.* and *stringendo* change the tempo of playback gradually; the metronome
  and practice follow.

### Fixed

- A guitar part imported from a PDF sounds at its true pitch, no longer an octave high.
- LilyPond files whose chord names are held in a variable beside the notes open again.
- LilyPond files that use `\scaleDurations` open with their notes in the right bars.
- Importing no longer fails on a tempo printed as a range, such as 63–76, or without a number.
- Hairpins keep clear of barlines and look higher up for room, so fewer of them cross notes.

### Changed

- 4/4 and 2/2 print as C and ¢, as LilyPond prints them; `\numericTimeSignature` keeps numbers.
  MusicXML keeps the choice both ways.
- Plain eighth notes are beamed together across a whole bar of 3/4 and half a bar of 4/4, as
  LilyPond beams them.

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
