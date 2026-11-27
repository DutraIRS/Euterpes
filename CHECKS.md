# Checks to do by hand

Everything below is built and tested but still wants a look, a listen or a click in the **real window**. It
is not work to build. Walk it one page per session (about two hours), run from source or the built program.
Tick `[x]` when checked, **even if it failed**, and write the result under it ("as before", what you saw, or
a screenshot path). A bug found becomes a fix with a test and a CHANGELOG line, or an item in
[ROADMAP.md](ROADMAP.md). What to try for each is in the CHANGELOG entry named; how it should behave is in
[UX-SPEC.md](UX-SPEC.md). Linux, GNOME and KDE are in [PLATFORM_CHECKS.md](PLATFORM_CHECKS.md). The old
numbers (`G27`, `B14`) are kept so older notes still find them.

## Session 1: Write, writing on the staff
- [ ] **A1, A3, A4** the palette, selection, transposition, marks drawn (parts of the palette once did nothing).
- [ ] **A11** D.C. and D.S. heard as written; dynamics, hairpins, lyrics entry.
- [ ] **A14** `\espressivo`, trill lines, staccato dots by the head (Chopin bars 6 to 10).
- [ ] **A19** dragging a note to another beat; **G27** a diagonal drag moves in time as well as pitch; the ghost clears on release.
- [ ] **A23** where a click on the staff puts the cursor, and its pointers (no text cursor; open hand on the metronome stick).
- [ ] **A24** sustain, sostenuto, una corda (bracket style is not built).
- [ ] **A22** nothing overlaps in Clair de lune bars 9 to 20 and a *ff* over a busy note.
- [ ] **EN1, EN2 (2026-11-26 round):** Clair de lune opening *pp* heard and drawn on both hands; tuplet bracket drawn on unbeamed/broken notes and omitted when a single unbroken beam spans the group.
- [ ] **2026-11-26 round:** one hairpin across several notes (*p* on the first and *f* on the last for *p* < *f*).
- [ ] **K1, K5** Instruments group: add an instrument, check ranges, extract a part; move, rename and remove staves (the last is never removed; Undo takes each back).
- [ ] **G27** the opening score is *The Epitaph of Seikilos*; *Start on the piece that was open last time*; arrow keys, Home, End and Alt+arrows in paged view; the symbols and emoji grid (☺) beside Text-above-a-note and Titles; the Pedal group in columns.

## Session 2: Practice
- [ ] **B4 to B7** practice switches, delay calibration, the loop's chosen bars, where it is hard.
- [ ] **G27** the note you hit grows and shakes; the held note's bar charges at the note's height; Practice page of Options in groups with an Effect colours palette.
- [ ] **B14** *Record this run* and *Recordings…*: replay with marks, shadows and effects; the mistake list; WAV, MP3, MP4 (with ffmpeg). Try a real microphone and real sound output.

## Session 3: Metronome and Tuner
- [ ] **PL2** *Space the notes by time* on the Beethoven sonata: the cursor crosses bars 13 to 16 (over the line break) at one steady speed, and a slow piece (Clair de lune) and a dense one (Rachmaninoff) stay steady too.
- [ ] **G27** the metronome is independent of the page, stopped only by a practice run's end, the Tuner or Stop; the bottom-bar pendulum also on the Metronome page; the Tempo % follows only while a piece plays; the swinging ball touches and lights its walls; the slider jumps to a click.
- [ ] **Count-in:** *Off, 1 bar, 2 bars* on the Metronome page and in the bottom bar's menu.
- [ ] **B13** the tuner dial (note wheel, needle, Listen, goal lock, sound card, dotted *Tuning evolution* chart) with a microphone and the mouse, dark and light.
- [ ] **Tuner Strike** plays the chosen *Instrument* sound (a9d0bc5), as does Long tone.

## Session 5: Import, export, packaging, docs
- [ ] **D2** scans through Audiveris (PDF, PNG, JPEG, SVG), with Audiveris installed.
- [ ] **D5** the warning before a lossy export; JPEG export; recordings imported (WAV, MP3, FLAC, Ogg); an exported file opened again.
- [ ] **D6** pianists' dynamics on spacers, grace notes' marks and repeats through MusicXML; a recorded waltz in 3/4; a LilyPond PDF keeping the score.
- [ ] **F4** the Store package's tiles; **F5** the installer's Library page; **M5** one window at a time from a file manager.
- [ ] **I1, I2** the website and the docs, read in each language.
