# Changelog

All notable changes to Euterpes are documented here. The format follows
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/) and the project follows
[Semantic Versioning](https://semver.org/).

## [Unreleased]

### Added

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
