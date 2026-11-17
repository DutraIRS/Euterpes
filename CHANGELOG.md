# Changelog

All notable changes to Euterpes are documented here. The format follows
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/) and the project follows
[Semantic Versioning](https://semver.org/).

## [Unreleased]

### Added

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
