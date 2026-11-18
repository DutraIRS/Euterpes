# Changelog

All notable changes to Euterpes are documented here. The format follows
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/) and the project follows
[Semantic Versioning](https://semver.org/).

## [Unreleased]

### Added

- MusicXML export (D1): Export ▸ MusicXML and `euterpes-cli export score.ly -o score.musicxml`
  write notes, ties, chords, tuplets, grace notes, voices, piano staves, keys, clefs, metres,
  tempo, dynamics, articulations, slurs and bar lines; reading the file back gives the same
  notes.

- Export audio (C2): Export as WAV and Export as MP3 render the performance with the built-in
  synthesiser in the background, with a progress note, and write the file only where you
  chose. MP3 is mono, 192 kbit/s, 44.1 kHz, encoded by LAME through `lameenc` (LGPL, see
  THIRD_PARTY_NOTICES.md); if the encoder is missing the menu entry explains it. The command
  line writes `.mp3` with `export` and `render` too.

- Delay calibration for practice (B5): a metronome button beside the input list opens a
  short run of clicks; tap along on the on-screen keyboard, a MIDI keyboard or any key,
  and the median click-to-tap distance is measured and set as the input delay, so on-time
  judgements are fair for that input. The delay can still be set by hand in Options.

- Editing on the staff, beside the text: drag a note up or down; a palette of note values,
  rests, dots, ties, accidentals, articulations, dynamics, clefs and metres to click or drag
  onto a note; keys (arrows, letters A to G, 1 to 6, `.`, `+`, `-`, Delete); with a note value
  chosen, a click on the staff writes a note. Every edit is one step for Undo, and no other
  note changes.
- Select several notes (a rectangle, Shift or Ctrl and click, Ctrl+A) to move, delete, mark,
  copy, cut, paste, duplicate or transpose them together (Edit ▸ Transpose…, by an interval
  or to a key, for the selection or the whole score). Each is one step for Undo.
- Staves with no note in a line are left out of it (the first line shows them all), as the
  prelude by Rachmaninoff asks; clicks still find the right staff.
- Slurs, articulations, fermatas, trills and dynamics are drawn on the staff.
- The text of the score slides away to the left and back (the toolbar's first button, or
  Ctrl+T), and stays as you left it.
- The tuner sounds the note to tune to, for any note or each string of six instruments, can
  compare with that note instead of the nearest, and charts each session and past ones.
- Composition: Insert staff adds the instrument beside the others, with the key and rests.
- The adventure's card, in the manner of ZettelApp: a banner, progress dots, the task in its
  own box, and a spotlight on the control each chapter is about.
- An error window with the full traceback; reporting copies it, without your folders' names.
- Problems are underlined in the text and explained when the mouse rests on them; a sign in
  the bottom bar counts them and goes to the next.
- `euterpes-cli`, a command line for scripts: `check`, `convert`, `export` (PDF, PNG, SVG,
  MIDI, WAV, LilyPond) and `render`, with `--json` output and exit codes. It ships next to
  `Euterpes.exe`.
- `tools/screenshots.py` renders every page of the real program, light and dark.
- The uninstaller asks whether to delete your library and all of Euterpes' data (settings,
  logs, caches); it keeps everything unless you say yes. `packaging/test_installer.ps1` tests
  installing and uninstalling, keeping or deleting data, without touching your own.

### Fixed

- The reader now reads real editions: every note-name language (also chosen with
  `\include "english.ly"`), the ornaments and marks they use, `\parallelMusic`,
  `\change Staff`, and more. The six pieces the library ships read with no errors; before,
  Chopin's nocturne played a garble of its notes.
- Audio rendered for the library kept only the last 48 notes of a piece; a library made
  before is rendered again once, in the background.
- Setting up the library no longer freezes the window.
- The piano's range is A0 to C8; the minuet's title reads "für das Pianoforte".
- The installer refused to run on any computer but the one that built it (it asked for the
  build's version variable at install time); the check is now made when it is built.
- The build waits for the packaged program's self-test and reads its real exit code.
- Composition above Library in the rail, each button opening its own page.

### Added before

- Practice: choose your part (a hand or a staff), and play it on a MIDI keyboard, the on-screen
  piano (also from the computer keys) or a microphone, one voice at a time. "Wait for me" holds
  the music at each note until you play it; "Keep tempo" lets it run and marks each note right,
  early, late, wrong or missed on the score, with a summary.
- A tuner with a needle, the note and its cents, and an adjustable A4.
- A metronome page with a swinging pendulum, tempo names and tap tempo; a small pendulum swings
  in the bottom bar while the music clicks.
- Export as PDF, PNG or SVG, engraved by the program itself, or as MIDI, from an Export button.
- Import of MusicXML (also compressed), MIDI files, the LilyPond in a LaTeX document, and
  scanned pages through Audiveris when it is installed.
- Five themes (light, dark, sepia, midnight, high contrast), a navigation rail and a Donate
  button, in the manner of ZettelApp, and a lyre for the icon.
- A microphone switch and a sound switch in the bottom bar. The microphone opens only while the
  tuner or practice listens, and its sound is never stored.
- A first window to try: the LilyPond text on the left, the engraved score on the right, playback
  controls below. The score follows the text as you type, clicking a note selects its text, and
  moving the text cursor highlights its note.
- Playback with a built-in synthesiser, at 25 to 200 per cent of the written tempo, with a moving
  cursor and an optional layout at constant speed.
- A metronome that clicks with the score, a count-in of up to four bars, and a stand-alone
  metronome with tap tempo.
- Export of the playback as a MIDI file.
- A reader for the common part of LilyPond: relative and absolute pitches, chords, ties, tuplets,
  grace notes, several voices and staves, repeats, and Dutch and English note names. What it does
  not understand is kept in the text and listed as a problem.
- The project skeleton: layering rules checked by a test, ruff, mypy strict on the core, and
  pytest with a branch-coverage gate.
