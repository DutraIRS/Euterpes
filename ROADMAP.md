# Roadmap

What is planned for Euterpes. An item is ticked in the change that finishes it; the
[changelog](CHANGELOG.md) records what each release contains.

## 0.9.0: first beta, Windows and Linux

Goal: a student can open or import a piece, read it, play it, practice it, mark it up and save it,
on Windows and Linux, without losing work. Other new features wait for 1.0.

- [x] **Playback is stable.** Scores are rendered ahead of playing
  ([ADR 8](docs/adr/008-render-first-playback.md)) and long editing sessions use steady memory. With
  a 216 MB soundfont, sound returns within 5 s on a desktop limited to two cores.
- [x] **Files are safe.** LilyPond, MusicXML and MIDI survive export and import. PDF, PNG, WAV and
  MP3 export are checked, and exports say what a format cannot hold.
- [x] **Tuner and practice.** Pitch within 6 cents from 40 to 4300 Hz on generated tones, and a
  choice of microphone. Not yet measured with a real microphone.
- [x] **The bundled library pieces:** the faults found against their reference PDFs are fixed:
  fermatas, slurs across staves, reminder accidentals, overlapping and crossing voices, dynamics
  between staves, octave signs, hairpins, clef changes and bar numbers.
- [x] **PDF import** (experimental). Runs in the background, reads titles, parts and opus numbers,
  and needs nothing installed. On the test scores: 1 page in 24 s, 3 pages in 72 s, 7 pages in
  194 s.
- [x] **Linux.** Automated checks on GNOME, KDE and XFCE; the build tests the program, installs the
  `.deb` and makes the `.deb`, `.tar.gz` and AppImage.
- [x] **Quality checks:** 150 % scaling, idle processor use, memory, open handles, repaints.
- [ ] **Release**
  - [x] On-disk formats frozen, bug report form, translations and documentation.
  - [ ] Published downloads: Windows installer and portable zip, `.deb`, `.tar.gz`, Flatpak bundle.
  - [ ] Snap Store, beta channel. The snap installs, starts and reads printed scores; its sound is
    still being fixed.
  - [ ] Microsoft Store.

## 1.0.0

- Fixes for what beta testers report.
- **Large scores.** Twenty staves use about 730 MB while rendering (target: 600 MB), and each edit
  stalls the interface for up to 4 s on two cores.
- **Engraving, compared with LilyPond.**
  - Review the remaining pages of the large library pieces: Beethoven 2–12, Chopin 3–7, Debussy
    2–8, Rachmaninoff 2–4 and 6–8. Known: hairpins cross notes in about 15 places, most of them in
    the Beethoven, and two flags touch notes in the Rachmaninoff.
  - Beam eighth notes in 3/4 as LilyPond does.
  - Space staves from the shapes drawn, in place of the present estimate.
  - Text spanners such as "poco ritard."; `check` should report whatever is left out.
  - Turns with their accidentals.
  - Copyright line, footer and instrument name.
  - Cadenzas (`\cadenzaOn`) kept on one line.
  - Dynamics inside words.
  - Remaining collisions of words with slurs and notes, and tighter line spacing.
- **Notation.**
  - Common time and cut time shown as C and ¢ or as numbers.
  - Playback of rit., rall. and accel.: a gradual change up to "a tempo", the next tempo mark or the
    end of the passage, followed by practice.
  - Two-note tremolos drawn as one, with a tool.
- **Writing.** Move notes in time and pitch in one drag, and move blocks; pedal and trill lines as
  span tools; a second voice on a staff; solo a part; edit a chord symbol by double-clicking it;
  mark notes outside an instrument's range.
- **MusicXML.** The slur in bar 37 of the Chopin nocturne.
- **PDF import accuracy.** Measure correct notes against scores that have both a PDF and a verified
  LilyPond source (target: 95 %). Fix split part names, spurious tenutos, lost fermatas and trills,
  and grace notes.
- **Practice.** Better suggestions for what to practice next.
- **Orchestral test pieces** for layout, transposition and playback: Rachmaninoff, Piano Concerto
  No. 2, and Beethoven, Symphony No. 5 (first movements).

## Later

- **Android**, catching up with 0.9.0:
  - [x] The program's version, the tuner's range, and every palette symbol working.
  - [x] The Tuner and the Metronome as the desktop's, together on a Tools page.
  - [x] Adding and changing instruments, on an Instruments tab in place of the Composition page.
  - [x] The desktop's staff tools by touch: arm then apply, writing notes, choosing several.
  - [x] Moving notes by dragging them, with the Move tool.
  - [x] The Bar tools: adding, choosing, moving, duplicating, emptying and deleting bars.
  - [x] Typing lyrics and chord names on the staff.
  - [ ] Editing titles on the staff.
  - [ ] The rest of the instrument tools: parts, staff order, range checks, transposing.
  - [x] The Library as the desktop's: search, preview, categories and adding files.
  - [x] Options as the desktop's, for what the app can do.
  - [x] *Orpheus' Journey*, the adventure that teaches the program.
  - [ ] Publishing on Google Play: a signed bundle, Android 16 as target and 16 KB pages.
  - [ ] The scroll view: the score as one long scroll, as the desktop's.
  - [ ] The follow view: one line of music moving past the cursor, with spacing by time for a
    steady speed, as the desktop's.
  - [ ] Import on the Write page, and of scans and recordings.
  - [ ] The desktop's sound engine and soundfonts.
  - [x] Practice with the on-screen piano: parts, both modes, loops, results and suggestions.
  - [x] Practice with the microphone and MIDI keyboards, and the delay calibration.
  - [x] Practice's shadow, pulse, bars, effects and cursor styles.
  - [x] Recording practice runs, replaying them and exporting their sound.
  - [ ] Translations.
- **Annotations:** freehand marks and text blocks, placed above, below or between staves.
- **More formats:** MEI, ABC, SVG import, FLAC and Ogg export.
- A metronome game, and method-book exercises offered by the installer.
- Tutorial videos for the main workflows.
