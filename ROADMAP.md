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

we have drowned in slop documentation which is very startup ceo-sounding and useless. down to earth now. no more bullshit, no more slop, no more running after our tails.

## v0.9.0: first beta, Windows and Linux

The line: a student opens or imports a piece, reads it, plays it, practices it, marks it up and
saves it, on Windows and Linux, without losing work. Everything here serves that path; other new
features wait for 1.0.

1. **Playback holds.** Editing for a long time, re-parsing and playing many staves stay stable; no
   dropouts, crackling or drift under load. Measure what ADR 8 still owes: the 216 MB soundfont, a
   weak laptop, memory use.
2. **Files are safe.** LilyPond, MusicXML and MIDI survive being exported and imported again; PDF,
   PNG, WAV and MP3 export checked. Exporting to MIDI, audio or a picture warns exactly what is
   lost.
3. **Listening.** Tuner and practice: pitch accuracy, latency, muting, changing the microphone.
4. **The bundled library pieces look right** next to their reference PDFs: no collisions, overlaps
   or unread marks.
5. **PDF import.**
   - An option to send it to the background, with a progress bar at the right of the status bar.
   - Faster: pages recognised in parallel, if Audiveris allows it.
   - Title, composer and instrument right (the Badinerie came out untitled and for "voice"), and an
     opus or catalogue number field in the titles.
   - PDF and recording import labelled experimental.
   - Proposed bar, on the three extracts in `scratch\` (Rachmaninoff, the Badinerie, Beethoven):
     each in under a minute, the right parts and titles, at least 95 % of the notes right.
6. **Linux.** One sitting on a real GNOME and KDE desktop through PLATFORM_CHECKS.md; ship the
   `.deb` and `.tar.gz` that CI already builds.
7. **Quick checks.** 150 % scaling; idle CPU, memory leaks, unclosed file and audio handles,
   needless repaints.
8. **Release.**
   - Freeze the on-disk formats (library folder, settings): from the beta on, a change needs a
     migration.
   - A way for testers to report bugs: an issue template, and where the log is.
   - Decide on code signing: an unsigned installer gets a SmartScreen warning.
   - A short known-issues page.
   - Screenshots, last.

## v1.0.0

- What the beta testers report.
- **Notation.** The common marks are in. Left:
  - 4/4 and 2/2 shown as C and ¢ or as numbers, both offered.
  - Hearing rit./rall. (slows to about 75 %) and accel. (speeds up to about 125 %). Proposed, not
    agreed: gradual from the word to "a tempo", a tempo mark or the end (about two bars if none is
    near), the new speed held until then; practice follows it.
  - A tremolo between two notes (`\repeat tremolo`) drawn as one, with a tool; it plays right but
    is shown written out.
  - Not wanted: a tie button (legato replaced it).
- **Writing.** Move tool: time and pitch in one drag, move a block, Shift keeps one axis. Pedal and
  trill lines as first/last-note tools. A second voice on a staff. Solo a part. Double-click a
  chord symbol to edit it. Colour the notes an instrument can't play.
- **MusicXML.** Export 8va and trill lines; the slur in bar 37 of the Chopin.
- **PDF import accuracy.** The Badinerie: tenuto marks that aren't there, fermatas and trills lost,
  grace notes wrong. Check what the other library PDFs came out as, and look over the imported
  library pieces as the bundled ones were.
- **Practice.** Check and improve the suggestions for what to practice next (practice page, left
  panel).
- **Translations and docs.** The interface in other languages; the manual, the website, the in-app
  tutorials.
- **Linux stores.** Flathub and the Snap Store; check XFCE.
- **Two orchestral pieces** for multi-staff layout, transposition and playback: Rachmaninoff, Piano
  Concerto No. 2 (at least movement I); Beethoven, Symphony No. 5 (movement I).

## After 1.0

- **Android:** the shared numpy sound engine, soundfonts, practice, file import, reading and
  editing by touch.
- **Freehand annotations and text blocks:** scribbles, and room on the page for plain text or
  LaTeX; then those blocks anchored above, below or between staves and systems.
- **More formats**, if worth it: MEI, ABC, SVG import, FLAC or Ogg export.
- Metronome mini-game; method-book exercises chosen in the installer.
- Tutorial videos: Manim animations with a text-to-speech voice, showing the main workflows.

## Dropped

- `FEATURE_FREEZE.md`: the freeze is the rule at the top of v0.9.0, and UX-SPEC.md already
  describes the behaviour.
- Contributor guides with UML diagrams: architecture.md and the ADRs are enough.
