# Roadmap

> **Build command** (Windows PowerShell, from the repo root — what the releases are built with):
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

The reasoning behind the main choices is in the [decision records](docs/adr/). This page is the list
of work: each task says what it is and when it counts as done. A task is finished only when its
tests pass, ruff and mypy are clean, it has a CHANGELOG entry, and its docs page says how to use
it. Dates are not promised. How to check a feature in the real window, not only in tests, is
in [docs/development.md](docs/development.md#check-in-the-real-window-not-only-in-tests).


## How to read this page

`[✓]` done beyond doubt: driven in the real window and looked at, with tests. `[x]` done, as far as
is known: ticked before 2026-11-21 and not re-checked since, or fixed without the user's
confirmation. `[ ]` to do, including what is partly done (its notes say how far). *Checked* means
seen working in the real window (offscreen probe and screenshot) on the date given. Screenshots
the user attached are in the repository root (`image.png` to `image-4.png`), not committed.

**Count (2026-11-24):** 72 of 128 done beyond doubt (56 %), 27 more thought done (21 %), 29 to do (23 %). Done in all: 77 %.

## A. Writing on the staff (M4)

- [x] **A1 Point-and-click editing.** Word-processor-like editing next to the text: click a
  note to select it; drag it up or down to change its pitch; a palette of note values, rests,
  dots, ties, accidentals, articulations, dynamics, clefs, keys and time signatures whose items
  apply to the selection when clicked, or when dropped on a note; with a note value chosen, a
  click on the staff writes a note there (into a rest, or after the last note).
  *Done when* every command is a pure text edit with unit tests, a property test shows that an
  edit never changes the pitch or length of a note it did not touch, a UI test drives each
  command, and each is undone by one Undo. *Checked 2026-11-21:* palette glyphs, a symbol
  armed before a note is chosen, writing into rests, clicks beside a head or on a stem, chord
  notes in `\relative`. The user reports parts of the palette doing nothing: see A11.
- [ ] **A1.a Previews and modes.** Drag pixmap with a hotspot, the target note lit, a ghost
  during a pitch drag; click a tool then the staff; the cursor placed by clicking the bare
  staff; Select and Write mouse modes. Open: A8 (the whole selection seen while dragging),
  A12 (freehand), adaptive de-cluttering of the view.
- [✓] **A2 Keyboard entry.** Arrows move the selection or the note (Ctrl for an octave),
  letters A to G add a note after the selection, digits choose the note value, `.` a dot, `+`
  and `-` accidentals, Delete makes a rest. *Done when* a 16-bar melody can be entered with
  the keyboard alone in a UI test. *Checked 2026-11-21:* the arrows in music whose voices start
  and stop.
- [x] **A3 Selections and transposition.** Select several notes with a rectangle or with
  Shift-click; move them up or down, delete, duplicate, copy, cut and paste them (as LilyPond
  text); transpose the selection or the whole score by an interval or to a key. *Done when*
  each works on a two-staff score in tests and the result reads back as expected.
  (Not re-checked.)
- [x] **A4 Marks in the live view.** Slurs, ties, articulations and dynamics are drawn on the
  staff, not only kept in the text. *Done when* golden display lists show them.
- [ ] **A5 Voices and instruments, one at a time.** Several voices on a staff and several
  instruments in a score: choose the voice to write in, and select, focus (show or play one
  alone), edit, save, export and import each voice or instrument on its own. Merges "support
  for multiple voices per staff" and the user's 2026-11-22 note. *Done when* UI tests write
  into a second voice, select and export one instrument of a two-instrument score, and
  import it back as its own part.
- [ ] **A6 Bar tools.** Select whole bars, duplicate, delete and move them easily, "and other
  things". Selecting bars with Alt works; the rest is open.
- [✓] **A7 Dragging a note to the other staff.** *Done 2026-11-22* as wanted below. Pulling a treble note down adds ledger lines
  without end instead of moving it to the bass (F) staff (user, 2026-11-22). Found: a drop
  changes staff only when let go past the midpoint between the staves, and then keeps its old
  pitch; otherwise it changes the pitch on its own staff with no limit, while a fixed dot shows
  on the other staff. Wanted: as the dragged pitch reaches notes the other staff of the same
  instrument shows with fewer ledger lines (B3 and below, from treble to bass), the ghost moves
  to that staff at that pitch and the drop lands it there (`move_to_staff` given the dragged
  pitch); at most five ledger lines on the outer staves; never into another instrument's staff.
  Reopens the item "uma nota da clave de sol indo para a clave de fá não precisa de linhas
  adicionais", which was ticked but does not work. *Done when* a UI test drags a treble note
  down step by step and it lands on the bass staff at the right pitch.
- [✓] **A8 See the notes while dragging them.** *Done 2026-11-22:* a press on a note of the selection no longer cut the selection down to that note. After selecting one or more notes and starting
  to drag, the notes themselves are seen moving (every selected head, with its accidental and
  the ledger lines it needs), not one dot. *Done when* a screenshot mid-drag of a three-note
  selection shows three ghost heads at their new places.
- [✓] **A9 Title, subtitle and composer.** Change them in Write mode (on the page or from the
  ribbon), not only in the text; set the room between the title, the subtitle and the composer
  in Options, next to the margins; the page view and the PDF follow. *Done when* tests edit
  each by the interface and show each gap following its setting. *2026-11-22:* the room
  under the title and above the composer is in Options (Space between title and subtitle,
  Space above the composer), larger by default, followed by the page view and the PDF.
  *Done 2026-11-22:* the Score tab's Titles button, or a double-click on the titles, opens a
  dialog; the fields are written into the `\header` as one Undo step (a picture over the
  composer's name stays).
- [✓] **A10 Directions for speed and character.** Tempo markings (Allegro, Andante, ♩ = 120,
  rit., accel., a tempo) and expression texts (dolce, espressivo, cantabile, con fuoco,
  maestoso, agitato), from the ribbon with presets and free text, written as LilyPond
  (`\tempo "Allegro" 4 = 120`, `^\markup \italic "dolce"`), drawn in the live view and kept in
  exports. *Done when* each is a pure text edit with tests, drawn (golden display lists), and
  survives MusicXML export and import. *Done 2026-11-22: the Score tab's Tempo group (a dialog for word
  and number; rit., accel., a tempo) and the Marks tab's Expression group; tempo marks drawn
  over the top staff; words at notes and tempo words go out to MusicXML and come back.*
- [x] **A11 Every symbol a score needs, working in Write mode.** Reported on 2026-11-22:
  - not working: text and emoji annotations (A1.a claimed them), lyrics entry (Ctrl+L, the
    Lyrics button), dynamics (forte, piano, crescendo and decrescendo hairpins). *2026-11-22:*
    text and emoji fixed (written but never read, so never drawn; now read and drawn, words
    kept from colliding). Dynamics, hairpins and lyrics entry worked in a real-window probe
    (click a note in Write mode, then the tool): the user's exact steps are needed;
  - missing: ~~double sharp and double flat; a natural on a note that is already natural (a
    reminder accidental, LilyPond's `!` and `?`); rests of every value, easy to find ("where
    are the silence symbols?")~~ *done 2026-11-22: the Accidentals and Rests groups*; ~~repeat signs (coda, segno, ritornello, D.C. and D.S.); volta
    brackets (1., 2., 3.)~~ *done 2026-11-22: the Repeats group of the Score tab; repeats and
    endings play as written; D.C. and D.S. are drawn, not yet followed by playback*; ~~rehearsal marks; key and time signature changes at the selection~~ *done 2026-11-23: Score ▸ Repeats ▸ the boxed letter writes the next rehearsal mark (A, B, ... AA) as `\box \bold` markup, now drawn framed; Score ▸ Key sets a key from the bar of the selection (seven common keys and Another key… for all thirty), its signature cancelling only what the new key drops (a natural was drawn for every old sharp, kept or not); time changes were already there*. *Done 2026-11-23:* D.C. and D.S. play as written (the return without repeats, to *Fine*, or from the first coda sign to the second); a key or time change goes to every staff (it went to the selected staff only), a transposing staff getting its written key. Tested; D.C. and D.S. not yet heard in the window.
  *Done when* a UI test applies each from the ribbon, each is undone by one Undo, and each is
  drawn and played as written.
- [ ] **A12 A freehand scribble tool** in Write mode: draw on the score with the mouse or a pen,
  kept in the score as a LilyPond `\path` markup on the nearest note, so it moves with it
  (ADR 6). *Done when* scribbles survive saving, reopening and zooming.
- [ ] **A13 Formulas, sections and tables in Write mode.** Mathematics in TeX notation in
  annotations and between the music, as pictures (ADR 6, L3); sections and tables as markup.
  Depends on L.
- [x] **A14 Engraving.** Ticked before 2026-11-21: tuplets and complex rhythms (nested
  tuplets fixed), articulation and dynamics placement, slurs and ties, ornaments and grace
  notes, ties across system breaks. *Checked 2026-11-21:* ornaments, bowings, mutes, mid-bar
  clef changes, grace notes and their beams. Open: `\espressivo` and trill spans are not drawn;
  staccato dots of some low notes in beamed chords sit oddly (Chopin bar 7, left hand).
  *2026-11-24:* `\espressivo` is drawn, as LilyPond does, a little crescendo and diminuendo
  (`<>`) in the head-side stack of marks; tested. Trill spans too: "tr" over the note of
  `\startTrillSpan` and a wave to the note of `\stopTrillSpan`, going on across a line break
  without a second "tr" (Chopin bar 7 checked in an offscreen render). And the Chopin dots: every
  head-side mark was pushed outside the staff, so a dot on a low stem-down note floated over the
  top line; now staccato, staccatissimo, tenuto and portato sit by the head, inside the staff in
  a space (as LilyPond sets them), accents still outside. Checked in an offscreen render of bars
  6 to 10; tested; the Chopin and Rachmaninoff golden hashes regenerated on purpose.
  *Done 2026-11-24* as far as this item lists; not yet looked at by hand (PLATFORM_CHECKS 1.6).
- [✓] **A15 Lyrics in the score.** `\addlyrics`, `\lyricsto` and `\lyricmode` are read, sung on
  the right notes and engraved under the staff. *Checked 2026-11-21.* Entry by the interface is
  reported broken: see A11.
- [✓] **A21 A piano score's first line showed four staves** (user, 2026-11-22: "the first
  row has doubled clefs"), two of them empty, in the Rachmaninoff Prelude. Its spare
  staves ask to be hidden even on the first line (`\with { \override
  VerticalAxisGroup.remove-first = ##t }`); that is read now. *Fixed 2026-11-22.*
- [ ] **A22 Clair de lune is heavily cluttered** (user, 2026-11-22, a screenshot of bars
  9 to 20 in page mode): the duplet numbers ("2") and their brackets sit on notes, slurs
  and each other; "Tempo rubato" is drawn through the top of the notes of bar 16; the
  bass clef change in bar 16 overlaps the *pp*; long slurs cross stems and beams; the
  chords of bars 16 to 18 are crammed. *Done when* a screenshot of that page shows no
  collisions, and a test asserts that tuplet numbers, words and dynamics do not overlap
  note heads, stems or each other there.
  *2026-11-23, part one:* rests of one voice now move clear of the notes and stems another
  voice sounds on the staff (rest collisions 16 to 0 here, 19 to 2 in the Rachmaninoff).
  *Part two:* `\stemUp`, `\stemDown` and `\stemNeutral` are read and point the stems
  (they were ignored, so every voice of `\parallelMusic` guessed its stems from the pitch, and
  rests and duplet numbers were placed against the wrong side); tempo marks rise above high
  notes; a metronome mark made transparent or omitted, or `tempoHideNote`, is honoured (the
  Chopin, the Beethoven and the Rachmaninoff printed theirs twice). Still open: the long
  lines in bars 13 and 14 are not slurs but Debussy's diminuendo hairpin between the staves;
  it should keep clear of the notes that cross into that space. And the mid-bar clef against
  the *pp*. do other clutter prevention measures in general engraving.
- [ ] **A16 The Write ribbon's design.** "That's some design" (`image-3.png`): small icons and
  labels squeezed into a few groups, most of the width empty, sizes uneven. Redesign it in the
  manner of Word: big buttons for the main tools, small ones in tidy rows, readable captions,
  groups that use the width, and the A11 tools where a musician looks for them. *Done when*
  screenshots at 100 % and 150 % in light and dark look orderly and every tool is reachable.
- [✓] **A18 Pan the score with the middle mouse button** (user, 2026-11-22): press the wheel
  and drag to move the view in any direction. *Done when* a UI test pans both ways. *Done
  2026-11-22.*
- [x] **A19 Dragging a note to another beat** (user, 2026-11-22: "it's so hard to drag
  horizontally"; on 2026-11-23 the user chose moving a note to another beat, not scrolling).
  Notes move only up and down today. Wanted: drag a note (or the selection) sideways and it
  lands on the beat it is dropped on, the music around it kept in time (what it leaves becomes
  a rest; what it lands on is replaced), as a pure text edit with one Undo. *Done when* a UI
  test drags a note one beat right and one beat left and the bar still adds up.
  *Done 2026-11-24:* a drag mostly sideways (twice as far across as up or down, and at least
  1.5 spaces) moves the note or chord onto the note or rest of its voice under the drop, of the
  same length; its old place becomes a rest (`move_in_time` in `note_edits.py`, settled like
  every edit so `\relative` octaves around it hold). Other lengths are refused with a reason.
  Core tests (right, left onto a rest, a chord, refusals) and a window test that drags one beat
  right, one left, and undoes once. Not yet tried by hand (PLATFORM_CHECKS 1.6).
- [x] **A23 Where a click on the staff puts the cursor** (user, 2026-11-23: "it's not clear
  when clicking somewhere in the staff will bring the cursor there"). Decide and show it: which
  clicks move the playback cursor (bare staff, between notes, in Select or Write mode) and which
  select or write a note; a hover hint (the pointer, or a faint cursor line where it would go),
  and the docs saying so. *Done when* the rule is one sentence in the docs, the pointer shows it,
  and a UI test clicks each kind of place.
  *Done 2026-11-24:* the rule (docs/writing.md, *Where Play starts*): stopped or paused, a click
  on a note, or on the bare staff when it does not write, moves the playback cursor there and
  Play starts from it. Found: a bare-staff click drew the cursor but never moved the player, so
  the next tick put it back, which is why it seemed random. The pointer is an I-beam where a
  click moves the cursor, a cross where it writes, the arrow on a note. Window tests click the
  bare staff, a note and the staff while playing, and check each pointer; the first fails
  without the fix. Not yet seen by hand (PLATFORM_CHECKS 1.6).
- [ ] **A20 Chord accompaniment** (user, 2026-11-22): chord symbols over the staff (C, Am7,
  G/B) and, as an option, the chords written out as a part (block chords, broken chords,
  an Alberti bass). Not there today: `\chordmode` and `ChordNames` are kept in the text but
  neither drawn nor played. *Done when* chord symbols are read, drawn, played and entered
  from the ribbon, and a realised part can be generated from them.
- [✓] **A17 Pedal markings.** Insert and display pedal markings in the score, with correct placement and duration. *Done when* pedal markings are correctly engraved and visible in both the score and playback. *Done 2026-11-22:* the Pedal group of the Score tab writes
  `\sustainOn`, `\sustainOff` and a change; drawn as Ped. and a star under the dynamics;
  played by holding notes until the pedal lifts, both staves of a piano together. Open: the
  bracket style (`\set Staff.pedalSustainStyle = #'bracket`), sostenuto and una corda.

## B. Practice (M5, M6)

- [✓] **B1 What you played, as a shadow.** The notes you play are drawn on the staff at the
  pitch and time you played them, so early, late and wrong notes can be seen. *Fixed
  2026-11-22:* each is a blue ring around its place (a right note shows around the written
  head) with a bar as long as the key was held; count-in notes leave none; checked on a Wait for
  me screenshot. Microphone notes have no release, so they show no bar. The user saw no ghosts
  because: a note played right leaves its ghost
  exactly under the written head, hidden by it; only wrong, early or late notes can show; in
  constant speed the ghosts bunch at the start (`image-2.png`). Merges "ghost notes should also
  have the elongated duration visible". *Done when* every played note leaves a visible ghost
  (a right one too), with a bar as long as the key was held, on every page and in follow mode,
  with keyboard, MIDI and microphone input, seen on screenshots.
- [✓] **B2 The current note throbs**, and other modes in Options. *Checked 2026-11-21.*
- [✓] **B3 Duration bars**, as in a piano roll, coloured by how each note was played.
  *Checked 2026-11-23* in the window: the minuet's right hand played on the on-screen keys in
  Keep tempo (some notes 50 to 60 ms early or late), every note with its bar, coloured, and
  the card counting 14 right, none wrong; in Wait for me the run waited for each note.
- [x] **B4 Each switch on its own**, remembered, in both Wait for me and Keep tempo.
- [x] **B5 Delay calibration** by tapping along with clicks. (Not re-checked in the window;
  its UI tests pass, 2026-11-23.)
- [x] **B6 Loop**, optionally starting slower and speeding up each pass. (Not re-checked in
  the window; its UI tests pass, 2026-11-23.) *Reopened 2026-11-23* (user: "the repeat chosen
  bars button near play and stop intrigues me, I can't discover how it decides which are the
  selected bars"): find out and make it plain. The bars to loop must be choosable in a way one
  can see (select notes or bars, or drag over the bar numbers), drawn on the score while looping,
  and the button's tooltip and the docs must say how. *Done when* a UI test chooses bars the way
  the tooltip says and hears only them, and a screenshot shows the chosen bars marked.
  *Done 2026-11-24:* it used the Practice panel's *From bar* and *to* (bars 1 to 4 at first),
  set there or by Alt and a drag, and nothing said so. Now the Loop button, switched on with
  notes selected, repeats their bars; otherwise the bars chosen before. The tooltip and the
  docs (Practicing ▸ Loop, Playback) say both, the bars are shaded, and Play starts at the
  loop when it would start outside it (it played from bar 1 to the loop first). A window test
  selects notes in bars 2 and 3, presses Loop and hears only their pitches, a player test starts
  at the loop; an offscreen screenshot shows bars 2 and 3 shaded. Not yet tried by hand
  (PLATFORM_CHECKS 1.6).
- [x] **B7 Where it is hard, and what to practice**, from counts kept on this computer.
  (Not re-checked.)
- [✓] **B7a Effects, as in Guitar Hero and Trombone Champ.** Halo, glow, sparks, stars and
  hearts burst from each note you hit (green in time, amber early or late), large enough to
  see, on every page; follow mode centres its one line like a game's track. *Checked
  2026-11-21.* The sparks crash was fixed before.
- [x] **B8 The practice panel disappears after opening a library piece** (user, 2026-11-22:
  the score and the piano show, the panel does not). An offscreen probe of the same steps (open
  a library piece, go to Practice) showed the panel at 290 px, so the user's exact steps are
  needed (window size, Pages mode, a dragged divider). The title also reads "*Untitled": a
  library piece opens as an unsaved copy by design, but it should carry the piece's name and
  not be marked changed. *Done when* a UI test of the user's steps finds the panel shown and
  the title right. *Fixed 2026-11-22:* reproduced after a dragged divide or the text hidden and
  shown on Write (the splitter kept 0 for the hidden panel); the panel gets its width back on
  the Practice page, and a library piece opens named after itself and unchanged.
- [✓] **B9 Constant speed without clutter.** Spacing by time must not crush notes, lyrics and
  marks together or collapse the interface (`image-2.png`: the first bar's notes, ghosts and
  ornament piled up). *Done when* screenshots of the Seikilos and the Beethoven in constant
  speed show nothing overlapping. *2026-11-23, user:* it "still generally crunches everything
  together and clutters", the Beethoven sonata as evidence; as agreed before, the spacing should
  **expand** where notes are dense (each second wide enough for its busiest bar), not squeeze
  dense bars into the width of sparse ones.
  *Done 2026-11-24:* each bar asks for the speed at which its neighbouring columns (heads,
  accidentals, flags, dots, syllables, grace notes) keep 0.4 staff spaces apart and its bar
  line clears the heads either side; a line takes its busiest bar's speed, and lines are cut
  by it (`core/engraving/planning.py`). Collisions in constant speed went from 852 to none in
  the Beethoven, 11 to none in the Seikilos (Chopin, Rachmaninoff, Debussy likewise, but for a
  lone cadenza bar denser than any line, which is squeezed to stay on the page). The cost:
  more lines (the Beethoven 68, against 35 engraved). Tests in
  `tests/core/engraving/test_planning.py`; checked in the real window with the box ticked,
  screenshots of both pieces from start to bar 104.
- [ ] **B10 Microphone calibration.** Ask the player to play a few notes and chords and build a
  model that splits the sound into notes, and into a score.
- [ ] **B11 Transcribe audio** (microphone, WAV, MP3) into notation, one instrument for now.
- [ ] **B12 Follow me (M8).** Adaptive tempo, and chords checked by microphone.
- [✓] **B13 The cursor style does nothing** (user, 2026-11-22). Options offers a bar, a dot, a
  bouncing ball or an emoji for the cursor, and the chosen one does not show. A lead: the
  style is given to the score view only when practice starts (`practice_controller.py`), not
  for ordinary playback nor when Options changes it. *Done when* a UI test chooses each style
  in Options, plays, and a screenshot shows that cursor, in playback and in practice. *Done
  2026-11-22:* the lead was right; the style is now given to the view at start-up and the
  moment Options changes it, and the four styles were seen while the score plays.
- [✓] **B14 Restart practice** (user, 2026-11-22): there is no way to start a practice run
  again from the beginning (or from the loop's start). *Done when* a visible Restart in the
  practice panel (and a shortcut) puts the cursor back, clears the shadows and the counts of
  the run, and a UI test restarts mid-piece. *Done 2026-11-22:* Restart beside Stop, and
  *Playback ▸ Restart practice* (Ctrl+R); the abandoned run is not counted.

## C. Sound: playback, metronome and tuner

- [✓] **C1 Your own soundfonts** in Options ▸ Sound, switched between from a list; the built-in
  synthesiser stays the fallback. *Checked 2026-11-23* with a real General MIDI font (TimGM6mb,
  136 presets) through the Sound page: added, the violin chosen from the list and heard in the
  export, the built-in sound chosen again and the export identical to the built-in one. Fixed: a
  new font played whichever preset its file lists first (a flute here); now the piano of a
  General MIDI font, and the lists are in bank and program order.
- [✓] **C2 Export audio** as WAV and MP3, with the chosen sound. *Checked 2026-11-23* through the
  window's export: the minuet as a 14.9 s WAV (44.1 kHz, 16-bit) and a 192 kbit/s MP3 of the same
  length, with the built-in sound and with a soundfont's.
- [✓] **C3 One metronome, switched from the bottom bar.** On 2026-11-21 the bar's metronome was
  made a mere way to the Metronome page, which was a misreading: the bar must turn the
  metronome on and off, and it is the same metronome as the page's, so turning it off anywhere
  turns it off everywhere. As it stands the Write page has no way to stop the click with the
  score. Sketch: one switch; while the score plays it clicks with the score (its tempo, metre
  and count-in), otherwise it ticks at the page's tempo; the bar's button is a split button
  (a click switches it, the arrow opens the page and the count-in); the page's Start and Stop
  show the same state; it is off at every start; the recorder's and the calibration's own
  clicks are left alone. *Done when* UI tests switch it from the bar and from the page and see
  both follow, with the score playing and not. *Done 2026-11-22* as sketched.
- [x] **C4 No sound with the installer's standard soundfont.** The user installed the standard
  soundfont, opened a library piece, pressed Play: silence. *Fixed 2026-11-22:* a soundfont
  chosen while the program runs (as the old installer forced, through Options) counted samples
  from zero while notes are timed from the stream's start, so every note came as late as the
  program had been open; it now catches up with the stream. Soundfonts were also some 15 dB
  softer than the built-in sound; now level with it. A test chooses a soundfont ten seconds
  into the stream and hears the next note at once.
- [✓] **C5 The tuner's tone.** A piano, a plucked string or a bell does not hold its sound: it
  strikes and dies away. Add a button that strikes the note once (atomic), beside the held
  tone, and offer only sustaining sounds for the held tone. The string set ("Guitar") and the
  tone's sound ("Tubular Bells") are separate choices that can contradict each other
  (`image-1.png`): tie them, so choosing an instrument offers its sound. *Done when* each
  instrument's tone is its own and a struck note plays on demand. *Done 2026-11-23:* a
  Strike button sounds the note once and lets it die away (the pure tone fades over 2.5 s; a
  soundfont instrument by its own envelope), in the chosen instrument's General MIDI sound when
  the soundfont has it; the held tone's list offers only sounds that hold (General MIDI's organs,
  bowed strings, winds and pads, every preset of other fonts); choosing the violin, viola or cello
  chooses its sound for the held tone. *Checked* with TimGM6mb: the guitar's A2 struck at 110 Hz
  and dying away, the violin's sound following the instrument.
- [✓] **C6 The tuner's session history: remove** (the user decided on 2026-11-22). Take out
  the summaries, the chart of past sessions and their stored data, and the docs that
  describe them. *Done when* no session history is kept, shown or documented. Was: *keep,
  change or remove.* *Done 2026-11-22:* the chart of past sessions, Clear history and the
  stored summaries are gone (a history left by an older version is deleted when the tuner
  opens); the live chart and summary while listening stay, in memory only. The user asked twice what it
  is for. As built, a "session" is whatever happens between Listen and Stop listening, and the
  summary is the share of readings within 5 cents and the drift; tuning a guitar mostly
  measures the time spent turning pegs. Proposal: replace it with per-note tendencies in an
  intonation practice mode (which notes you play sharp or flat, over weeks), or remove it.
  Decide with the user.
- [✓] **C7 Tuner, in depth (M13).** The reference tone in every mode, fixed mode, A4 from 400 to
  480 Hz, strings of six instruments, the tone's sound chosen on the page, a chart and summary
  of the whole session, a needle that does not cross the note's name. *Checked 2026-11-21.*
- [✓] **C8 The Metronome page.** Tap tempo, beats per bar, accents, the stick dragged to start
  it and to set the tempo, 30 to 250 a minute. *Checked 2026-11-21.*

- [✓] **C9 The pendulum starts from where it is let go** (user, 2026-11-22): pulled and
  released, it always starts from the right; it should swing from where it was released,
  towards the centre. *Done when* a test releases it on the left and it moves right. *Done
  2026-11-22.*
- [✓] **C10 A click on the swinging pendulum stops it** (user, 2026-11-22). *Done when* a
  UI test clicks it and the metronome (one switch, C3) is off everywhere. *Done 2026-11-22: a
  click stops it; a press that moves still takes hold of the stick.*
- [✓] **C11 More ways to see the beat on the Metronome page** (user, 2026-11-22): besides the
  pendulum, a bar that fills up with the bar's beats as vertical marks, a ball going left and
  right, a slice growing into a full circle over the bar. Chosen on the page and remembered.
  *Done when* each draws in step with the clicks and a UI test switches between them. *Done 2026-11-23:* the
  page's View chooses the pendulum, a bar of beats, a swinging ball or a circle, remembered; each
  draws the same swing as the pendulum, and UI tests switch between them and follow a bar of
  clicks through each. *Checked* in screenshots, light and dark.
- [✓] **C12 Play starts with the piece, no count-in** (user, 2026-11-22: "when i play a
  piece, the app first gives the metronome 2 bars before starting"). The count-in
  default is already 0 bars, so find where 2 bars come from (a stored setting, the
  metronome's arrow menu, or the metronome being on) and make Play begin at once. *Done
  when* a UI test presses Play with the metronome on and off and the first note sounds at
  the start. *Done 2026-11-22:* the user's stored count-in was 3 bars (set from the arrow
  menu or the Metronome page; the user had not noticed what it meant). The default stays 0:
  the music starts at once; a count-in plays only when one is chosen, and its tooltip says
  so.
- [✓] **C13 The metronome and practice** (user, 2026-11-22): with the metronome running,
  open Clair de lune, go to Practice and start: the piece played on without the player,
  even in Wait for me; on Stop the metronome started again at its old beat. Practice must
  wait in Wait for me whatever the metronome does, and Stop stops the metronome too.
  *Done when* a UI test does exactly those steps and the score waits, then all is silent. *Done
  2026-11-22:* Wait for me did wait when started from the panel (Clair de lune included); the
  bottom bar's Play on the Practice page only played the score. Now it starts a run; Stop
  ends the run and the metronome, and the end of a run stops the metronome.
- [x] **C14 The pendulum beats only once let go** (user, 2026-11-22): pulling the stick
  and holding it already starts the clicks; they should start on release, at the tempo
  it was dragged to. *Done when* a test holds the stick and hears nothing, then releases
  it and hears the clicks. *Done 2026-11-22.* *Reopened 2026-11-23:* the user still hears it
  start beating while held, before the release. The test passes, so it does not do what the user
  does: drive the real mouse path (press, drag, hold still, release) and listen to the click
  generator, not only the switch.
  *Done 2026-11-24:* the test only took hold of a still stick. Taking hold of a *swinging*
  one (the user's case: the metronome running, then dragged) left the pulse running, restarted
  at every tempo passed. Now the hold stops the pulse (the metronome stays on) and the release
  starts it again. A test presses the swinging stick, drags, holds still for two seconds of
  ticks hearing no click, lets go and hears the clicks; it fails without the fix. Not yet
  heard in the window (PLATFORM_CHECKS 1.6).
- [x] **C15 Playback tempo above 200 %** (user, 2026-11-23: "why can't it be more than
  200 %?"). Find why the bottom bar's tempo stops at 200 % and raise it (to 400 %, or as far as
  the scheduler keeps notes in time). *Done when* a test plays at the new top speed with every
  note on time.
  *Done 2026-11-24:* only the spin box stopped it; the scheduler's look-ahead is in clock time
  and gives each cue its exact time, so 400 % is safe. A scheduler test plays a scale at 400 %
  with every note at a quarter of its written time; a window test sets the box to 400 %. Not yet
  heard in the window (PLATFORM_CHECKS 1.6).
- [ ] **C16 A sound for each instrument: labels in the score, sounds in Options** (decided with
  the user, 2026-11-23).
  - *The label is LilyPond's own `midiInstrument`*, in a staff's or voice's `\with` or as
    `\set Staff.midiInstrument = "violin"`: read per staff and voice. A staff without one falls
    back to its `instrumentName`, then to piano. Any text may be a label; one that is not a General
    MIDI name plays as a piano in LilyPond's own MIDI (say so in the docs).
  - *Options ▸ Sound: a table from label to sound*, listing the open score's labels and every
    General MIDI name. Each label gets the built-in synthesiser or one or more presets from any of
    the user's soundfonts, **layered** (played together, each with its own level). Kept in the
    settings, not the score: the score names "violin", this computer decides what a violin sounds
    like. A General MIDI label with no row plays the matching preset of the playback soundfont.
  - *The bottom bar's drop-up*, beside the metronome's, **changes the score**: with one
    instrument, choosing a sound writes its `midiInstrument` in the text (one Undo); with several,
    it offers only "All staves as…" and a link, "Voicing options…", to the table.
  *Done when* two staves labelled differently play their own mapped sounds (one of them two
  layered presets) in playback and in WAV and MP3 export; the drop-up rewrites the label in the
  text and Undo takes it back; UI tests cover the table and the drop-up; docs/soundfonts.md and
  docs/playback.md say how.
- [✓] **C17 The picture waits for the sound** (user, 2026-11-24: "it always seems that the audio
  is behind the cursor/metronome… the click plays when [the stick is] already midway to the other
  side"; an option on the desktop and on Android, "special attention to alternative metronome
  animations"). Why: the clock everything follows counts the sound handed to the sound card, which
  plays it after its own output delay, so the picture ran early by that much. Now *Options ▸ Sound
  ▸ Picture behind the sound* holds back what is seen (the cursor, the bar's place and time, the
  bar's small pendulum, the Metronome page's pendulum and every other view of the beat: bar of
  beats, swinging ball, circle) while the timing of notes and the judging of played notes stay on
  the clock. Desktop: *Automatic* by default, as long as the sound card reports (PortAudio's
  output latency), or 0 to 500 ms, applied at once so it can be set by ear while the music plays.
  Android: 0 to 500 ms in steps of 10 on the Options page, with a button that starts the metronome
  to set it by ear; Android's Metronome page also gained the desktop's three other views of the
  beat, all following the delay. *Done 2026-11-24:* player tests (the cursor, the music's pendulum
  and the stand-alone one late by the delay, never before playing began), the adapter's latency,
  a window test (Automatic until chosen, a value applied at once); on Android checked on the
  emulator with each view. Open: an automatic value on Android, which reports no output delay
  through its public interface (`AudioTrack.getTimestamp` could time the metronome's own clicks).
- [✓] **C18 Soundfonts downloaded, used and deleted from Options** (user, 2026-11-24:
  "soundfont download/deletion and management in options"; downloads allowed for the presets the
  installer offers, and "if the user has downloaded a soundfont online and wants to use it, are we
  going to stop him?" no: any `.sf2` stays welcome). *Options ▸ Sound ▸ Free soundfonts to
  download*: Light, Standard and Best, each with Download (progress, Cancel; streamed to disk,
  SHA-256 checked, used at once), Use (switching keeps the others) and Delete (asks first; the
  built-in sound takes over if it was playing); the installed list shows sizes; *Open the
  soundfonts folder*. The addresses live in `euterpes/__init__.py` (`SOUNDFONT_DOWNLOADS`), the
  download in `euterpes/adapters/downloads.py`; PRIVACY.md and docs/privacy.md list the request.
  *Done 2026-11-24:* adapter tests (hash, cancel, failure, nothing left behind), window tests
  (download, use, switch, delete, refusal, failure), and a real download of Light checked and
  opened. Android: in the mobile roadmap (C19).

## D. Import and export

- [✓] **D1 MusicXML export.** *Done when* exporting and importing again gives back the same
  notes for the corpus. *Checked 2026-11-23* in the window: the Seikilos, the Petzold and the
  Chopin (1241 notes) exported and imported back with every note at its time.
- [x] **D2 MusicXML import, and PDF, PNG, JPG and SVG scans read through Audiveris.**
  *MusicXML checked 2026-11-23* with files written by other programs (music21's corpus: two Bach
  chorales, Beethoven's quartet op. 18 no. 1 and a Clara Schumann trio movement, 6,800 notes): every
  note and grace note arrives, every bar check holds, and the quartet opens right in the window.
  Fixed: a note whose `<duration>` disagrees with its type (a dotted sixteenth lasting two
  sixteenths) put its staff out of step for the rest of the piece. Scans not re-checked: Audiveris
  is not installed on the machine that checked this.
- [✓] **D3 Record into notation** from a MIDI keyboard or the microphone, quantised as the MIDI
  importer does; triplet grids are not offered yet. *Checked 2026-11-23* in the window with the
  recording window's keys, played up to 40 ms off the beat: every note on its beat. Fixed: a
  note let go a little early came out a value short with a rest. No MIDI keyboard is attached
  here and the microphone was not opened; both feed the same recorder (tests, and J3).
- [✓] **D4 LilyPond engraving, when installed:** Export ▸ PDF engraved by LilyPond, and a
  preview. *Fixed 2026-11-21:* it failed with every LilyPond from 2.23.12 on, which dropped the
  safe mode Euterpes asked for. *Checked* with LilyPond 2.26.
- [ ] **D5 Absolute conversibility between any two formats** import/export round trips with all possible combinations of pdf, png, jpg, svg, MusicXML, MIDI, .ly, .mp3, .wav. When a format cannot handle part of the information, the round trip should still preserve everything it can.
Warn the user when conversion would lead to loss of information.

## E. Command line (M11)

- [✓] **E1 `euterpes-cli`.** `check`, `convert`, `export`, `render`, `--json` output and exit
  codes. *Checked 2026-11-21:* `export` to MIDI, and to PDF through LilyPond 2.26.
  *Checked again 2026-11-23* with the built `euterpes-cli.exe`: every command, every export
  suffix, LilyPond's PDF, PNG and SVG (no file paths in them), WAV and MP3, `--json`, exit
  codes 0, 1 and 2. Fixed: a misspelt command (`ogus`) passed `check`; it is a warning now
  in a file that includes no other.
- [✓] **E2 The rest of the window's work from the command line** (user, 2026-11-23: "do we
  have cli commands for everything that's reasonably doable via cli?"). `info`, `transpose`
  (`--to` a key or by an `--interval`), `part` (list the staves, or cut one out as its own
  score) and `library` (`list`, `add`, `move`, `render-audio`, on the program's library or
  `--root`). Practice, the tuner, the metronome and recording stay in the window: they are
  live. *Done 2026-11-23:* each tried on the seed pieces and a scratch library, with tests.

## F. Installing and uninstalling

- [✓] **F1 Test the installer and the uninstaller** with `packaging\test_installer.ps1`.
  *Done 2026-11-23:* the script builds and tests a probe installer under another name, so it
  never touches the real install or settings (it compares them before and after); it passed
  keeping data and deleting it, silently and through the uninstaller's windows, with a build
  of that day.
- [✓] **F2 The uninstaller asks about data** with a checkbox; the default keeps it. Its oddly
  shaped window, which hid the box, was fixed. *Checked 2026-11-23:* the form opens with the
  box clear and its text whole (picture kept by the test); OK as it opens keeps the library,
  the settings and the logs; ticked, it deletes them.
- [✓] **F3 Soundfonts from the installer.** None, Light (TimGM6mb, 6 MB), Standard (GeneralUser
  GS 2.0.3, 32 MB, the default) and Best (MuseScore General, 216 MB): pinned addresses,
  SHA-256 checked, a progress page, the preference written where the program reads it.
  *Checked 2026-11-21* with a probe install. See C4 for the silence reported since.
- [x] **F4 The Store package (MSIX).** *Next (user, 2026-11-23):* the user installed the
  MSIX Packaging Tool. Add an MSIX step to `packaging/build.ps1` (from the PyInstaller folder:
  an `AppxManifest.xml` with the identity, logos from `tools/lyre.svg`, the `.ly` file
  association; packed by `MakeAppx`, signed for local testing with a self-signed certificate,
  since the Store re-signs), build it and hand it to the user to install and test locally. Note:
  an MSIX installs to a read-only folder and virtualises `%LOCALAPPDATA%`, so check settings,
  library, soundfonts and logs land where the program reads them. *Done when* the MSIX installs
  on this machine, starts with its icons, passes `--self-test`, opens a `.ly` file and
  uninstalls cleanly.
  *Done 2026-11-24:* `packaging/make_msix.ps1` fixed and finished (the identity had no
  publisher, the certificate the wrong usage, the mapping listed folders, the logos were one
  256-pixel picture): a `-Publisher`, logos at each size from `tools/lyre.svg`, a resources
  index, a `euterpes` alias, `-Sign` with a self-signed certificate. Windows will not install an
  unsigned package that starts a program, and trusts a self-signed one only on the local
  machine, so `packaging/test_msix.ps1` trusts it with a UAC prompt, installs, checks the logos
  and the Start menu, runs `--self-test` through the alias, opens the Seikilos `.ly` (its name in
  the window's title), uninstalls, checks the files and private copies are gone, and takes the
  trust back. Passed on this machine. The tiles not yet looked at by eye; the Store upload
  needs the publisher from Partner Center.
- [x] **F5 Choose the library folder in the installer** (user, 2026-11-23): the question of
  where the library lives belongs to the installer (a page beside the soundfont page, Documents
  by default), not the program's first start. The installer writes the choice where the program
  reads it; the first-start dialog stays only for the portable zip and Linux, where no installer
  asks. *Done when* `packaging\test_installer.ps1` chooses a folder and the installed program
  opens its library there without asking. (PLATFORM_CHECKS 1.4 checks the first-start dialog's
  Browse, which then only the zip uses.)
  *Done 2026-11-24:* a *Library* page after the *Sound* page (Inno's folder page, the folder
  chosen before or *Documents\Euterpes\Library*), `/LIBRARY=` for silent installs; a new
  folder is made and written to `library/path` with `library/seed`, which the program reads at
  its first start to fill the library without the dialog (once); a folder chosen before is left
  alone, so a reinstall adds nothing. `test_installer.ps1` installs with `/LIBRARY=`, checks both
  settings and the folder, and deletes it with `-DeleteData` (both runs passed on this machine,
  with a fresh PyInstaller build); a window test fills an installer-chosen library without the
  dialog, once. The page itself not yet seen by eye.

## G. Interface

- [✓] **G1 Colours with a meaning** in all five themes, with a contrast test. *Checked
  2026-11-23:* the window in each theme, and back to light from each.
- [✓] **G2 Empty staves hidden**, as `\RemoveEmptyStaves` asks. *Fixed 2026-11-23:* every
  score hid its empty staves after the first line, asked or not (an added instrument vanished
  from the second line); now only `\RemoveEmptyStaves` (from the second line) and
  `\RemoveAllEmptyStaves` (the first too), in `\layout` or a staff's `\with`, hide them.
  Seen in the window with an empty Violin staff kept on every line.
- [ ] **G3 Translations.** Ticked before although no interface catalogue existed (see
 ): the interface is English only. Every string in the ten other languages.
  *Done when* a test finds no untranslated string.
- [✓] **G4 The text slides away** to the left and comes back at its width. *Fixed 2026-11-23:*
  text hidden before it was ever dragged came back at the stored 380 px, not its own width;
  the width is kept on hiding. A test hides and shows it.
- [✓] **G5 The score has its own theme**, apart from the program's. *Checked 2026-11-23:* a
  midnight score in a light program, and the light score under all five program themes.
- [✓] **G6a The text tab.** A rounded tab pops out of the divide halfway down, with grip dots
  and an arrow: click to hide or show the text, drag to resize. *Checked 2026-11-21.*
- [✓] **G6 The tab's arrow faces the wrong way at start** (`image.png`). *Fixed 2026-11-22:*
  the cause below was the one; the tab is told the text's state when it is restored. Likely cause: when the
  program starts with the text hidden the toggle's state does not change, so no signal reaches
  the tab and it keeps the arrow it was built with. *Done when* the arrow points where the text
  will move from the first frame, in tests starting with the text shown and hidden.
- [✓] **G7 A4 paper and 2 cm margins by default.** *Done 2026-11-22.* The margins are already 20 mm on all four
  sides, in the page view and the PDF; the paper's default is "fit the window" and must become
  A4. A paper already chosen is kept. *Done when* a fresh start shows A4 sheets with 2 cm
  margins and the PDF matches.
- [✓] **G8 Open in a layout that fits the screen.** Qt reports each screen's free area and
  scale: open maximised, or at a size that fits that area, remember the last size and place,
  and choose the score's zoom so a sheet fits. *Done when* a test with a small and a large
  screen opens fitted. *Done 2026-11-22: maximised on a screen smaller than 1360 by
  860, the comfortable size centred on a larger one, the last size and place after that; the
  zoom fits a sheet to the view until it is zoomed by hand.*
- [✓] **G9 Options has every option.** Themes (now only in View ▸ Theme), the score's theme and
  every other preference belong in Options too. *Done when* a test finds each setting of
  `settings.py` shown in Options. *Done 2026-11-23:* a fourth page, Score view (the score's
  theme, paper, spacing, scroll, pages or follow, constant speed); the language, the library,
  every practice switch, the loop's pace, the count-in, both mutes and A4 added; the window
  follows on closing. A test fails for any setting neither in Options nor named, with its
  reason, as kept by the page that uses it. The custom paper's labels no longer show while
  hidden. [docs/options.md](docs/options.md) is new.
- [✓] **G10 The View tab's Text button on the Practice page.** *Done 2026-11-22:* hidden there. It shows and hides the LilyPond
  text, which cannot show while practising, so there it does nothing (`image-2.png`): hide it
  on that page.
- [✓] **G11 The score view.** Pages of real paper (A3 to Tabloid, custom, sideways) with the PDF
  on the same paper; follow mode with the signs held at the left; a bouncing cursor landing on
  each note; effects on every page. *Checked 2026-11-21.*
- [✓] **G12 The Write page's ribbon** of tabs and captioned groups (its design: A16); the text
  panel can break long lines; a double click opens a library item; the program follows the
  system's theme and the score is light by default. *Checked 2026-11-23:* a fresh start
  follows the system with a light score; the ribbon and the auto-break box in every theme;
  double-click opening a piece is tested with N1.
- [✓] **G13 The first score is the Song of Seikilos**, with its Greek words and their
  transliteration; Petzold's Minuet is in the library. *Checked 2026-11-23* (G16, N1).

- [✓] **G14 Room in the bottom bar** (user, 2026-11-22, `image-4.png`): the play buttons sit
  against the left edge and the Metronome button against its menu arrow; give the bar
  padding and centre its controls vertically. *Done when* a screenshot shows even margins. *Done 2026-11-22: 12 px at both ends; the
  metronome's arrow is its own part with a divider; the text panel's "Auto-break lines"
  box padded and centred in its strip.*
- [✓] **G15 Undo and Redo greyed out when there is nothing to undo or redo** (user,
  2026-11-22), on the ribbon and in the Edit menu. *Done when* a UI test sees them follow
  the editor's history. *Done 2026-11-22.*
- [✓] **G16 The Seikilos page** (user, 2026-11-22): ~~the title is not "Seikilos song" (use
  "The Epitaph of Seikilos")~~ *done; the user's drawing of Seikilos stands over the
  composer's name (`\image` in the composer's markup); the summary, the distich and the
  link are `\markup` paragraphs after the music, drawn under it; one page (checked by a PDF
  export)*; under the score, the summary of the Wikipedia article with
  the distich and a link to the article, to show what text under a score can do; all of it
  on one page. Mind the licence: write our own summary rather than copy the article.
- [✓] **G17 The icon with a gradient, as Rational Web's** (user, 2026-11-22): the idea of
  the Rational Web owl's tile, not its green: Euterpes' lilac as a diagonal gradient from
  `#b19bd6` (top left) to `#6f539e` (bottom right), a white shine fading out over its top
  half (white at 18 % opacity to 0), the lyre in white on it. In `tools/make_icon.py`, the
  installer, the website's favicon and the window. *Done when* the icon files are rebuilt
  and shown in a screenshot of the window, the installer and the site. *Done 2026-11-22:*
  `tools/lyre.svg` and every icon made from it (`icon.ico` for the window, the executable
  and the installer; `icon-256.png`; the site's SVG, favicon and preview). The interface's
  and the site's purple accent are unchanged. (A green version was made first by mistake.)
- [✓] **G18 The pointer over a link** (user, 2026-11-22): over the Wikipedia link under
  the Seikilos music the mouse pointer stays an arrow; it should become a pointing hand,
  as links do. *Done when* a UI test moves the mouse over the link and sees the hand, and
  off it the arrow again. *Done 2026-11-22.*
- [✓] **G19 PDF export** ./euterpes\resources\library_seed\seikilos-epitaph\seikilos-epitaph.pdf
  the spaces between paragraphs disappeared, even though they are present in the app view.
  *Done 2026-11-23:* LilyPond sets paragraphs close by default; Euterpes spaced them on its
  own. Now Euterpes reads `\paper`'s `markup-markup-spacing` (LilyPond's close spacing when it
  is not set), and the Seikilos score asks for room and centres its verses in `\fill-line`.
  The PDF is engraved again; LilyPond's page and Euterpes' were compared side by side. Found
  on the way: LilyPond exports failed for any score with a picture beside it, and the command
  line's own PDF, PNG and SVG drew boxes for words on Windows; both fixed.
- [x] **G20 Undo and Redo above the ribbon** (user, 2026-11-23: "they are very needed"). Take
  them out of the Write tab's History group into a quick-access strip above the ribbon, as in
  Word, always there whatever tab or page is open, still greyed out with nothing to undo (G15).
  *Done when* a UI test finds them on every ribbon tab and they follow the history.
  *Done 2026-11-24:* they sit as icons in the quick-tools strip at the right of the tabs, after
  New, Open and Save (Word's own quick-access set), shown on every tab and on the Practice
  page; the History group is gone. A window test visits every tab and the Practice page and
  sees them follow the history. Not yet looked at in the window (PLATFORM_CHECKS 1.6).
- [x] **G21 Scroll while the music plays** (user, 2026-11-23: "we cannot scroll while music is
  playing"). The view follows the cursor and fights the wheel. Let the wheel, the scroll bars and
  middle-click panning (A18) move the view while playing; follow the cursor again once it leaves
  the view or after a few seconds untouched (or on a "follow" button). *Done when* a UI test
  scrolls during playback and the view stays where it was put, then follows again.
  *Done 2026-11-24:* a hand scroll (the scroll bars' own actions, which the wheel goes
  through, the middle-button pan and the page turns) holds the following for four seconds
  after the last move, or until the cursor is in sight again. Window tests scroll by the bar
  and by the wheel while playing, and the view stays, then follows. No "follow" button: it was
  not needed with the hold. Not yet tried by hand (PLATFORM_CHECKS 1.6).
- [x] **G22 Theme customisation, as in ZettelApp** (user, 2026-11-23). Study how ZettelApp lets
  the user customise its theme (`C:\Users\quiia\Desktop\ZettelApp`) and do the same here, on top
  of the five themes, the program's and the score's (G1, G5), with the contrast test still
  passing. *Done when* a custom theme is made, kept and applied in a UI test, and docs/options.md
  says how.
  *Done 2026-11-24:* as ZettelApp does it, colours of one's own over the theme: Options ▸
  General ▸ *Accent colour* and *Text colour* (a swatch opening the colour picker, and *Use the
  theme's colour*), kept in settings (`ui/colour/accent`, `ui/colour/text`) and put over any of
  the five themes; the hover, the pale tint, black or white on the accent and the greys of the
  text are worked out from them. The built-in themes are unchanged, so the contrast test still
  passes; a test checks the text on any chosen accent reads at 4.5:1. A window test makes a
  colour in Options, sees it applied and kept across a theme switch and a new dialog, and
  resets it. Not yet tried by hand (PLATFORM_CHECKS 1.6).
- [✓] **G23 One top row on Windows, as GitHub Desktop's** (user, 2026-11-23, `image.png` against
  `image-1.png`): Windows drew its own title bar (in the user's red accent colour) over the menus.
  Now the lyre, the menus, the score's name (muted, centred) and the minimise, maximise and close
  buttons share one row in the theme's colours. The window still snaps, resizes from every edge,
  keeps its shadow and rounded corners, and maximises on a double click (Windows is told where
  the caption and edges are). Linux keeps the desktop's own title bar. *Done 2026-11-23:* checked
  on the real Windows platform (Windows' own hit tests, maximised to the screen's free area),
  with tests.
- [ ] **G24 A Black theme and two more colours of one's own** (user, 2026-11-24: "we need an
  oled black theme and custom themes", on the desktop and on Android; G22 did the accent and text
  colours). ZettelApp's way, to follow: a **Black** theme (the dark one on true #000, for OLED
  screens, which then light no pixel there) beside the others, and the two colours G22 left out,
  *secondary* (links) and *highlight* (the selection), each a swatch opening a colour picker with
  *Use the theme's colour* to go back; text on a chosen colour stays readable. Android: the
  themes and all four colours. *Done when* the Black theme and the four colours are chosen, kept
  and applied in a UI test on the desktop and seen on the Android emulator, and docs/options.md
  says how.

## H. The adventure (tutorial)

- [✓] **H0 The adventure played through** (2026-11-23): every chapter solved by its own task
  in the real window, from the offer to the finale, each card looked at. Fixed: the spotlight
  moves to Start practicing and Play tone once their page is open (the panel scrolls Start into
  sight); the zoom chapter opens the ribbon's View tab; hints name the View tab and the disk at
  the top right; chapter 5 is *The Cracked Lyre*, as its picture shows (a string snaps, wood
  cracks).
- [✓] **H1 The card, as in ZettelApp**, nothing clipped at 100 % and 150 %, light and dark.
  *Checked 2026-11-23:* the offer and five chapter cards at both scales in both themes, no label
  cut short, the card inside the window.
- [✓] **H2 A spotlight** around the control a chapter is about. *Checked 2026-11-23* with H0
  and on the Metronome and Tempo cards.
- [✓] **H3 Illustrations.** One per chapter, prologue and finale, shipped in the program, with a
  page of prompts to draw better ones. The images are in `./euterpes/resources/quest`: convert
  them to PNG, rename them, and check each against what was wanted, pointing out what needs
  adjusting. *Done 2026-11-23:* three files held the wrong scenes (`keep.png` was the fork,
  `pulse.png` the descent, `fork.png` Cerberus) and are renamed; the frames round three
  pictures are cropped off; each is checked against its scene in
  [docs/tutorial-images.md](docs/tutorial-images.md#the-pictures-shipped-now-checked-against-their-scenes),
  with what to redraw: the heartbeat chapter has Cerberus instead of its pink stair, the tempo
  picture draws Orpheus twice, the crack is in a post rather than the lyre.
- [✓] **H4 Rename "Orpheus prepares"** to "Orpheus' Journey". *Done 2026-11-22: in the
  program, the docs of every language and the website.*
- [✓] **H5 The card's text justified, with space between paragraphs** (user, 2026-11-23, as
  for ZettelApp's adventure card). *Done 2026-11-23;* to look at on each desktop, see
  [PLATFORM_CHECKS.md](PLATFORM_CHECKS.md).

## I. Website, docs, screenshots and videos

- [x] **I1 The website on Rational Web** in eleven languages, footer "Proudly developed with
  RationalWeb" linking to it; builds with no warnings, no broken links.
- [x] **I2 The docs.** English complete; overview, tutorial, getting started and FAQ in every
  language.
- [ ] **I3 Screenshots** of every page, light and dark, by `tools/screenshots.py`. They show the
  old interface ("Practise", the old bottom bar, the round button). First a full review of the
  interface, then redo them in all languages with varied themes.
- [ ] **I4 Videos.** Short clips of real use with narration by a local neural voice (Piper in
  `.venv`, its voice model downloaded); `ffmpeg` may encode them; narration in all languages.

## J. Quality

- [x] **J1 Engraver tests:** a higher pitch sits higher, x grows with time, no bar is wider
  than its line, constant-speed x is linear in seconds; golden display lists for five pieces.
  *Done (found 2026-11-24):* `tests/core/engraving/test_quality.py` has each property over five
  real pieces (the minuet, Mozart, Chopin, Bach, Rachmaninoff) and their golden display lists;
  all pass, and since J5 the golden test passes in any order.
- [ ] **J2 Coverage** at 85 % overall and 90 % for `core`, and CI green on Windows and Ubuntu.
- [x] **J4 A test run that aborts** (2026-11-23): `pytest -k "library or seed or corpus or
  welcome or words_under or header_picture or window or titles or tutorial"` aborts in
  `wait_for_background` during `test_library_controller`, also without the day's changes; the
  full suite in its normal order passes. A background thread from an earlier test outlives it.
  Also: the golden display lists failed once in a full run (2026-11-22, and again
  2026-11-23) and passed alone, after `tests/core`, and after `tests/ui`; some earlier test
  changes state the layout reads. *Done when* that subset passes and the cause of the golden
  failure is found.
  *Done 2026-11-24:* the subset passes, twice in a row (166 passed, no abort; Debian 13), and
  the golden failure's cause is found and fixed (J5: tuplets sorted by memory address). The
  abort itself did not come back, so its thread was not caught in the act; if it returns,
  `wait_for_background` in `euterpes/ui/background.py` is where to start.
- [ ] **J3 Audit what was never checked**: the sound devices, import
  and export beyond LilyPond, the command line, packaging, the docs. The first look at LilyPond
  found it broken with every supported version, so expect more.
- [x] **J5 An order-dependent test**: `tests/core/engraving/test_quality.py::test_golden_display_lists`
  (the Rachmaninoff prelude) fails only inside the full run and passes alone (23 November 2026);
  find what earlier test leaves behind.
  *Done 2026-11-24:* nothing was left behind: `drawing.py` sorted tuplet groups by
  `id(voice)`, a memory address, so the order of tuplet numbers in the display list followed
  what had been allocated before. Running `test_quality.py` alone reproduced it every time (the
  constant-speed test before it was enough). Now sorted by staff, voice and first appearance;
  the Rachmaninoff's system 15 hash was regenerated (the same primitives in the new order), and
  the golden test passes alone, in its file and after the constant-speed test.
- [ ] **J6 Tidy the branches** (user, 2026-11-23: "git has become a mess"; the Linux port is
  done). End with two branches: `main` holding everything (`linux-port`, `write-titles` and
  today's Windows work merged in, the local E2 commit and the remote's two newer Linux commits
  reconciled), and `android-port` rebased or merged onto it; the merged branches deleted locally
  and on GitHub once the user agrees. *Done when* `git branch -a` shows only `main` and
  `android-port` and the full suite passes on `main`.
  *Done 2026-11-24:* `main` took the remote's Linux work (A19, G22, the trill lines, J5 and the
  rest) beside G23. The two branches are merged both
  ways but kept apart: `main` holds the desktop and the shared core, `euterpes/mobile.py`
  included, so a core change that breaks the Android facade fails on `main` too;
  `android-port` holds that plus the Android app (`android/`), its docs (`docs/android.md`,
  ADR 7) and `MOBILE_ROADMAP.md`. The archive branches (`archive/main-local`,
  `archive/rebuild-core-local`, early histories of 16 and 17 November) deleted on GitHub at
  the user's word. Open: the full suite on `main` (left for later at the user's word).
- [✓] **J7 PLATFORM_CHECKS.md, the Windows items** (it replaces WINDOWS_CHECKS.md on the remote
  `linux-port`). Sections 1.1, 1.5 and 2 were done on 2026-11-23 under WINDOWS_CHECKS.md (its
  results to be carried over into PLATFORM_CHECKS.md); still to do on Windows: 1.2 the tutorial card's justified
  paragraphs (English, Arabic, Japanese or Chinese; 100 % and 150 %; light and dark), 1.3 dark
  and light followed live (the card included), 1.4 the library chooser's Browse opening in the
  folder shown. *Done when* every Windows box there is ticked with its result. *Done 2026-11-23:* every
  Windows box ticked with its result (1.2 in English only: no translations yet, G3).
- [ ] **J4 Behavior tests** does the app only work on happy paths (open app, do feature, close) or does it also work when the user performs a 
series of actions (open app, add staff, transpose, extract part, go to metronome, start practice, check library, change settings, close app)

## K. Composition
- [ ] expand this section with more detailed tasks
- [✓] **K1 The Composition page has no working features** (user, 2026-11-22, and again
  later that day: "composition still doesn't work at all"). Audit every
  control (adding instrument staves, transposing instruments, part extraction), make each work
  in the real window or take it out, and bring `docs/composition.md` in line. *Done when* a UI
  test drives each control and the result reads back.
  *2026-11-23, part one (driven in the window):* adding a staff worked but the staff was
  unnamed, and its instrument never drawn; a part was rewritten from the model and lost slurs
  and lyrics, with a broken header line; the page was a bare form with an empty list. Now:
  `instrumentName` is read and drawn at the left of an indented first line, as LilyPond does;
  a transposing instrument's staff gets `	ransposition` (read, and played at concert pitch)
  and its written key; a part is the score's text with the other staves cut out; the page
  explains itself, checks the range as soon as a staff is chosen (the instrument guessed from
  its name) and lists notes by bar. *Done 2026-11-23:* a UI test drives every control in the
  window (a clarinet staff added, named and transposing, and undone; a range checked against a
  tuba and a violin, a result clicked to the note; a part extracted to a file and read back with
  its notes and marks), and `docs/composition.md` describes the page as it is.

## L. The score format: LilyPond, with mathematics as pictures

Decided in `docs/adr/006-score-format.md`: the score file stays plain LilyPond, whose job is
only the score's appearance. Library data (practice logs, recordings, audio) stays outside it,
in the piece's folder. Everything must work on Windows, Linux, Android and iOS.

- [✓] **L1 The design (ADR).** ADR 6, accepted 2026-11-22.
- [ ] **L2 Page furniture Euterpes' engraver reads:** headers, footers and page numbers from
  `\paper` (`oddHeaderMarkup`, `oddFooterMarkup`), margins and indents, simple sections and
  tables as markup columns, emoji in text.
- [ ] **L3 Mathematics** in TeX notation, typeset to a picture by a typesetter bundled with
  Euterpes (pure Python, so it runs on every platform; a TeX the user installed may be an
  optional better route), placed with `\image`/`\epsfile`, its TeX source kept in the text.
- [ ] **L4 Macros:** music and markup functions defined in the file, read by Euterpes.
- [ ] **L5 Export** to PDF with the same layout (done for what Euterpes draws), and the `.ly`
  for LilyPond.
- [ ] **L6 Write mode for it:** A13 (insert formulas, sections, tables).

## M. Other platforms and devices

The Android and iOS app (M2) and its sound (C19) are planned in `MOBILE_ROADMAP.md`, on
the `android-port` branch with the app.

- [ ] **M1 Linux packages (M9):** .tar.gz, .deb, flatpak, snap, with every dependency and asset
  bundled. *2026-11-23, part one:* `packaging/build-linux.sh` builds the app folder, a
  portable `.tar.gz` and a `.deb` (desktop entry, AppStream data, icons, `.ly` files opening in
  Euterpes; Depends on PortAudio and ALSA), checked with the packaged self-test on Debian 13; CI
  builds them and the AppImage, installs the `.deb` and starts it. The Flatpak manifest has its
  right ID and files; a Snap recipe is in `packaging/snap/`. Open: building and testing the
  Flatpak (offline, pinned sources for Flathub) and the Snap, and installing the `.deb` on a
  clean Ubuntu 24.04.
- [ ] **M4 Linux desktops, the rest of the review** (GNOME 48 and Plasma 6.3 Wayland, 23 November
  2026: dark style at start and live, KDE's file dialogs, the tutorial card after a theme change,
  all fixed): fractional scaling (125-200 %), keyboard layouts and input methods, Orca, and a
  real-hardware check of sound and MIDI on PipeWire.
- [x] **M5 One window at a time**: a second launch opens a second window, as there is no
  single-instance logic; hand the file to the running window instead, as ZettelApp does.
  *Done 2026-11-24:* `euterpes/ui/single_instance.py`, after ZettelApp's: a per-user local
  socket (in `$XDG_RUNTIME_DIR/Euterpes`, or the Flatpak's share of it, on Linux); a launch
  first offers its file and the Wayland activation token there and quits if a window answers.
  The window asks to save unsaved changes, opens the file and comes forward. Tests: the
  message, the socket's folder, a real socket round trip, junk ignored, the window opening it
  and asking first; two real launches handed over (Debian 13, offscreen). Not yet tried from a
  file manager (PLATFORM_CHECKS 1.6).
- [ ] **M3 Digital instruments by USB and Bluetooth** for practice, writing and composition.
  USB MIDI works through the system; Bluetooth MIDI on Windows needs the WinRT MIDI interface,
  which the current MIDI library does not reach.

## N. The library

- [✓] **N1 The library is its folders, one to one** (user, told before and lost; again
  2026-11-22). The tree on the Library page is exactly the folder tree:
  `library/<any number of categories the user makes>/<author>/<piece>/` holding that
  piece's files (`.ly`, `.pdf`, `.wav`, `.mid`, `metadata.json`), for example
  `library/antiquity/seikilos/seikilos-epitaph/`. Folder and file names are kebab-case;
  the page shows them in Title Case (`antiquity` is *Antiquity*, `seikilos-epitaph` is
  *Seikilos Epitaph*), or the title from `metadata.json` where there is one. Making,
  renaming and moving categories on the page renames and moves the folders. The seed
  pieces move into this shape (by era, then author, then piece). *Done when* tests build a
  library of nested categories on disk and the page shows the same tree with Title Case
  names, and a move on the page is a move on disk. *Done 2026-11-23:* the page draws the
  folder tree (empty categories too) in Title Case; right-click makes, renames and removes
  categories and dragging moves pieces and categories, each on disk; the seed sits under era
  and author, and an older library's `<Era>/<piece>` is rearranged when it opens (checked on
  such a library in the window: every seed piece moved, the user's own folder kept).
- [✓] **N2 Seikilos in the library, under Antiquity** (user, 2026-11-22):
  `antiquity/seikilos/seikilos-epitaph/` with the `.ly` (the opening score, its picture
  beside it), a PDF and the audio, seeded like the other pieces. *Done when* a fresh
  library shows *Antiquity ▸ Seikilos ▸ Seikilos Epitaph* and it opens with its picture. *Done 2026-11-23:* seeded as
  `Antiquity/seikilos-epitaph/` for now, with its `.ly`, its picture, a PDF engraved by
  LilyPond 2.26 and a MIDI; the opening score is read from there, so there is one copy. Kept
  at `antiquity/seikilos/seikilos-epitaph/` since N1.
- [✓] **N3 Edit folder structure directly in the app** *Done 2026-11-24:* N1 had made,
  renamed, removed and moved categories and moved pieces; now pieces are renamed (title,
  folder and the files named after it, numbered if the name is taken) and removed (asked
  first, to the bin), and *Show in folder* opens any of them. Service and page tests; seen in
  the real window.
- [✓] **N4 Bidirectional sync between the app and the file system** *Done 2026-11-24:*
  the page already wrote every change to disk at once; now a `QFileSystemWatcher` on the
  library's folders and pieces' `metadata.json` redraws the tree 300 ms after a change made
  outside, keeping the chosen piece; the watched paths are replaced, never added to, on each
  redraw. A page test makes, moves and deletes folders on disk and sees each; in the real
  window a folder made on disk appeared with the piece still chosen.
- [✓] **N5 The PDF in the library's preview** (user, 2026-11-23): when a library piece is
  selected for preview, show its PDF beside what is shown now (a page, scrollable), when the
  piece's folder has one. *Done when* a UI test selects a seed piece and sees its PDF's first
  page, and a piece without a PDF shows none.
  *Done 2026-11-24:* `pypdfium2` (PDFium) behind a port (`core/ports.py` `PdfPages`,
  `adapters/pdf_pages.py`) draws up to twelve pages at the column's width, again when it is
  resized; `--self-test` draws the Seikilos PDF, so a build without PDFium fails. Tests with a
  fake and with the real adapter; the Beethoven's six pages seen in the real window.
