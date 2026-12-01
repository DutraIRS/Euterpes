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

1. ~~**Playback holds.** Editing for a long time, re-parsing and playing many staves stay stable;
   no dropouts, crackling or drift under load. Measure what ADR 8 still owes: the 216 MB
   soundfont, a weak laptop, memory use.~~ Playback is now rendered ahead, as ADR 8 decides.
   Measured with the 216 MB soundfont on this PC (4 cores), without a sound card; the weak
   laptop is this PC held to 2 cores, not a real one.
   - 150 edits of a 4-staff score: memory (about 62 MB), cache (about 20 MB) and processes stay
     flat; 0.03 s of silence in all.
   - Beethoven at 140 %: under 0.1 s lost in 20 s; sound 0.1 s after play on a freshly opened
     piece, 1.8 s after jumping to a part not rendered yet, at once on a replay. ADR 8 asks for
     1 s: for the beta, waits under 5 s are accepted.
   - Twenty staves: sound returns 2.4 s after an edit (3.5 s on 2 cores, 4.3 s at worst); on 2
     cores it starts 1.2 s after play and then does not pause.
   - On 2 cores a nocturne starts after 0.6 s, 1.4 s after a jump.
2. ~~**Files are safe.** LilyPond, MusicXML and MIDI survive being exported and imported again;
   PDF, PNG, WAV and MP3 export checked. Exporting to MIDI, audio or a picture warns exactly what
   is lost.~~
3. ~~**Listening.** Tuner and practice: pitch accuracy, latency, muting, changing the
   microphone.~~ On generated tones, 40 to 4300 Hz within 6 cents; the tuner shows a pitch 40
   to 70 ms after it starts and practice hears a note after 70 to 110 ms, plus the sound
   card's delay. No real microphone was used.
4. **The bundled library pieces look right** next to their reference PDFs: no collisions, overlaps
   or unread marks. Known to be wrong (2026-11-30); the Chopin's other faults are listed under
   v1.0.0, our engraver against LilyPond:
   - ~~Bach: the fermatas at the end, written as `\mark` with a music glyph, are not drawn.~~
   - ~~Debussy: slurs that cross to the other staff are lost; a reminder accidental in bar 3
     may be missing.~~ ~~Voices a step apart print on top of each other (bars 5 and 7).~~
   - Rachmaninoff: ~~dynamics sit under the lower staff instead of between the staves, where
     notes fill the gap;~~ ~~voices that cross staves collide (bars 7 and 11);~~
     ~~on page 5, triplet numbers are drawn twice and run into stems; "sfff" prints as plain
     letters.~~
   - All pieces: 3/4 bars of eighths are beamed differently from LilyPond (no collision).
   - Not yet compared: Beethoven pages 2–12, Chopin 3–7, Debussy 2–8, Rachmaninoff 2–4 and 6–8.
5. **PDF import.**
   - ~~An option to send it to the background, with a progress bar at the right of the status
     bar.~~
   - ~~Faster: pages recognised in parallel, if Audiveris allows it.~~
   - ~~Title, composer and instrument right (the Badinerie came out untitled and for "voice"),
     and an opus or catalogue number field in the titles.~~
   - ~~PDF and recording import labelled experimental.~~
   - ~~Nothing to install: Audiveris 5.7.1 (AGPL, shipped as a separate program with its licence
     and a source link) and its English text data come inside Euterpes. 5.11.0 crashes on the
     Beethoven extract.~~ LilyPond stays optional (proposed). Checked in the Windows build and in
     the installed Linux `.deb`, which reads a printed score on GitHub (2026-12-01).
   - Proposed bar, on the three extracts in `scratch\` (Rachmaninoff, the Badinerie, Beethoven):
     each in under a minute (the Rachmaninoff, 7 pages, may take longer), the right parts and
     titles, at least 95 % of the notes right.
6. ~~**Linux.** Ship the `.deb` and `.tar.gz` that CI already builds. No manual checks (decided
   2026-11-30): the scripted ones in PLATFORM_CHECKS.md are what is checked, and what only a
   person can see or hear is left to the beta testers.~~ Scripted checks done on GNOME, KDE and
   XFCE. GitHub's build passes the tests and the packaged self-test, installs the `.deb`, and
   makes the `.deb`, `.tar.gz` and AppImage (2026-12-01). Publishing them is part of item 8.
7. ~~**Quick checks.** 150 % scaling; idle CPU, memory leaks, unclosed file and audio handles,
   needless repaints.~~
8. **Release.**
   - ~~Version 0.9.0, tagged `v0.9.0` (2026-12-01).~~
   - ~~Freeze the on-disk formats (library folder, settings): from the beta on, a change needs a
     migration.~~
- **Stores.** The Snap Store (the name `euterpes` is registered); the Microsoft Store once the
   release has made the MSIX. Not Flathub: the Flatpak is a bundle on the GitHub release.
   - ~~A way for testers to report bugs: an issue template, and where the log is.~~
- **Translations and docs.** ~~The interface in other languages;~~ the manual, the website,
  ~~the in-app tutorials.~~ (for now, just english and portuguese)

## v1.0.0

- What the beta testers report.
- **Playback with many staves:** twenty take about 730 MB while rendering (ADR 8 allows 600),
  and the interface stalls for up to 4 s reading each edit (11 s on a single core).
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
- **Two orchestral pieces** for multi-staff layout, transposition and playback: Rachmaninoff, Piano
  Concerto No. 2 (at least movement I); Beethoven, Symphony No. 5 (movement I).
- **Our engraver against LilyPond** (the Chopin nocturne, both exported to PDF, 2026-11-30):
  - ~~Words written through the file's own shortcuts are silently left out: "poco rall.",
    "Tempo I.", "poco rubato", "sempre pp", "dolcissimo".~~
  - "poco ritard." and its dashed line (a text spanner) are still left out. `check` says the file
    has no problems; anything left out must be said.
  - The turn in bar 2 shows only its "12121" fingering: the turn, flat and natural are missing.
  - The copyright line (the piece's licence), the footer and the instrument name "Piano" are not
    printed.
  - The cadenza (`\cadenzaOn`) is broken into three lines: bar numbers drift, the 8va sign is
    drawn again over every beam, the empty staff looks wrong.
  - Dynamics inside words ("pp", "ppp") print as plain letters.
  - Collisions: "espress. dolce" runs into a slur, "con forza" into the notes, the "54" fingering
    sits above the tempo.
  - Spacing too loose: 7 pages against 3, two bars a line, pages ending a quarter empty.

## After 1.0

- **Android:** the shared numpy sound engine, soundfonts, practice, file import, reading and
  editing by touch.
- **Freehand annotations and text blocks:** scribbles, and room on the page for plain text or
  LaTeX; then those blocks anchored above, below or between staves and systems.
- **More formats**, if worth it: MEI, ABC, SVG import, FLAC or Ogg export.
- Metronome mini-game; method-book exercises chosen in the installer.
- Tutorial videos: Manim animations with a text-to-speech voice, showing the main workflows.
