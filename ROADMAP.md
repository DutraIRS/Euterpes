# Roadmap

What is planned for Euterpes. An item is ticked in the change that finishes it; the
[changelog](CHANGELOG.md) records what each release contains.

## 1.0.0

- [ ] Fixes for what beta testers report.
- [ ] **Microsoft Store.**
- [ ] **Large scores.**
  - [x] An edit to a seventeen-staff score (the Rachmaninoff concerto) takes 1 s to appear, not 2 s
    or more: laying it out takes 0.5 s, not 5 s.
  - [ ] Twenty staves use about 730 MB while rendering with a large soundfont (target: 600 MB).
    The program alone, without a soundfont, holds 146 MB for the concerto.
- [ ] **Engraving, compared with LilyPond.**
  - [ ] Review the remaining pages of the large library pieces: Beethoven 2–12, Chopin 3–7, Debussy
    2–8, Rachmaninoff 2–4 and 6–8. Known: hairpins still cross notes in 7 places (down from 12;
    four of them in dense chords of the Rachmaninoff prelude), and two flags touch notes in the
    Rachmaninoff concerto.
  - [x] Beam eighth notes in 3/4 as LilyPond does.
  - [ ] Space staves from the shapes drawn, in place of the present estimate.
  - [x] Text spanners such as "poco ritard."; `check --left-out` reports whatever is left out.
  - [ ] Turns with their accidentals.
  - [x] Copyright line, footer and instrument name.
  - [x] Cadenzas (`\cadenzaOn`) kept on one line.
  - [x] Dynamics inside words.
  - [ ] Remaining collisions of words with slurs and notes, and tighter line spacing.
- [x] **Notation.**
  - [x] Common time and cut time shown as C and ¢ or as numbers.
  - [x] Playback of rit., rall. and accel.: a gradual change up to "a tempo", the next tempo mark or
    the end of the passage, followed by practice.
  - [x] Two-note tremolos drawn as one, with a tool.
- [x] **Writing.**
  - [x] Move notes in time and pitch in one drag, and move blocks.
  - [x] Pedal and trill lines as span tools.
  - [x] A second voice on a staff.
  - [x] Solo a part.
  - [x] Edit a chord symbol by double-clicking it.
  - [x] Mark notes outside an instrument's range.
- [x] **MusicXML.** The slur in bar 37 of the Chopin nocturne.
- [ ] **PDF import accuracy** (target: 95 % of notes right in pitch and length).
  - [x] Measure against eight Mutopia scores with PDF and LilyPond sources. The earlier
    written-note-value measurement was 80%; two keyboard minuets, a waltz and a song
    reached 98–100%. The current [accuracy tool](tools/accuracy/omr_accuracy.py) measures
    exact lengths, including dots and tuplets, with five training pieces and three held out.
  - [ ] Dense piano writing in several voices and unmarked tuplets, where the weakest piece
    reached 31% in the earlier measurement: Audiveris itself misses a third of its notes.
  - [x] Guitar parts read an octave too high (the small 8 under the treble clef).
  - [x] Part names split over two lines (`3 Tromboni` and `e Tuba`) are joined.
  - [x] Grace notes: all eight of the Schumann Op. 15 No. 7 are read, in the right bar and at the
    right pitch; how long a grace note is written is not counted.
  - [ ] Staccato dots read where the page has slur ends (14 to 31 in the Schumann pieces), and
    fermatas and tenutos Audiveris reads wrongly.
  - [x] Opening LilyPond files that put `\chordmode` and notes in one variable.
- [x] **Practice.** Better suggestions for what to practice next: a part that lags, rushing and dragging.
- [x] **Orchestral test pieces** for layout, transposition and playback: Rachmaninoff, Piano
  Concerto No. 2, and Beethoven, Symphony No. 5 (their openings, from the scans provided), in
  the library.
- [x] **Annotations:**
  - [x] Freehand marks placed above, below or between staves.
  - [x] Text blocks placed above, below or between staves.
  - [x] LaTeX text blocks (requires a local `pdflatex` installation to create or edit).
  - [x] Select, move, edit and delete annotations.
  - [x] Save annotations beside the score.
  - [x] Include annotations in the app's PDF, PNG, JPEG and SVG exports.

- **Android**, catching up with 0.9.0:
  - [x] The program's version, the tuner's range, and every palette symbol working.
  - [x] The Tuner and the Metronome as the desktop's, together on a Tools page.
  - [x] Adding and changing instruments, on an Instruments tab in place of the Composition page.
  - [x] The desktop's staff tools by touch: arm then apply, writing notes, choosing several.
  - [x] Moving notes by dragging them, with the Move tool.
  - [x] The Bar tools: adding, choosing, moving, duplicating, emptying and deleting bars.
  - [x] Typing lyrics and chord names on the staff.
  - [x] Editing titles on the staff.
  - [x] The rest of the instrument tools: parts, staff order, range checks, transposing.
  - [x] The Library as the desktop's: search, preview, categories and adding files.
  - [x] Options as the desktop's, for what the app can do.
  - [x] *Orpheus' Journey*, the adventure that teaches the program.
  - [ ] Publishing on Google Play: a signed bundle, Android 16 as target and 16 KB pages.
  - [x] The scroll view and the follow view, with spacing by time for a steady speed.
  - [x] Import on the Write page.
  - [ ] Import of scans and recordings.
  - [ ] The desktop's sound engine and soundfonts.
  - [x] Practice with the on-screen piano: parts, both modes, loops, results and suggestions.
  - [x] Practice with the microphone and MIDI keyboards, and the delay calibration.
  - [x] Practice's shadow, pulse, bars, effects and cursor styles.
  - [x] Recording practice runs, replaying them and exporting their sound.
  - [x] Translations.
  - [ ] LaTeX text-block annotations.
  - [x] Freehand annotations, placed above, below or between staves.
  - [x] Text-block annotations, placed above, below or between staves.
  - [x] Select, move, edit and delete annotations.
  - [x] Save annotations with scores and include them in rendered exports.
  - [x] JPEG score export.

## Later
- **More formats:** MEI, ABC, SVG import, FLAC and Ogg export.
- A metronome game
- Common method-books and exercises (Hanon, Wohlfahrt, Taffanel & Gaubert, ...) offered by the installer.
- Tutorial videos for the main workflows.
