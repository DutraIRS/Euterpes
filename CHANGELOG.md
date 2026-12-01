# Changelog

All notable changes to Euterpes are documented here. The format follows
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/) and the project follows
[Semantic Versioning](https://semver.org/).

## [Unreleased]

### Fixed

- A new clef, key signature and time signature at the same bar line stand one after another,
  where they printed on top of each other.
- **Dynamics of an upper staff stay between the staves** when low and high notes crowd the gap:
  the staves move apart for them, where they dropped under the lower staff.
- **Notes of two staves no longer print into each other**: low notes of one and high notes of
  the next move the staves apart.
- Bar numbers no longer touch the clef, octave signs clear tempo words and notes, and numbers
  written apart from their `#` in markup are no longer printed as words.

## [0.9.0] - 2026-12-01

The first beta.

### Added

- **Every download on the website, as ZettelApp lists them**: the installer, the portable zip,
  the .deb, the portable .tar.gz and a Flatpak bundle, with the Microsoft Store and the Snap
  Store added once their listings exist. The release workflow now builds the Linux packages,
  the Flatpak and the snap, and publishes them with the Windows files and SHA-256 checksums.
- **The website shows English and Portuguese only** until the other translations are finished;
  their catalogues stay in the repository.

- **Choose the microphone** in Options ▸ Sound; it changes at once.
- **Reading scans needs nothing installed.** Audiveris 5.7.1 and the data it reads English
  words with come inside the Windows and Linux packages, so instrument names are read too.
- **Importing in the background.** The window of a scan or recording being read shows how far
  it is and offers to continue in the bottom bar, where it can be stopped and where the result
  waits until you open it. Quitting asks before stopping it. PDF and recording import are
  marked experimental.
- **Help ▸ Report a problem…** and **Open the log folder**, with a form for bug reports.
- **The program in Brazilian Portuguese.** It follows the system's language; Options chooses
  another.
- **Triplets, grace notes, bar lines and the tenor clef from the staff.** Triplet splits a note
  into a triplet of the same length; the two grace note tools write one before a note, a step
  above it; double and final bar lines go at the end of the clicked note's bar; the tenor clef
  joins the other clefs.
- **Fingering.** Numbers 0 to 5 (`c4-1`, `<c-1 e-3>`) are shown above their notes, set on the
  clicked note from the Marks tab's Fingering group, and exchanged through MusicXML.
- **Glissando.** Read, drawn as a line to the next note, played as a slide through the
  semitones in between, set from the Marks tab and exchanged through MusicXML.
- **Tremolo.** `c4:32` is read, drawn as strokes across the stem, played as the note repeated,
  set from the Marks tab in eighths, sixteenths or thirty-seconds, and exchanged through
  MusicXML. A tremolo between two notes (`\repeat tremolo`) is still shown written out.
- **Caesura.** On the Marks tab: drawn through the top line, heard as a beat of silence, read
  from and written to MusicXML. A breath mark is now heard too, as a short lift before the next
  note.
- **Fermatas are heard.** A fermata holds its note or rest twice as long (a short one half as
  long again, a long one two and a half times), and every staff waits. MIDI export writes it as
  a slower tempo, so the notes keep their written lengths.
- **⊕ on the bar lines and dragging a bar.** While a Bar tool is armed, a ⊕ above every bar
  line (above each staff with *This staff*) writes an empty bar there, and a bar, or the bars
  chosen together, can be dragged to another place.
- **Search in the library**, by title, composer, catalogue number, year, character, source or
  folder, whatever the capitals and accents.
- **Add a piece…** and **Change library location…** buttons on the Library page.
- **LilyPond files can be imported and added to the library**, as they are written.
- **A sound for each instrument.** With a soundfont chosen, a staff plays the General MIDI
  sound its `midiInstrument` names, in playback, replays, WAV and MP3; MIDI export sets it too.
- **Change instrument** on the ribbon: choose a staff and its instrument from one menu. In the
  Instruments window, the range is checked as soon as an instrument is chosen.

### Fixed

- **Two voices a step apart no longer print on top of each other**: the higher note stands on
  the left, the lower on the right, and their dots follow both.
- **Reminder accidentals** are printed when a score asks for the piano or modern accidental
  style (`ccidentalStyle`).
- **Playback with a large soundfont no longer drops out.** The score's sound is now rendered
  ahead in a second process, from where you press play, and kept for replays. After opening or
  editing a piece, playing waits a moment for it, without skipping the first notes. While a loop speeds up, notes are still
  synthesised as they sound.
- A large score renders in several processes, so that it keeps up while playing, and loading
  it is quicker.
- **The tuner and practice hear a wider range**: from a double bass's low E (40 Hz) to a
  piano's top C (4300 Hz), where they stopped at 55 and 1760 Hz.
- **Slurs stand on the side the score asks for** (`\slurUp`, `\slurDown` and the
  phrasing slurs' own), clear of the stems.
- **Markings kept in a variable and used under a note** are read and drawn, such as the
  Chopin's "(più p)"; a dynamic's letter is no longer cut out of the words beside it.
- The metronome stick responds before its first paint on Wayland, and Undo and Redo tooltips
  show the desktop's standard shortcuts.
- **MusicXML and MIDI round trips.** Clef and key changes after a staff's first voice fell
  silent no longer pile up at the end of an imported score, and no rests are printed beside
  another voice's notes there. Through MusicXML, repeats that end inside a bar, every
  ornament and fermata, and every dynamic come back. A MIDI file keeps all its tempo, time
  and key changes, not only the first.
- On the staff and in exports, grace notes show their accidentals, acciaccaturas and
  appoggiaturas their slurs, and a slur may start on a grace note. Where a staff has several
  voices, each one's ties and slurs curve to its own side instead of through the others.
- Words, dynamics and pedal signs written on spacer rests are drawn, and so are words kept
  in a variable ("Tempo I.", "dolcissimo"). Both were silently left out.
- The names under the ribbon's groups are no longer cut off by a scroll bar that another
  tab needed, and the Options window opens wide enough for its pages.
- The warning before an export also names fingerings, 8va signs, trill lines, tremolos, stem
  directions, brackets and double and final bar lines where the format loses them.
- **The screenshots tool** no longer asks for the tuner's history, which is no longer kept; the
  composition picture shows the Instruments tab.
- Scans of several pages are read side by side, in about half the time; a page that fails
  that way is read again by itself.
- A scan with a misread bar no longer pushes every later bar out of place: each bar is held to
  its time signature. A time signature the engine misses is worked out from the bars, the
  left hand of a piano part is no longer dropped, and bars a part lacks stay in place.
- A save that fails half way (a full disk, a crash) no longer leaves the score cut short: it
  is written whole or not at all, and so are a library piece's details and the practice
  history. A practice history that cannot be read is kept under another name instead of being
  written over, and one from a later version is left alone.
- Renaming a library piece keeps what another program added to its `metadata.json`.
- Words written without braces after `\markup`, such as `\markup \italic rit.` or
  `\markup D.C.`, no longer report an error.
- Giving a staff another instrument no longer drops the rest of its `\with` block, writes into
  the next staff's music when the staff is held in a variable, or doubles a transposition. It
  now sets the clef too, writes the note names in the file's language, works on music outside
  any `\new Staff`, and writes `midiInstrument`. **Add instrument** follows the file's language
  as well.
- The library no longer breaks on another program's `metadata.json`, a piece folder renamed by
  hand, two copies of one piece, a piece that is not UTF-8, or a location that cannot be made;
  an empty or relative location is not accepted.

### Changed

- **A lower ribbon.** No group has more than three rows of tools; the mouse, bar, lyrics,
  zoom and view buttons stand three to a column with their names beside them.

### Added

- **Bar actions.** With bars chosen by a Bar tool (Shift reaches from one to another): insert
  an empty bar (Insert), add one at the end, duplicate, delete, empty, or move them
  (Alt+Left, Alt+Right). With *This staff* the one staff's music moves and rests fill the
  end of whichever staff comes up short. Every change is checked bar by bar, and is refused
  rather than leave a wrong note.
- **A catalogue number** (*Op.*, *BWV*) in Titles, drawn under the composer.
- MusicXML carries ornaments, bowing and string marks, arpeggios and dashed hairpins, both ways.
- **Marks that were missing.** Up and down bow, harmonic, snap pizzicato, stopped and open;
  short and long fermata, portato, arpeggio; ppp, fff, sfz and fp; crescendo and diminuendo
  written as a word with a dashed line; and 8va / 8vb octave signs, set over a first and a
  last note. They are drawn in Euterpes' engraver and written as plain LilyPond.
- **More of the score is heard.** Hairpins grow and fade the sound, accents and marcato are
  louder, trills, mordents and turns play their notes, and an arpeggio rolls its chord.
- **"Show next problem" explains it.** A small window gives the line, what is wrong and the
  line's text, with a button for the next problem.

### Fixed

- **More of the library pieces drawn as printed**: fermatas written with `\mark`; slurs that
  cross to the other staff; dynamics written as markup, "sfff" included, drawn as signs;
  triplet numbers and brackets a score hides; one head where two voices share a note; words of `\mark` over the note that
  follows.
- **A memory leak**: every Options, Titles, Transpose or other small window stayed in memory
  after closing, several megabytes for each visit to Options.
- **Less processor use while idle**: the window looks for news twenty times a second instead
  of sixty when nothing plays or listens.
- **Scanned pages come out better.** Grace notes are read (Audiveris is asked for small
  notes); trills are kept; a PDF's title, subtitle, composer and catalogue number are read;
  a dashed *cresc.* or *dim.* line is no longer a row of tenuto marks; no part is named
  "Voice"; and the engine's notes about files on this computer stay out of the score.
- **Large ribbon buttons show their whole name**: *Add instrument* was cut in the middle.
- **Bigger ribbon icons** for Lyrics, Chord, the two zoom buttons, the bar tools and the
  three ways of showing the score.
- **Titles of scanned orchestral scores.** Where a PDF holds its words as text, they replace
  the engine's guesses; a composer after *von* or *by* and a catalogue number after the
  composer's name are told apart; *Violino 11* is read as *Violino II*.
- **Fewer collisions.** The pedal signs of a line stand level; trill lines and words above
  the notes move up past what is already there; dynamics and pedals clear beams too; a
  crescendo or decrescendo starts after its dynamic and takes the clearest height between
  the staves, with a narrower opening.
- **The two built-in sounds have clear names.** Playback without a soundfont is the
  *Built-in synthesizer*; the tuner's own is the *Plain tuning tone*. They are different sounds.
- **Lyrics and Chord are tools.** The buttons arm them, even with a note selected, and the
  next clicked note opens the box; they can be dragged onto a note. (Ctrl+L still opens
  lyrics on the selected note.) The text and emoji tools show their words beside the pointer.
- **Key is armed like Clef and Time** and can be dropped anywhere in a bar.
- **An accidental changes the clicked note of a chord**, not always its lowest note.
- **The same rehearsal mark, text or emoji again takes it away.**
- **Repeats work from one selected note:** whole bars are repeated, in every staff.
- **The adventure's "drag a note" chapter can be done:** it chooses the Move tool.

### Added

- **A dedication field in the Titles dialog.** The dedication is asked for, written into the
  header as one Undo step, and drawn: its words stand over the title, its picture above them,
  in Euterpes' engraver and in the LilyPond PDF. The library's Chopin ("A M.me Marie Pleyel")
  and Rachmaninoff ("to Mr. Anton Arensky") show theirs again; their golden engraving digests
  are updated with the change.
- **Library pieces carry a page mark.** \U0001F4C3 stands before a piece's title in the tree,
  so pieces and categories tell themselves apart at a glance; Rename and Remove strip the
  mark before they use the title.
- **A piano staff is a grand staff (CO).** Adding a Piano now writes a `PianoStaff` brace of
  two staves, treble over bass, the instrument name over the brace — not a lone treble staff.
  `Instrument` carries a `grand` flag, so any later grand instrument joins the same path.
- **Instrument names on every line (CO).** A named staff is named at the left of every
  system, as a printed score is; before, the name stood only over the first line and later
  pages left the staves nameless.
- **The practice piano folds down behind a tab (PR).** A strip stands over the piano under the
  score on the Practice page, and the text's folding tab lies on it at the left end: a click
  sends the piano down and brings it back, at one size, and the strip stays to raise it again.
  Opening the Practice page always raises it again.

### Changed

- **Four small copies are one.** The click mixer the two synthesizers shared is one function
  in `dsp/click.py`; the two theme menus are built by one helper; opening an imported or a
  recorded score goes through one `_open_text`. The Bars buttons on the Write tab sit side by
  side, not stacked in a narrow column.
### Changed

- **A staff can be made an instrument.** The Instruments window's "Played by" row gains
  **Make it this one**: it writes the instrument's name and, for a transposing one, its
  ``\transposition`` on the chosen staff, replacing what was there, in one Undo — the gap
  that left a staff unplayable-as before. The button sits beside Check range, so you can
  first see whether the notes fit.
- **Chord names go above the notes.** A **Chord** tool next to Lyrics (Write tab): click a
  note, type "Am7", Enter writes it above the note as one Undo; Tab writes it and walks to the
  next note; Esc leaves without writing; the box opens holding the name already there. The name
  is drawn above the staff in Euterpes and in the LilyPond PDF.
- **The Move and Bar tools look like themselves.** The Move tool carries the hand you drew
  (the SVG from the repo root, bundled and tinted by the theme), and the Bar tools' buttons
  draw a staff with its clef, bracket and barline — one staff, or two — after your sketch.
  They sit in their own small **Bars** group on the Write tab, no longer large beside View and
  Edit; armed, they change the mouse into a hand over the score instead of riding an icon
  under it, and so does the Move tool.
- **The Practice panel reads top to bottom.** What the score shows of your playing, then the
  bars that repeat, then whether to keep the run — each under its own heading — and only then
  Start, the result and the suggestions; the record row sat under the buttons before.
- **The Practice page's groups say what they are.** The ribbon sections "Your part",
  "The music" and "You play on" are now **Part**, **Tempo** and **Input**, in the ribbon and
  in the side panel; the metronome-icon button that actually measures the input delay now says
  **Calibrate** in words.
- **The library's Chopin has its pedal back.** The Nocturne op. 9 No. 2 wrote Pedal. and *
  as print markup, which nothing but the printed page could see; it now writes real sustain
  events (145 of them), so the signs draw in Euterpes' engraver, the LilyPond PDF keeps them,
  and playback takes the pedal down and up as the score asks. The piece's golden engraving
  digest is updated with the change.
- **The Sound page's delay row says what it does.** "Picture behind the sound" is now
  "Delay the cursor to match the sound": the moving cursor can run ahead of what you hear
  when the audio lags, and the delay waits so the cursor meets the sound.
- **The tie tool is Legato (ED16's first slice).** The palette's "Tie to the next note" button is
  now **Legato**: arm it, then click the first note and the last, or drag across them — one slur
  (`(` … `)`) over notes of any pitch, across barlines, one Undo; the same span again takes the
  slur off. After the first click the pointer changes and the status line says what is awaited.
  A tie (`~`, one pitch held into a longer note) stays in the text — the MIDI import still writes
  ties at bar lines — but loses its button.
- **A mark's icon dropped on a note marks it and arms the tool (ADR 9 §4).** Drag-and-drop was
  the value tools'; now a point mark — accidental, dot, articulation, dynamic, Legato — dropped
  on a note applies there, passing out of View into Edit as a click does. Dropping a span tool
  sets its first anchor.
- **The armed tool's icon rides at the pointer (ADR 9 §3, PR).** With a tool armed — a mark,
  an accidental, a duration, Move or a Bar mode — its icon follows the mouse over the score,
  centred on the pointer as a drag ghost is, drawn in the score's ink; it goes when the tool
  is freed or the pointer leaves the score. View and Edit carry nothing.
- **A tool clicked in View passes into Edit and arms there (L1 amended, PR).** Read still
  changes nothing: a change attempted in it is refused with "Press E to change the score".
  An arming click — a mark, an accidental, a duration, Move or a Bar mode — used to be
  refused the same way; it now passes into Edit and arms. To check: open a piece, click a
  sharp in the palette: the window is in Edit and the sharp is pressed in.
- **The left pane keeps one floor for both of its panels (PR).** The text panel and the
  practice panel share the wider of their minimum widths as a floor: the pane never goes
  under it, the window starts with the pane at the floor, and a width the user drags above
  the floor is kept for the panel it was dragged on.
- **The folding tab's station and words belong to its owner (PR).** CollapseButton no longer
  knows which page it serves: it is told where to stand on its wall (which end, upright or
  lying) and what to say about the pane behind it. The nudge of the sash's grip dots on the
  Practice page is gone with it.
- **One tool is armed at a time, and one is lit (ADR 9 §3, PR).** View, Edit, Move, Bar and
  Bar (every staff) are one exclusive set in the Mouse group, and the palette keeps one symbol
  pressed: a value, an accidental or a mark replaces the one before it, and a press on the
  armed one frees it. Before, a symbol could stay lit after another was chosen, because Qt's
  default button group lets no pressed button out and a button de-armed in code was not drawn
  again, so several tools looked armed at once. A tool pressed in Read or while practising
  does not stay lit either. To check: Write ▸ Edit, click a crotchet, then a minim, then
  Move: Move alone is pressed, and no note value is.
- **The tuner's strings follow the note names from the first start (PR).** With Solfège chosen
  in Options, the *Tuning for* string buttons came up as E2, A2, D3 until the option was chosen
  again: the page was built before Options were read. The tuner now names its strings again
  whenever it is shown. To check: Options ▸ General ▸ Note names ▸ Solfège, start the program
  again, open the Tuner with Guitar chosen.
- **The tuner's step buttons work on a goal (PR-adjacent).** With a goal note set, the
  `<< < > >>` buttons stay enabled and move the goal itself a semitone or an octave; without
  one they turn the free wheel as before.
- **One metronome design everywhere.** The nav rail's metronome icon is now drawn by the same
  code that paints the bottom bar's compact pendulum; the second, drifting silhouette is gone.

- **Every tool arms (ADR 9 §3 amended, ED3 first half).** A palette mark or symbol is armed by
  one click and stays armed: each clicked note gets it, one Undo each, and placing never
  disarms — Esc, the same icon again, a right-click, another tool or Read stops it. A drag
  while armed sweeps the bunch (point tools mark them all in one Undo; hairpins take the swept
  range); a hairpin also takes two clicked notes, the pointer between them saying the span
  waits. Dragging a note now belongs to the armed **Move** hand alone; at rest a press selects
  and a drag draws the selection box. The Lyrics button arms when nothing is selected. The
  pencil leaves the bottom bar; the Mouse group of the Write tab holds five tools — **View**
  (the eye, Read), **Edit**, **Move** (the grabby hand), **Bars, this staff** and **Bars, every
  staff** — and the Bars section leaves the score ribbon: with a bar selected, **Ctrl+D**
  duplicates the whole bar in the chosen scope and **Delete** removes it, as UX-SPEC §2.3 says.

- **Read and Edit states** (ED1, first part; ADR 9 §1). A piece opens in **Read**: no click, drag
  or key on the staff changes the score, and a click on a note moves where Play starts. **E** or
  the pencil button beside Undo switches to **Edit**, where the staff edits as before, and back;
  the button stays pressed while Edit is on, and an armed tool shows pressed with a sunken border.
  The playback cursor never moves in Edit, so it is never in the way. In Read a refused change
  says so in the bottom bar. The selection status line of ADR 9 follows with the rest of ED1; the
  **E** key no longer writes the note E from the keyboard.
- **Dynamics between staves in a grand staff apply to both hands** (EN1). When a dynamic is notated
  between the staves of a piano grand staff, playback applies the dynamic level to both upper and
  lower staves unless independent staff dynamics are explicitly given for each hand.
- **Tuplet brackets drawn only when unspanned by a single unbroken beam** (EN2). Tuplet brackets are
  omitted when a single unbroken beam spans all notes of the tuplet group, and drawn when notes are
  unbeamed, contain rests, or split across multiple beams.
- **Playback rendering benchmark script** (PL1). Added `tools/bench_render.py` to measure offline
  rendering speed, peak memory, and time to first audio across the golden library pieces.
- **Render-first playback, first version** (PL3; ADR 8). A score's sound is rendered per staff,
  ahead of the playhead, into a content-addressed cache keyed on the *notes* (never the text), so
  a replay after a title, comment or layout edit costs nothing, and an audible edit re-renders
  only the staff that changed. Stems mix live, so mute and solo are instant; the metronome is its
  own stem; the cursor still follows the sound card's clock. `RenderPlayer` carries the `Player`
  surface; the window will switch to it behind a setting next. Chunks of a few bars and
  cursor-priority render order follow once this is proven.
- **The Read/Edit decision machinery lives in core** (ADR 9 §8; ADR 11). What a click selects,
  what Delete will do, whether a stamp may go there, the overwrite and paste rules and the bar
  operations are pure functions in `euterpes/core/editing/`, answering as plain data with reason
  IDs. The interface (Qt now, Compose later) draws the decisions instead of each deciding its own.
- **The bar operations answer scoped plans** (ED4, core part; ADR 9 §6 amended). Every bar
  operation — insert, duplicate, move, delete, clear — and the new drag **reorder** take a
  ``staff`` scope: ``None`` for "Bars, every staff", or one staff for "Bars, this staff", where
  only that staff's content moves and silence fills the rest, the bar sequence staying shared. A
  staff the score has not is refused with a reason id, and a reorder onto the bar itself or across
  unequal lengths is refused as the Alt+←/→ moves are. In Edit no gesture moves the playback start
  any more: it is placed in Read, so it is never in the way of editing (ADR 9 §1 amended).

- **The Marks tab's "Signs" group is now "Annotations", with an emoji button** (user report:
  confusing labels). Beside the breath mark and the text mark, an *Emoji* button opens the emoji
  grid and writes the pick above the note; a greyed *Scribble* button holds the place of freehand
  drawing until it is written. To check: Marks ▸ Annotations, click 😀 and pick one.
- **Name, order and remove staves from the Instruments window** (user report: the instruments
  part of the ribbon was too small). The window the Instruments tab opens (its button now reads
  *Instruments…*) gains **Move up**, **Move down**, **Rename…** and **Remove** for the chosen
  staff. Renaming writes the name over the staff's first line, and the last staff is never
  removed. Everything is a text edit, so Undo takes it back. To check: Instruments ▸
  Instruments…, rename a staff, move it, remove it, and undo each.
- **Options, one page per subject** (user report: a mess, no subsections). The dialog grows from
  four pages to five, each short and focused: **General** (Language and names; Starting up and
  updating; Exporting), **Appearance** (The program's theme and colours; The score's; The text
  editor), **Score view** (Paper; Spacing; Show the score; Colour the notes), **Practice** and
  **Sound** as before. Every control is in a captioned group of its subject. To check: Help ▸
  Options, and walk the five pages.
- **Record a practice run, watch it again and export it** (B14). Tick *Record this run* on the
  Practice page. *Recordings…* lists the runs, plays each with the cursor, colours, shadows and
  effects as they were, lists every early, late, wrong and missed note to jump to, and renames
  or deletes it. *Export audio…* writes WAV or MP3 of the program's sound mixed with your
  microphone (or your keys); *Export video…* writes an MP4 when ffmpeg is installed. Recording
  is off unless ticked, and everything stays in `Documents\Euterpes\Recordings`. To check:
  record a run with the microphone and one with a keyboard, play both back, export each.
- **A note heard by the microphone now ends** (its charging bar grew to the cursor for ever): at
  the next note, or when the sound falls quiet.
- **The count-in, in plain words** (user report: "Count-in 0 bars" was not intuitive). The
  Metronome page asks *Count-in before the score starts:* with *Off*, *1 bar*, *2 bars* and so
  on, and says on its own line that the metronome clicks at the score's tempo while it plays.
  The bottom bar's menu reads *Count-in before playing*. To check: choose 2 bars, press Play.
- **Crescendo and decrescendo draw as different hairpins** (user report: both looked like a
  decrescendo, though the buttons wrote `\<` and `\>`). A crescendo now opens from a point on the
  left, a decrescendo closes to one on the right. To check: add each from Marks ▸ Hairpins on a
  note, and look at the staff.

- **The tuner is one dial** (user report: the goal note should come first, the note name and
  octave were two boxes, and a first redesign was a loose stack of widgets). A wheel of notes
  shows the note to tune to in its visor, with its neighbours at 45°, each named as one element
  with its other spelling (*C♯4 / D♭4*, or *Do♯4 / Re♭4* in solfège). The needle and its green
  5-cent zone sit inside the wheel and the round **Listen** button in the hub. The wheel is
  turned by dragging, clicking a neighbour, the arrow keys, or round buttons for an octave and a
  semitone each way. **Set as goal note** locks it; without a goal it turns to the note heard.
  Below are the instrument (soundfont) with *Long tone* and *Strike*, what you are tuning for,
  and *Tuning evolution*, a dot for each reading over the 5-cent band. To check: Tuner page, in
  a dark and a light theme.
- **Your soundfonts in one list** (user report: the Remove button did not say it removed the one
  in use, and duplicated the delete). The Remove button is gone. Each soundfont you added is a
  row like the free ones: **Use**, or **In use** with its name in bold, and **Delete**. A file kept
  in place (not copied) is listed too and its button reads *Remove from list*; your original is
  never deleted. *Built-in sound* is the first row: choosing it stops the soundfont and keeps the
  file. To check: Options ▸ Sound, add a file with and without *Keep a copy*, use each, delete one.
- **The bar of a note you hold charges up** (user report: the duration bar appeared only on
  release, and sat below the note). While a key is held, its bar grows from the note's own
  height as the music moves on, and is complete on release. To check: Options ▸ Practice ▸ *Show
  how long each note was held*, then hold a key for a few beats.
- **A new practice effect: the whole note grows and shakes** (user request), head, stem, flag,
  dots and its stretch of beam, then settles. To check: Options ▸ Practice ▸ *The note you hit*,
  then play a run.
- **The metronome icon on the left rail** (user report: it was not the metronome's) is now the
  bottom bar's resting pendulum: the tapering body, the upright stick with its weight, and the
  pivot. To check: compare the rail's Metronome button with the bottom bar's.
- **One hairpin across several notes** (user report: *decrescendo* on a selected bar drew a
  small hairpin under each note). With several notes selected, *Crescendo* or *Decrescendo* now
  starts it on the first and ends it on the last, in each voice; choosing the same one again
  takes it away. Setting *p* on the first note and *f* on the last then gives *p* < *f*. To
  check: select a bar, choose each hairpin, then add the dynamics.

- **The piano's C marks follow the note names** (user report: choosing Solfège left them C2 to
  C7). The on-screen piano now marks each C as Do2 to Do7 under Solfège, at once. To check:
  Options ▸ General ▸ Note names ▸ Solfège, and look at the piano under the Practice page.
- **Dynamics never land on notes** (user report: the Rachmaninoff Prelude's *ff* overlapping).
  Dynamics and pedal signs were drawn with their own note, before the other voices and staves
  of the line existed, so they could land on ink still to come — the Prelude's *ppp* sat on the
  bass staff's ledger notes. They are now placed once the whole line is drawn, each dropped
  until its rectangle clears whatever is in its span (notes, ledger lines, marks, words, other
  dynamics), with the pedal signs and the words under them following. A new test asserts no
  dynamic's box overlaps a note head's in the five golden pieces. To check: open the
  Rachmaninoff Prelude, first line, and look at the *ff* and the *ppp*.
- **The Strike button sounds like the chosen sound** (user report: with "Any note" it was
  always the pure tone). Strike now plays the note once in the sound chosen under *Sounds like*;
  with none chosen it keeps the instrument's own sound when the soundfont has it, and the pure
  tone otherwise. To check: Options ▸ Sound, choose a soundfont; Tuner ▸ Sounds like ▸ an
  instrument, then Strike.
- **Code highlighting in the text of the score, fixed** (user report: the text was all one
  colour). Opening or replacing the whole text lexed the empty in-between text and coloured
  nothing again; the highlighter now lexes afresh whenever the text itself changes. Commands,
  strings, numbers, comments and braces keep the theme's syntax colours. To check: open a piece
  and show the text (Ctrl+T): `\version` in lavender, strings in green, comments in grey italic.
- **Colour the notes, whole** (user report: only the head was painted). In the *Colour the notes
  to read them* modes the colour now paints the whole note: head, accidental, stem, flag, dots
  and the note's own stretch of a beam — a beam between a coloured note and a plain one is
  coloured under the coloured note only (beams are drawn as a segment for each note, meeting
  halfway to the next, on single and double beams alike), and a tied pair of coloured eighths
  gets a fully coloured beam. A chord whose notes do not all share the colour keeps it to its
  own heads and signs, its stem in ink. To check: Options ▸ Score view ▸ Colour sharps and
  flats, on a score with beamed and flagged notes.
- Small fixes of 2026-11-25 (menus and buttons): the Export button no longer draws a drop-down
  arrow beside its text (Import and Record have none); Help shows *Restart the Adventure* only
  while the adventure is under way, when it differs from *Orpheus' Journey*; *Playback ▸ Mute or
  unmute the speaker* (was "the sound") has Ctrl+Shift+K and *Mute or unmute the microphone*
  Ctrl+Shift+M; View's themes are named *Theme of the program* and *Theme of the score*. To
  check: look at the Export button, the Help menu before and during the adventure, and the View
  and Playback menus.
- More pedals (A24, bracket style still to do). The **sostenuto** pedal (`\sostenutoOn`,
  `\sostenutoOff`) and **una corda** (`\unaCorda`, `\treCorde`) are read, drawn (*Sost. Ped.*, a
  star, *una corda*, *tre corde*, as italic words under the staff), played (sostenuto holds only
  the notes already sounding when it went down; una corda strikes 25 % softer), written from the
  Pedal group of the ribbon, and kept through MusicXML and the text writer. Setting one pedal
  leaves the others on the same note. To check: add each from the Pedal group, press Play.
- **Start on the piece that was open last time** in Options (off by default): a file opened or
  saved, or a library piece, is reopened at the next start; a piece that has gone leaves the
  opening score. A test also opens the window with no piece at all and walks every page.

- Number boxes: the mouse wheel no longer changes their value (it scrolls the page, as it
  already did for drop-down lists), and their text has room on its left instead of touching the
  border (Tempo %, the spaces in Options, and the rest). To check: scroll over Tempo % in the
  bottom bar and over the number boxes in Options.
- **The Practice page of Options in groups** (user request: subsections; fireworks mingled with
  the effects; a colours subsection). *A practice run*, *A slow loop*, *Timing*, *The note you
  hit*, *Bursts from each note you hit*, *Fireworks* (alone), *Effect colours* and *The cursor*.
  The new **Effect colours** group chooses the palette of the sparks, stars, hearts and
  fireworks: rainbow (as before), warm, cool, pastel, gold, or three colours of one's own; the
  halo and the glow keep the verdict's colour. It applies at once. The new-effect idea (a note
  that grows and shakes) is still to do. To check: Options ▸ Practice, choose each palette, and
  hit notes in a practice run with *Fireworks* on.
- A **symbols and emoji grid** (user request: a Windows-keyboard-style button). A ☺ button beside
  the text of *Text above the note* and beside the Title, Subtitle and Composer boxes opens a
  grid under it, with tabs for Music signs, Arrows, Maths and Greek, Text marks, accented Letters
  and Emoji; a click writes the character where the cursor is, and the grid stays open for more.
  To check: select a note, choose *T* in Signs (Text above the note), click ☺ and pick some.
- **The Practice page, regrouped** (user notes: options moved to a section beside View; the panel
  to the left, like the Write page's, with a collapse button and dots). A new **Practice** tab,
  beside View and shown on the Practice page only, holds *Your part*, *The music*, *You play on*
  and *On the score*. The panel now stands at the left, in the place the text has on the Write
  page, behind the same divide with its grip dots and folding tab, and keeps the Loop, *Start
  practicing*, *How it went* and the suggestions. Folding and the width are remembered apart
  from the text's. To check: open the Practice page, fold and open the panel, drag its divide,
  and go back to Write.
- **The ribbon, sorted again** (user report: Tempo, Pedal and Repeats were under Score, and no
  Instruments tab). *Marks* now holds everything written onto notes: articulations, ornaments,
  dynamics, signs, expression, **tempo, repeats and the pedals**. *Score* is how the piece is set
  up: clef, key, time, bars, titles. A new **Instruments** tab holds *Add instrument*, *Check
  ranges…*, *Extract part* and *Transpose*. New, Open, Save, Undo and Redo now stand just after
  the tabs, with room between, and Import, Record and Export stay at the far right. To check:
  look at each tab at your window width, and practice (the four editing tabs fold away).
- The tuner's controls (user report: two instrument selectors) stand in two captioned groups:
  **Listen** (the Listen button, *Compare with the chosen note*, A4) and **Reference tone**, whose
  first row says what you are *Tuning for* (any note, or an instrument's strings) and whose
  second has *Play tone*, *Strike* and what the tone *Sounds like*. Nothing was removed: the
  first chooses what to tune, the second only how the tone sounds. To check: open the Tuner page.
- **Note names** in Options ▸ General: letters (C D E) or **solfège** (Do Re Mi Fa Sol La Si,
  fixed Do). It changes the names the program shows, at once: the note shown while dragging, the
  keys in Transpose, the tuner's gauge, note list and string buttons, the out-of-range list and
  the labels of the note colours. The score's text keeps LilyPond's names. To check: choose
  Solfège, drag a note, open the tuner and Transpose.
- Mouse pointers (user report: a text cursor in the middle of editing staves). The cause was my
  own A23 rule, an I-beam on the bare staff where a click moves the playback cursor; the bare
  staff now shows the plain arrow (a cross where a click writes a note, a pointing hand on a
  link, the vertical arrows while a note is dragged). The metronome's pendulum shows an open
  hand, closed while the stick is held. A test sweeps every widget on every page, and every
  point of the score in both modes, for a text cursor anywhere text is not typed.
- The **swinging ball** now touches the walls of its box on every click and the wall it hits
  lights up and fades (accent on the first beat of the bar). It reads the same
  picture-behind-the-sound delay as the cursor and pendulums, so the flash lands with the click.
  That delay already exists on the desktop (Options ▸ *Picture behind the sound*, automatic from
  the sound card), as the Android app's does. To check: choose *Swinging ball* on the Metronome
  page and listen to the clicks.
- The metronome no longer depends on the page. Leaving the Practice page used to stop it, though
  no run was going; now it stops only when a practice run ends, when the tuner starts listening
  or sounds its tone, or at Stop (with music playing it clicks along, as before). The little
  pendulum in the bottom bar now swings on the Metronome page too, so both metronomes show
  there. To check: start the metronome on each page and visit each other page.
- The bottom bar's Tempo box is only as wide as "400 %" needs, no longer stretched. The
  metronome follows the Tempo % only while a piece plays (a test pins both halves: the clicks
  with the music change with it; the stand-alone metronome, with nothing playing, does not).
- The *Page n of m* label keeps room for three digits on each side, so the buttons around it no
  longer twitch as pages turn; and the Pedal group's seven buttons stand four to a row (two
  rows, as before), not two to a row, which had made the whole ribbon taller.
- A wheel turn over a number box or drop-down list no longer gives it keyboard focus (the blinking
  cursor or highlight left behind): they take focus by a click or Tab only.
- Paged view keys: **Alt and an arrow** always turn the page, even with a note selected (plain
  arrows still turn it only when none is, as they edit a selected note otherwise), and the
  scroll area hands its keyboard focus to the sheets.
- A **Bouncing emoji** cursor beside the bouncing dot, and a **Cursor size** (40 to 300 %) in
  Options for the dot, the bouncing dot and both emoji. To check: choose each style on the
  Practice page and watch it land on each note at 50 % and 200 %.
- **Colour the notes to read them** (View page of Options): *Colour sharps and flats* (sharps
  red, flats blue by default) and *Colour every note by its name* (all the Cs one colour, all
  the Ds another), each colour changeable. An altered note takes its accidental's colour when
  both are on; a selected note or a practice mark keeps its own colour over these. Heads and
  accidentals are coloured, chord notes one by one. To check: switch both on in Options ▸ View,
  open a piece with sharps and flats, change a colour.
- The library's right column no longer shows a greyed-out *Open to practice* button while no
  piece is chosen. A test now pins that the bottom bar's metronome follows a new Tempo %, even
  one set while the music plays (it already did).
- The speaker in the bottom bar takes the accent colour, with a new tip, while the program
  makes sound (music, the metronome, the tuner's tone); the microphone already did while it
  listened. Muted, it stays red. To check: play, start the metronome, sound the tuner's note.
- In paged view the arrow keys turn pages when no note is selected (left and up back, right and
  down on), and Home and End go to the first and last page; with a note selected the arrows
  still edit it, and Page Up and Down always turn.
- Dragging a note (user report: nothing happened on release). I could not make a plain drag
  fail in a test, but three ways a drag could end silently are closed: a diagonal drag that had
  already moved the pitch on the ghost counted as a move in time and, dropped on the note
  itself, did nothing; a release that changed nothing never repainted, leaving the ghost; and a
  move in time dropped off any note said nothing, now it says where to drop. To check: drag a
  note up and slightly sideways, and one straight up, in paged and continuous view.
- The opening score was called *Untitled*: a score never saved is now named by its title, so the
  Epitaph of Seikilos shows under its own name in the title bar and the save question.
- What D5 left of any format to any other (D6). Through MusicXML: dynamics, hairpins, pedal
  and words written on spacer rests (`s`, as pianists write them between the notes) come back
  on spacers, in a voice of their own beside the notes, or in the gap of their own voice; grace
  notes keep their hairpins, slurs and dynamics, and an acciaccatura its slash; repeats come
  back as `\repeat volta` with their `\alternative` endings and play as written. A recording
  is written in 3/4 when its long and loud notes fall every third beat, else in 4/4. A PDF,
  PNG or SVG engraved with LilyPond from the window keeps a copy of the score, as the command
  line's does. To check: export a piece with pianists' dynamics and with repeats to MusicXML
  and open it again; import a recorded waltz; engrave a PDF with LilyPond and open it.
- A **Black** theme (G24): the dark one on true black, for OLED screens, for the program and
  for the score. Two more colours of one's own in Options, beside the accent and the text:
  **Link colour** and **Selection colour** (selected text, and selected notes on the score, also
  over the score's own theme). Unless chosen, both follow the accent; text on the selection turns
  black or white, whichever reads better. To check: choose Black and both colours in Options,
  select notes and text, open a tutorial card's link.
- From any format to any other (D5). Every file Euterpes exports (PDF, PNG, JPEG, SVG, MIDI,
  MusicXML, WAV, MP3) carries a copy of the score, so opening it here again gives back the score
  exactly, through any chain of formats; a file another program has changed since is read the
  ordinary way. *Keep a copy of the score inside exported files* in Options turns it off.
  Before an export, Euterpes lists what the format cannot hold of this score (*Say what a format
  cannot hold* in Options); the command line notes it on standard error, or under `loses` with
  `--json`, and `export --no-copy` leaves the copy out.
- JPEG export, from the window and the command line.
- Recordings imported (WAV, MP3, FLAC, Ogg): the one voice heard is written down, its tempo
  found from where the notes fall; repeated notes are told apart by their attacks. MP3, FLAC and
  Ogg are decoded by miniaudio (MIT), a new dependency.
- `euterpes-cli convert` writes any format the output's suffix names, not only LilyPond.
- MusicXML keeps lyrics, hairpins, the sustain pedal and slurs both ways, the staves' names,
  and every header field (subtitle, poet, arranger, opus, copyright and the rest); MIDI keeps
  the title, the key signatures, each staff's instrument (as its track's name) and the lyrics
  (later verses on repeats).
- Practice effects shine in every colour, each particle with a white-hot core, and a new
  effect, *Fireworks*: sparks rise from the note you hit, arc over and fall (B7a). The halo and
  the glow keep the verdict's colour.
- *Restart practice* beside Stop, and Playback ▸ Restart practice (Ctrl+R), starts the run again
  from the beginning or the loop's start; the abandoned run is not counted (B14).
- A click on the swinging pendulum stops the metronome (C10).
- The mouse pointer becomes a pointing hand over a link in the words under the music (G18).

- A Microsoft Store package (MSIX, F4): `packaging/make_msix.ps1` builds it from the program
  folder with its own tile logos and a `euterpes` command alias, and `packaging/test_msix.ps1`
  installs it, runs its self-test, opens a score in it and uninstalls it.
- The Windows installer asks where to keep the library, on a page after the soundfonts (or
  `/LIBRARY=` in a silent install), and the program fills it with the bundled pieces at its
  first start without asking again; reinstalling keeps the library as it is (F5).
- The Library page shows the chosen piece's PDF beside its details, page under page, when its
  folder has one (N5), drawn by PDFium (`pypdfium2`, a new dependency).
- Pieces are renamed and removed from the Library page as categories are: *Rename piece…* gives
  a new title and renames the folder and its files to match, *Remove piece…* asks and moves the
  folder to the bin; *Show in folder* opens any piece's or category's folder (N3).
- The Library page follows the library folder: folders made, renamed, moved or deleted in the
  file manager, and edited `metadata.json` files, show on the page a moment later, keeping the
  chosen piece (N4).
- Free soundfonts in *Options ▸ Sound* (C18): download Light, Standard or Best with a progress
  bar (checked against its SHA-256, used at once), switch between them, delete them; your own
  `.sf2` files stay as welcome as before. The only network request besides the update check, and
  only when you press Download.
- *Picture behind the sound* in Options ▸ Sound, on the desktop and on Android (C17): the
  cursor, the pendulums and every other view of the beat wait for the sound to be heard, since
  a sound card plays it a little after it is handed over. Automatic on the desktop (as long as
  the sound card reports), or set by ear while the music or the metronome plays. Android's
  Metronome page also shows the beat as the desktop's bar of beats, swinging ball or circle.

- Android, for tablets (alpha, M2): the desktop's window on a tablet, with the score engraved
  by Euterpes' own engraver, playback, the library, the metronome and the tuner's tone
  (`docs/android.md` on the `android-port` branch). Editing on the staff with the desktop's palette, and
  phones in portrait: the pages along the bottom, the ribbon's tabs as a panel, and the score
  reflowed on narrow paper. Edit switches between choosing notes and reading the score (drag
  any way, fling, pinch, double-tap to zoom); the bottom bar's small pendulum swings while the
  metronome ticks; the icon is adaptive, so every launcher's shape fits it. The tuner listens
  (the desktop's YIN tracker), and the bar has the microphone's global mute. New and Save:
  scores are kept in the library under *My Scores*, a bundled piece saved as a copy. Export
  as on the desktop, through Android's file picker: PDF, PNG, SVG, MIDI, WAV, MusicXML and a
  LilyPond copy (not MP3: Android has no encoder for it).
- Drag a note sideways to move it to another beat of its voice: it replaces the note or rest of
  the same length there and leaves a rest, as one text edit and one Undo (A19).
- Options ▸ General: an accent colour and a text colour of your own over any theme, kept between
  sessions, with the text on the accent made black or white to stay readable (G22).
- `\espressivo` is drawn on the staff, as LilyPond draws it: a little crescendo and diminuendo
  by the note head (A14).
- Trill lines: `\startTrillSpan` and `\stopTrillSpan` are read and drawn, "tr" and a wave
  from the one note to the other, carried across a line break (A14).
- On Windows, one top row as GitHub Desktop has: the icon, the menus, the score's name and the
  window's buttons in the theme's colours, instead of Windows' own title bar above the menus
  (G23). Snapping, resizing, the shadow and double-click to maximise work as before.
- `euterpes-cli info`, `transpose`, `part` and `library` (`list`, `add`, `move`,
  `render-audio`): what a score holds, a score transposed to a key or by an interval, one
  staff as its own score, and the library's work, without the window.
- The tutorial card sets its story in justified paragraphs with space between them (H5).
- The Composition page's every control is tested in the window, and its documentation
  describes the page as it is (K1).
- *D.C.* and *D.S.* play as written (A11): back to the start or the segno at the end of their
  bar, the return without repeats, stopping at *Fine* or going on from the first coda sign to
  the second. The play order changes for playback, practice and audio and MIDI export alike.
- Rehearsal marks (Score ▸ Repeats): the next letter, bold in a box; and key changes from
  the Score tab's Key group, at the start of the selection's bar (A11).
- The Metronome page shows the beat four ways: the pendulum, a bar of beats, a swinging ball
  or a circle filling over the bar; the choice is remembered (C11).
- The tuner's **Strike** sounds the note once and lets it die away, in the instrument's own
  sound when the soundfont has it; the held tone offers only sounds that hold, and choosing a
  violin, viola or cello chooses its sound (C5).
- Linux (M1, in part): a `.deb`, a portable `.tar.gz` and the AppImage, built by
  `packaging/build-linux.sh` with a desktop entry, AppStream data and icons; `.ly` files open in
  Euterpes from the file manager. Tested on Debian 13; Ubuntu 24.04 or newer should work.
- Where the Windows icon fonts are missing (Linux), the same actions are drawn with Microsoft's
  Fluent UI System Icons, bundled; the desktop's own font is used instead of Noto Sans.
- The Documents folder on Linux is the one the desktop names (it may be translated, such as
  `~/Documentos`), and LilyPond is also found where the official Linux download is unpacked.

### Changed

- Orpheus' Journey is told as the descent itself: from the cave that leads down, over the Styx,
  down the stair, through the meadows of asphodel to the throne of Hades. Chapter 6 is now *The
  Stair of Heartbeats* and chapter 11 *The Last Stair*; Euterpe's lines and the clues are less
  alike. All thirteen pictures redrawn in one look: among them the lyre's slack strings, the
  tuning peg, the crack in the lyre's own arm, the stair of heartbeats in place of Cerberus,
  one Orpheus and one dial at the rivers of time, and the lamp's light as the magnifying rim.
- The Composition page is gone: its tools are in the Score tab's Instruments group. *Add
  instrument* adds a staff from a menu, *Check ranges…* opens a window beside the score (a note
  found out of range is selected on the score while the window stays open) and *Extract part*
  saves a staff from a menu. The Library is now Ctrl+5.
- The tuner's two lists are labelled: *Tune* (any note, or an instrument's strings) and *Played
  as* (the sound of the tone).
- The swinging ball on the Metronome page moves inside a box.
- The microphone icon in the bottom bar is as bright as the speaker's when it is ready but not
  listening.

- The Loop button repeats the bars of the selected notes when notes are selected, and otherwise
  the bars chosen with Alt and a drag or in the Practice panel; its tooltip and the docs say so,
  and the bars are shaded. Play with a loop on starts at the loop when it would start outside
  it, so only the looped bars are heard (B6).
- One window at a time (M5): opening a `.ly` file, or Euterpes itself, while it runs hands the
  file to the running window, which asks to save unsaved changes, opens it and comes forward
  (with the desktop's activation token on Wayland). A second program no longer starts with its
  own sound stream. The socket is per user, in the private runtime folder on Linux.
- Undo and Redo moved from the Write tab's History group to the quick tools at the right of the
  ribbon's tabs, beside New, Open and Save, so every tab has them (also while practising);
  greyed out with nothing to undo or redo, as before (G20).
- The bottom bar's Tempo goes up to 400 % of the written tempo (it stopped at 200 %); every note
  is still sent with its exact time (C15).
- **The tuner's note wheel spreads its side notes wider**: 60° from the centre one (was 45°),
  with the rim widened to hold them (user request).
- **ADR 9 amended: the selection never wins** (user decision, ending the two-path confusion).
  Every changing tool arms first and each click says where it applies — Place and Mark as before,
  **Move as its own armed tool with a grabby-hand icon and hand cursor** (a grabbed note of the
  selection carries the whole selection), and **length editing as armed Change tools** that rewrite
  the clicked note. **Copy, Paste, Delete and Transpose** are the only selection-first commands and
  move to their own group **above the ribbon**, greyed with "Select notes first" when nothing is
  selected. Arming keeps the standard stop rules: the same icon again, **Esc**, a right-click,
  switching to **Read**, or choosing another tool. **Bar editing gains two Bar tools** beside the Move
  hand (ADR 9 §6 amended): "Bars, every staff" (the bar drawn across two staff lines) and "Bars, this
  staff" (the bar on one staff line) — a checkbox would be hidden state, the armed tool is the visible
  truth. Arming either shows the ⊕ handles on the barlines; an armed click inserts at a handle or
  selects a bar; an armed drag of a bar sideways reorders it; Ctrl+D / Alt+←→ / Clear / the ribbon's
  signature, key and repeat act on the selected bar; Delete stays a selection command. The bar
  sequence stays shared: a this-staff operation moves only that staff's content and silence fills the
  rest. The core contracts (`core/editing/`) already
  follow; the ribbon work is ROADMAP ED3.

### Fixed

- **The bottom bar's metronome pendulum is the drawn icon's design** (user report: the nav rail,
  the bottom bar and the practice panel showed different metronomes). The bar's small pendulum
  had its own proportions; it now shares the drawn icon's silhouette, stick and weight.
- **The tuner's evolution chart fills again in fixed-goal mode** (user report). Fixed mode's
  cents are not folded into ±50 — a string a whole tone low reads −200 — and the log dropped
  every reading beyond ±50, so the chart starved and the session summary never appeared.
  Fixed-mode readings now count; the chart clamps its drawing, not the log. Auto mode keeps its
  noise gate.
- **The drag ghost of a palette symbol is drawn in the score's ink** (user report: in the dark
  theme it was a white miniature, invisible against the light score's white page). The ghost
  lands on the paper, so it takes the score theme's colour; the palette's own buttons keep the
  interface's.

- **The constant-speed cursor keeps one speed for the whole piece** (PL2; it ran fast in bar 14
  of the Beethoven sonata and slow in bar 15). The cause: each *line* picked its own speed —
  the room-filling speed stretched sparse lines and a dense bar raised the speed of its line
  alone — so the speed changed at every line break, up to five-fold. Now the speed is computed
  once for the whole piece (the busiest bar sets it, as the single-line view already did) and
  every line uses it; only a lone bar too long for any line is squeezed. A test asserts one
  speed between tempo changes on the five golden pieces.
- **`euterpes-cli check` accepts the extension syntax LilyPond accepts** (SC1, ADR 10):
  hyphenated names (`euterpes-source = "..."` in the `\header`, `euterpes-note = ...` assignments)
  and calls of the no-op functions a file defines for itself
  (`name = #(define-void-function ...)` / `define-music-function`), at the top level, inside
  music and around music. Their plain-string arguments are kept with them, byte for byte, and
  play none of the notes away. The fixture `tests/fixtures/scores/extensions.ly` passes
  `check`, plays the same notes as the file without the calls, stays byte for byte after an
  edit, and compiles with no warning on every installed LilyPond.
- Small fixes of 2026-11-25 (G26). The mouse wheel scrolls the page instead of changing a
  drop-down list it passes over. A tempo typed in the bottom bar applies on Enter or a click
  away, never halfway through typing, and Enter lets go of the box. The metronome button has
  one icon, a pendulum upright when still and swinging when it ticks, and an outline that holds
  its arrow. A practice run's colours and shadows no longer follow onto the Write page or into
  the next piece, and practice effects switched in Options apply at once. Opening a library
  piece over unsaved changes offers to save them. The ribbon's tabs show whole after the
  Practice page, without scroll arrows. The text panel's collapse tab sits near the foot of
  its sash, the grip dots alone in the middle. Smaller: the menus centred in the title bar, the
  auto-break check box centred, *Ctrl+Plus* and *Ctrl+Minus* written out in the View menu, the
  cursor emoji row only for the emoji cursor, the metronome page's count-in written out, and no
  *Change library location* button on the Library page (Options has it). To check: each of
  these in the window.
- Orpheus' Journey: the zoom and save chapters, reached from the Tuner page, outlined a button
  hidden on the Write page; any chapter about the Write page now points at its button in the
  rail first. A new test walks every chapter, doing what it asks, start to finish.
- A `\!` on a later note than the hairpin's start was ignored, so the hairpin ran on to the
  next dynamic or the end of the voice; it now ends where the `\!` stands. A `\!` with no
  hairpin to end is left out.
- The LilyPond text written for an imported score dropped the marks on grace notes, and put a
  clef or other change before the rests of a gap rather than after them.
- The sliders' round handles were cut flat at the top and bottom.
- MusicXML export dropped slurs that went on into another voice or the other staff of a piano,
  and then every slur after six were left open (Clair de lune lost 40 of 139).
- A score read from MusicXML and written as LilyPond text could put later notes out of time
  where a gap fell between two triplets (the Rachmaninoff Prelude).
- With the metronome running, starting practice from the bottom bar's Play only played the
  score, and Stop left the metronome ticking; now Play starts a run that waits in Wait for me, and
  Stop ends both (C13).

- Constant speed crushed dense music: lines were cut at one speed for every bar, so fast notes,
  their lyrics and the bar lines piled up (a bar line stood just before the next note's head,
  across its accidental). Now each line moves as fast as its busiest bar needs for every note,
  syllable and bar line to keep clear of the next, and a line ends when that no longer fits;
  only a single bar denser than a whole line is still squeezed onto the page (B9).
- On narrow paper, the composer's picture stands under the title and the subtitle instead of
  covering them.
- Lyrics stand under the pedal signs, as in LilyPond, instead of among them.

- Staccato, staccatissimo, tenuto and portato marks were always pushed outside the staff, so a
  dot on a low note with its stem down floated over the top line, far from it (the Chopin's left
  hand); they now sit by the head, inside the staff in a space. Accents stay outside (A14).
- Tuplet numbers were drawn in an order that depended on memory addresses (sorted by `id()` of
  their voice), so the engraver's display list, and the golden-list test, changed with what had
  run before; they are now sorted by staff and voice (J5).
- A click on the bare staff drew the playback cursor there for a moment, then the next tick put
  it back where the player was; it now moves where Play starts (stopped or paused). The pointer
  shows what a click will do: a text cursor (moves the cursor), a cross (writes a note), the arrow
  over a note (selects) (A23).
- Taking hold of the Metronome page's swinging stick kept it beating while held, restarting at
  each tempo it passed; now a held stick is silent and starts at the new tempo when let go (C14).
- The view could not be scrolled while the music played: every tick pulled it back to the
  cursor. A hand scroll (wheel, scroll bars, middle button, page arrows) now holds the view until
  the cursor is in sight again or four seconds pass untouched (G21).
- A key or time change from the Score tab went to the selected note's staff only, so a piano
  score had its treble in the new key and its bass in the old; it now goes to every staff at
  the start of that bar, and a transposing staff gets the key it reads (concert D major is E
  major for a clarinet in B flat). A clef still changes one staff.
- The words under the music stood apart on the page but ran together in LilyPond's PDF
  (G19). Euterpes now spaces them as `\paper`'s `markup-markup-spacing` asks, LilyPond's own
  close spacing when nothing is asked; the Seikilos score asks for room, and its centred
  verses sit in `\fill-line` so LilyPond centres them too. Its PDF is engraved again.
- Export ▸ PDF engraved by LilyPond, its preview and `euterpes-cli export --engraver lilypond`
  failed for a score with a picture beside it (the Seikilos opening score among them):
  LilyPond ran on a copy elsewhere and did not look in the score's folder. It does now.
- On Windows, a PDF, PNG or SVG made by `euterpes-cli export` with the built-in engraver drew
  every word as a box: offscreen Qt found no fonts. It is told where Windows keeps them.
- The error window showed the traceback with the home folder, and so the user's name, in
  full; only the copied report hid it. The window now shows the same private text.
- The website's language redirect (`assets/lang.js`) listed its languages in a different
  order on every build, so a rebuild with no change showed a difference.
- A key change drew a natural for every accidental of the old key, even those the new key
  keeps (G major to D major showed a natural on F); only what is dropped is cancelled now.
- A newly added soundfont played whichever instrument its file lists first (often not a
  piano); a General MIDI font now starts on its piano, and its instruments are listed in order.
- MusicXML from other programs: a note lasting other than it looks (a dotted sixteenth that
  lasts two sixteenths, written with too few divisions) put its staff out of step with the others
  for the rest of the piece; it now gets a multiplier and every bar stays in place.
- `euterpes-cli check` passed a score with a misspelt command; it warns now, unless the file
  includes another that could define it.
- Without PortAudio, Play and the tuner reported no sound instead of an unexpected error.
- The error report hid the home folder only when written with the system's own slashes.
- The rail's labels were cut short ("Comp…tion") with a wider font; the rail now fits its
  longest label.
- Linux CI never ran its tests: `python-rtmidi` has no Linux wheel and needs the ALSA headers.

- A MIDI export ran at 120 crotchets a minute in 4/4 whatever the score said, so imported
  back (or opened elsewhere) every length was wrong; it now carries the score's tempo marks and
  time signatures, repeats included.
- A recorded or imported note let go a little early came out a value shorter with a short
  rest; a crotchet held for nine tenths of its time is a crotchet again.
- The text beside the score, hidden before it was ever resized, came back at another width.
- Three adventure pictures showed on the wrong chapters (the tuning fork on the last one, the
  descent on the heartbeat); the frames drawn round three pictures no longer show on the card.
- Empty staves were hidden after the first line in every score; now only when the score asks
  with `\RemoveEmptyStaves` or `\RemoveAllEmptyStaves`.

### Removed

- Internal working notes from the repository (the assistant's instructions and the first
  plan); the reasoning stays in the decision records.
- Four library PDFs (Bach, Beethoven, Mozart, Rachmaninoff) carried LilyPond's
  point-and-click links, with a folder path of the computer they were made on. They are
  engraved again with LilyPond 2.26 and point-and-click off.
- The tuner's history of sessions: its chart, *Clear history* and the stored summaries
  (deleted from the settings if an older version kept any). The live chart stays.

### Added

- Options holds every preference, on four pages (General, Score view, Practice, Sound): the
  language, the library's place, how the score is shown, every practice switch, the loop's
  pace, the count-in, the mutes and the tuner's A4 joined the theme and the paper. A new
  docs page describes them.
- Instrument names (`instrumentName`) are read and drawn before the first line, which is
  indented for them. `	ransposition` is read and played: a staff for a clarinet in B flat
  sounds at concert pitch, written in its own key. Lyrics get room before the staff below.
- The Composition page explains itself, checks a staff's range as soon as it is chosen, and
  lists the notes outside it by bar. *Extract this part* keeps the staff exactly as written
  (slurs, lyrics, header) by cutting the other staves out of the text.
- The Library page is the library's folder tree, one to one: categories as folders, shown in
  Title Case from their kebab-case names, empty ones too. Right-click to make, rename or
  remove a category; drag pieces and categories to move them. Each change is made on disk.
  The pieces Euterpes ships sit under their era and author
  (`antiquity/seikilos/seikilos-epitaph/`), and an older library is rearranged that way.
- `\stemUp`, `\stemDown` and `\stemNeutral` point the stems; rests keep clear of the other
  voices; tempo marks rise above high notes, and a hidden metronome mark
  (`MetronomeMark.transparent`, `\omit`, `tempoHideNote`) stays hidden. Clair de lune, the
  Chopin and the Rachmaninoff read much more cleanly.
- The adventure, played through: the spotlight follows you to Start practicing and Play
  tone, the zoom chapter opens the View tab, the hints name where things are now, and
  chapter 5 is *The Cracked Lyre*, as its picture shows.
- The icon's lilac is a gradient with a soft shine, as Rational Web's icon has.
- On the Practice page, Play starts a run. Stop stops the score, a practice run and the
  metronome together. The pendulum starts clicking when it is let go, not while held. The cursor style
  chosen in Options shows at once, in playback too, not only in practice. **Restart**
  (Ctrl+R) begins a practice run again from the start.
- *Score ▸ Titles*, or a double-click on the titles at the head of the page: change the
  title, the subtitle and the composer, written into the `\header` as one Undo step.
- Tempo and expression from the ribbon: the Score tab's Tempo group writes `\tempo` with a
  word, a number or both (and *rit.*, *accel.*, *a tempo*); the Marks tab's Expression group
  writes *dolce*, *espressivo* and others. Tempo marks are drawn over the staff, and words at
  notes survive MusicXML export and import.
- Pan the score with the middle mouse button, in any direction.
- The window opens maximised on a small screen and comes back where it was; until the score
  is zoomed by hand, the zoom fits a sheet to the view.
- A click on the swinging pendulum stops the metronome; let go on the left, it swings from
  the left.
- Undo and Redo are greyed out when there is nothing to undo or redo.
- The link under the music is a link in the exported PDF too.
- `PRIVACY.md`: the update check is the only request Euterpes makes.
- The adventure is called *Orpheus' Journey*. The bottom bar and the "Auto-break lines" box
  have room at their edges. ADR 6 decides the score format: plain LilyPond, mathematics as
  pictures, library data kept beside the score.
- Words under the music: `\justify-string` paragraphs are justified with their first line
  indented, broken with the real widths of the font; `\center-column` keeps lines together
  as one paragraph, each with its own italics or bold; paragraphs stand further apart. The
  composer's picture and name are centred on each other, the pair at the right margin.
- More room between the title, the subtitle and the composer, and Options to set it: *Space
  between title and subtitle* and *Space above the composer*; the page view and the PDF
  follow.
- Words after the music: each top-level `\markup` (a `\wordwrap-string` paragraph, a
  `\fill-line` centred line, `\italic`, `\bold`) is set under the last line of music, and a
  `\with-url` link is underlined and opens with a click. The opening score has a summary of
  the epitaph, the stone's distich in Greek and English, and a link to the Wikipedia article,
  on one page; the drawing of Seikilos stands over his name.
- A picture in a header field: `\image #Y #12 "file.png"` in the composer's (or a
  dedication's) `\markup` is drawn above the name (or the title), the PNG found beside the
  score; LilyPond 2.24 and later print it the same way. The opening score is now *The
  Epitaph of Seikilos*.
- The sustain pedal: `\sustainOn` and `\sustainOff` are read, drawn as *Ped.* and a star
  on a line under the dynamics, and played: a note sounds on until the pedal lifts, and the
  pedal of a piano holds both of its staves (the MIDI export too). The Score tab's Pedal
  group presses, lifts and changes the pedal at the selected note.
- Write mode, Score tab: Repeats. Repeat the selected bars, or repeat them with two
  endings (the last selected bar is the first ending, the bar after the selection the
  second). Each is written as LilyPond's `\repeat volta` and `\alternative`, in every staff,
  so it is drawn with repeat signs and volta brackets and played as repeated. Segno, coda,
  *D.C. al Fine*, *D.S. al Coda* and *Fine* go on the selected note.
- Write mode: double sharp and double flat; an accidental printed anyway (`!`), or in
  brackets as a courtesy (`?`); Natural on a note that is natural already prints a reminder
  natural. A Rests group has a rest of every value, from whole to thirty-second: it turns
  the selected notes into rests of that value and keeps the bar full.
- Words written at notes are drawn: directions, expressions, comments and emoji, from
  `^"Allegro"`, `-\markup { \italic dolce }` or `_\markup \bold "cresc."`, above or below the
  staff, in italics or bold as asked; words that would collide take another line. A metronome
  mark in a markup shows its note sign. (The palette's Text button wrote them before, but the
  reader threw them away, so they never showed.)
- The Song of Seikilos is the score a first start opens: the oldest whole song known, with its
  Greek words and their transliteration under the notes.
- Lyrics: `\addlyrics`, `\lyricsto "voice"` and `\lyricmode` variables are read and sung on
  the notes LilyPond would give them (not rests, grace notes, tied-over notes or the later
  notes of a slur); the syllables are set under the staff with hyphens and extender lines,
  verse under verse. Write ▸ Lyrics (Ctrl+L) opens a box under the selected note: type a
  syllable, Space or Tab for the next note, a hyphen to join, Shift+Tab back, Enter to stop.
  A voice with no words gets its `\addlyrics` line; each syllable is one Undo step.
- The Write page has a ribbon in the manner of a word processor: Write, Marks, Score and View
  tabs of captioned groups, New, Open, Save, Import, Record and Export always at the right of
  the tabs; a double-click on a tab folds it away to the tabs, remembered.
- A fresh start shows the score on A4 sheets with 2 cm margins on every side, as the PDF
  prints it; a paper chosen before is kept.
- Page margins (20 mm unless chosen), the room between lines of music and between the staves
  of a line are set in Options ▸ General; the page view and the PDF export both use them.
- Ornaments, bowings and marks are drawn: mordent, prall, prall prall, turns, up and down bow,
  harmonics, mutes, snap pizzicato, portato, the fermata lengths, segno, coda, breath marks.
- A palette symbol chosen with nothing selected waits for the next note clicked; Esc lets it go.
- The installer's Sound page offers four choices: none, Light (TimGM6mb, 6 MB), Standard
  (GeneralUser GS 2.0.3, 32 MB, ticked) and Best (MuseScore General, 216 MB). The file is
  fetched with a progress bar from an address naming one fixed version and refused unless its
  SHA-256 matches; a failed or cancelled download leaves the built-in sound. Silent installs
  take `/SOUNDFONT=light|standard|best` and download nothing unless asked.
- One metronome, with one switch: the bottom bar's Metronome button and the Metronome page's
  Start and Stop turn the same metronome on and off. While it is on it clicks along with the
  score when the score plays, and ticks alone at the page's tempo when it does not; it is off at
  every start. The button's arrow opens the page and sets the count-in. A small pendulum swings
  beside it while it ticks, on any page.
- Practice effects burst, as in a rhythm game, from each note you hit: green when right and in
  time, amber when early or late, nothing for a wrong note. They are large enough to see and
  fly past the lines of a sheet. Follow mode sets its one line across the middle of the view.
- The tuner chooses the tone's sound on its page: the pure tone or any instrument of the
  soundfont. Its chart spans the whole session with the time under it.
- The library has a seventh piece: Petzold's Minuet in G (its opening eight bars), the score
  Euterpes used to open with, with its MIDI and a PDF engraved by LilyPond 2.26.

### Fixed

- The Rachmaninoff Prelude's first line showed four staves, two of them empty: a staff that
  asks to be hidden even on the first line while empty
  (`\override VerticalAxisGroup.remove-first = ##t`) is now left out there.
- Dragging a treble note down piled up ledger lines without end: it went to the bass staff only
  if let go past the middle of the gap, and then at its old pitch. Now, on a piano (a braced
  pair of staves), the note crosses to the other staff as soon as that staff shows its pitch
  with fewer ledger lines, and lands at the pitch it was dragged to; no staff takes a note past
  five ledger lines, and staves of different instruments do not trade notes.
- While dragging a selection, every selected note is seen moving, with its ledger lines: a press
  on one of its notes no longer cut the selection down to that note.
- The text tab's arrow pointed the wrong way when Euterpes started with the text hidden: the
  toggle was already in that state, so the tab was never told.
- The View tab's Text button did nothing on the Practice page, where the text cannot show; it
  is not offered there.
- The practice panel could come back no wider than nothing: sizes set while it was hidden (a
  dragged divide, the text hidden or shown on the Write page) kept 0 for it. It gets its width
  back when the Practice page opens. A library piece opens named after itself, not as a changed
  "Untitled" score.
- Practice ghosts could not be seen: a note played right was drawn as a faint grey head
  exactly under the written one, and notes played in a count-in piled onto the first note. Each
  played note is now a blue ring around its place, with a bar as long as the key was held;
  count-in notes leave none.
- A soundfont chosen while the program ran played nothing: its synthesiser counted samples from
  zero while notes are timed from the start of the sound stream, so every note came as many
  seconds late as the program had been open. It now catches up with the stream when chosen.
  Soundfonts also played some 15 dB softer than the built-in sound; they now match it.
- The installer's soundfont download never reached the program: it wrote the preferences as
  values named `sound\soundfont` in the wrong registry key, which the program never reads; the
  preferences now go to the `sound` key as the program keeps them. Checked end to end with a
  probe install (download, checksum, the file, the preferences, the program's own reader).
- The text panel's collapse button was a circle; it is a tab popping out of the divide halfway
  down, with grip dots and a chevron: click to hide or show the text, drag to resize it.
  Dragging the divide itself moved it to the wrong place (positions were read in the wrong
  coordinates; a test hid this by passing compensated ones). Neither shows on the Practice
  page, where the text cannot be shown.
- The tuner's session summary and chart kept only the last 100 seconds of readings: a long
  session was summarised by its end. The whole session is now summarised in constant memory,
  and readings over 50 cents off (a string far from its note) no longer skew it. The needle no
  longer crosses the name of the note.
- The Metronome page's button said Stop after playing the score had stopped the metronome, and
  a metronome left running on another page showed nowhere.
- Engraving with LilyPond (export, preview, `euterpes-cli export --engraver lilypond`) failed
  with every LilyPond the docs ask for: Euterpes asked for its safe mode (`-dsafe`), which
  LilyPond removed in 2.23.12 and now refuses with a fatal error. Safe mode is asked for only
  from older versions; the question before engraving a score with Scheme or `\include` no
  longer promises it. The test's fake LilyPond now behaves like 2.26 and refuses `-dsafe`.
- "Practice", not "practise", everywhere: the page, its panel, Options, the adventure, the
  docs and the website.

- Page view: real papers were ten times too large (one endless line on an A4 "page"); the
  cursor vanished from page 2 on; pages never turned during playback or practice; the view
  scrolled into blank paper; a click, a drag or a rectangle on page 2 and later landed on the
  wrong notes (a trembling click moved a bass note to the other staff).
- Follow mode is a true endless line: the clefs, key and time stay put at the left while the
  bars slide under a cursor that stays still; clicks find the notes under the mouse.
- The bouncing cursor lands on each note as it sounds instead of bobbing on a timer.
- The palette drew most marks with the wrong glyph (note heads for staccato and tenuto,
  nothing for accent, mordent, turn, segno and the hairpins); breath marks and segno were
  written into the text but thrown away by the reader.
- Moving one note of a chord by an octave in `\relative` moved the chord's other notes too.
- The arrow keys stuck in music whose voices start and stop; the view now follows the
  selection to its page or line.
- In Write mode a click on a rest writes into it; a click into the lower voice's rest writes
  in the lower voice; clicks find a note beside its head or on its stem.
- A clef change inside a bar is drawn there, small, and governs only the notes after it (notes
  before a change were drawn in the new clef).
- Grace notes stand clear of their main note, stems up, a group under one beam.
- During a practice run the keys play the on-screen piano instead of editing the score.

- A note dragged onto the other staff changes hands: the note leaves a rest of its length
  behind, lands where the other staff has a rest for it (a bar rest is split around it),
  keeps its sound, and is spelled anew for the staff it lands on. A landing more than five
  ledger lines from the staff, a note already there, or a note in the way is refused with
  a word of why. The ghost head follows the mouse over the receiving staff.
- Nested tuplets end to end: a triplet inside a triplet keeps both brackets in the score,
  in the engraving and through MusicXML export and import, where a note under two tuplets
  reads back at its true length. LilyPond round-trips exactly.
- Grace notes keep their slash: an acciaccatura (or `\slashedGrace`) is written and read
  back as itself, drawn with the stroke through its stem, instead of turning into a plain
  grace note on re-save.
- Per-locale video narration (roadmap I4 groundwork): `tools/videos.py` picks a Piper
  voice for each of the eleven site languages and localises each script; the scripts live
  in `tools/video_scripts/`. The website grows a videos section fed by
  `website/assets/videos/manifest.json`, which stays hidden until clips are rendered.
- Packaging scaffolding for Windows, Linux and Flatpak (roadmap F3, M9): a `make_msix.ps1`
  that stages the packaged program into an MSIX with manifest and mapping (with a `-Sign`
  switch for a self-signed certificate), an AppImage script, a Flatpak manifest and a
  Linux CI workflow. Scaffolding only; not yet proven end to end.
- A core coverage gate in CI (roadmap J2): 90 % for `euterpes/core` on top of the 85 %
  overall gate.
- Double-click a piece in the Library to open it at once (roadmap G): the double-click
  opens the piece as a new, unsaved score, exactly as the Open to practice button does.
- An editor option, "Break long lines in the editor at the window's edge" (roadmap G):
  off by default, so each bar keeps its own line; when on, long lines wrap at the panel's
  width. The choice is remembered and applies at once.
- The thirteen illustrations of the adventure, "Orpheus Prepares" (roadmap H3): one
  picture per chapter, the prologue and the finale, in the quest-card style, packaged in
  the program.
- Engraver quality tests (roadmap J1): pitch order, time order, bar width against line
  width, constant-speed linearity, and golden display lists for five pieces, so an
  accidental change to the engraving is caught by a test.
- The score can have a theme of its own (roadmap G5): Options and the View menu offer a
  theme for the paper, ink and cursor of the score independent of the program's theme.
  "Match the program" follows the interface; any of the five themes can be chosen instead,
  and the score keeps its look when the program's theme changes.
- The installer can download a high-quality soundfont (roadmap F): a page of its own in
  the installer (or `/DOWNLOADSOUNDFONT` on the command line) offers the choice between
  GeneralUser GS and the built-in pure tones, fetches GeneralUser and points the program
  at it, so the music and the tuner sound like real instruments from the first run.
- The uninstaller asks about data with a checkbox form (roadmap F2): a custom dialog with
  a tick box, checked by default to keep the library, settings, logs and caches. Every
  text on the form wraps inside the window, so the box is always within reach.
- The text ribbon is a tongue at the top of the divide with three stacked dots in the
  middle (roadmap G): a rounded tab that sticks out and clicks the text away, and a
  grab-affordance column of dots at the handle's vertical centre.
- An auto-break checkbox at the bottom of the text panel (roadmap G): wraps long lines to
  the panel's width at once, without going through Options.
- Switch between installed soundfonts (roadmap G): a dropdown in Options > Sound lists
  every soundfont copied into the program's folder and switches between them at once.
- Select and Write mouse modes in the palette (roadmap A1.a): two buttons at the left of
  the palette switch between selecting notes and writing them on the staff, so a chosen
  note value no longer forces writing on every click.
- Clicking the bare staff moves the cursor (roadmap A1.a): without a note value chosen
  (or in Select mode), a click on the staff places the playback cursor there instead of
  doing nothing.
- Six more marks in the palette (roadmap A1.a): staccatissimo, mordent, prall prall
  trill, turn, respiration mark and segno, alongside the existing staccato, accent,
  tenuto, marcato, fermata and trill.
- The drag pixmap for palette symbols is centred on the cursor (roadmap A1.a): the
  symbol follows the pointer at its middle, not its corner.
- Text and emoji annotations above notes (roadmap A1.a): a "T" button in the palette
  opens a dialog for text (or emoji) that is placed above the selected note as
  ``-\markup``, can be replaced, and cleared with an empty string.
- Compoundable practice effects (roadmap B): six effects — head throb, expanding halo,
  glowing aura, flying sparks, twinkling stars and floating hearts — each a checkbox in
  Options > Practice, all can be on at once.
- Customisable practice cursor (roadmap B): the vertical bar can be a dot, a bouncing
  dot, or an emoji (default 🎵, pickable from a list or typed) that sits above the staff.
- ZettelApp-style Options dialog: a nav list on the left with stacked pages on the right
  (General, Practice, Sound), replacing the single-column form.

- Your own soundfonts (C1): Options > Sound adds a SoundFont 2 file from disk (left where it is,
  or copied into the program's folder), lists its presets, and chooses one for the music and
  one for the tuner's tone; Remove forgets it. A built-in reader and sampler (cubic
  interpolation, key and velocity ranges, loops, volume envelope) plays it behind the same
  synthesiser port, switching live. WAV and MP3 export and the library use it too, and
  `euterpes-cli render --soundfont` plays any file. The built-in sound stays the fallback; a
  damaged or missing file is explained in Options and never stops playback. No soundfont is
  bundled or downloaded.

- LilyPond engraving, when installed (D3): Export ▸ PDF, PNG and SVG with LilyPond and a
  Print preview with LilyPond (scrolling pages, zoom, click near a note to find it in the
  text) appear only when LilyPond is found: in the Options path, on the PATH or in the usual
  Windows install folders. Runs in the background in safe mode with a time limit in a
  temporary folder; errors show LilyPond's message with Go to line; scores with `\include` or
  Scheme ask first. Options ▸ LilyPond has Find again; `euterpes-cli export --engraver
  lilypond` does the same from the command line.

- Record into notation (D2): File ▸ Record from keyboard or microphone… (or the Record button)
  opens a window to play on the on-screen keys, a MIDI keyboard or the microphone against a
  metronome with a count-in, and the result opens as a new unsaved score: notes rounded to
  quavers, semiquavers or demisemiquavers the way imported MIDI files are, chords, two staves
  for two hands, ties across bars, rests and a guessed key signature. Notes stay in memory
  only, the microphone is never recorded, and a take stops at twenty minutes.

- What to practice next (B7): practice keeps counts of where notes went wrong (wrong or
  missed): per bar and hand, and by kind (leaps of a sixth or more, accidentals, dotted and
  syncopated rhythms, fast passages, ledger lines, chords, key signatures). After a run and on
  opening the Practice page the panel suggests up to three things to work on, with a Loop
  these bars button for bar-specific advice. A single slip is never called a pattern. Only
  counts are stored, on this computer, per piece (named by a hash of its notes) and bounded;
  Forget my history deletes them.

- Loop (B6): repeat chosen bars while playing or practicing, in Wait for me and Keep tempo.
  Choose them with Alt and a click or drag over the score, or the From bar and to boxes in the
  practice panel; the Loop button in the transport bar switches it on. The bars are shaded on
  the score. "Start slower, then speed up" begins at a chosen per cent of the written tempo and
  adds a step on each pass up to 100 %. Each pass of a practice loop is judged on its own.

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
- Practice views, each a switch of its own: what you played drawn faintly on the staff as a
  shadow, the note at the cursor pulsing (and the awaited chord breathing), and a bar after
  each note as long as it lasts.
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
- The pages of the partiture are sheets of paper (roadmap G): Options ▸ General chooses the
  paper — A3, A4, A5, Letter, Legal or Tabloid, a sheet measured yourself in millimetres, laid
  upright or sideways — and the pages are laid out and drawn as sheets of it, with paper behind
  the music and a shadowed edge. *Fit the window* gives the pages the window's size again.
- A PDF export prints on the same paper the partiture shows: the chosen sheet, sideways when
  the pages are, A4 when the pages follow the window or no paper is known.
- The window opens at a size that fits the screen it opens on, however small the screen.
- A sash with three grip dots sits between the score and the text, and the tab that folds the
  text away is a pill standing out of the window's edge, clear to see and to press.

### Fixed

- The title and the composer stay on the first page of the partiture: the page shift moved
  the music by the first system's top and threw the header above the widget. The shift is
  now the page's sheet top, and painting, hit-testing and bands all read that one number.
- The palette wraps at the window's edge instead of demanding 1630px in one row, which
  dragged the whole window's minimum width past small screens.
- A page of the main window that needs more room than the window scrolls (a scrollbar
  appears), instead of setting the window's minimum size: the tuner asked for 726px and
  no window could be smaller.
- Alt and a drag over the paginated score choose the bars under the pointer again: the
  coordinates of the mouse were read without undoing the page's shift.
- The metronome's stick leans the way the mouse holds it while it is held, instead of
  encoding the tempo in the lean and drawing the stick against the drag.
- Duration bars and the other practice effects are drawn on every page of the partiture:
  the painter's culling mixed two units, and from the second page on everything was culled.
- The uninstall data form answers its OK and Cancel buttons: Cancel keeps everything, and
  only OK with the box ticked deletes. `packaging/test_data_form.py` drives the form.
- The tuner follows the soundfont again: adding or switching a soundfont used to reset
  its tone to the pure beep; now it keeps the chosen preset, and follows the sound of
  the music when none is chosen or the new file lacks the preset.
- The metronome's stick can be dragged: taking hold of it starts the metronome, moving
  the mouse up and down the stick sets the tempo, and letting go keeps it.
- A note at a clef change is read in the new clef when that needs fewer ledger lines, so
  the last note before `\clef bass` no longer floats on ledger lines in the old clef.
- Articulations no longer pile onto each other: each mark in a stack is placed by its own
  height, so a fermata clears the staccato under it and tall marks never overlap.
- Slurs and ties crossing a system break draw one curve per system, on the correct side
  of the stems, instead of one impossible curve.
- Practicing with the effects on no longer crashes the page: the halo painter used a
  Qt pen-style overload that PySide 6.12 removed, and every pulse with a halo triggered it.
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
