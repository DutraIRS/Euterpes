# Changelog

All notable changes to Euterpes are documented here. The format follows
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/) and the project follows
[Semantic Versioning](https://semver.org/).

## [Unreleased]

## [1.4.2] - 2026-12-27

### Added

- Scans: **a page read without one of its parts says so**. When the reader of a page's words,
  hairpins, fingerings or another of its signs broke down, the notes were still read, as they
  should be, but the loss passed unseen. The window, the phone and the command line now name the
  page ("Page 3 of … was read only in part: some of its words or signs may be missing"), in the
  ten languages, and `euterpes-cli --json convert` lists what was left out under `left_out`.
- **Each release publishes how well it reads printed music.** `ACCURACY.md` shows, for the last
  release, every column of the benchmark (the train and the test set; scans, synthetic pieces and
  PDFs; read as scans and from the PDFs' own signs) by every kind of mark, what changed since the
  release before, and a line for each release. `tools/accuracy/release_record.py` writes it from
  the records in `tools/accuracy/releases/` and refuses a release in which a number fell, unless
  the project's owner accepts the loss with a reason that the record shows. The tests ask for the
  record of the version being released. The first record is that of 1.4.2.
- **Find, replace and go to bar.** Ctrl+F opens a bar under the text that finds words in it, from
  the text of the note clicked, and the score shows each place; Ctrl+H replaces them, all of them
  as one step for Undo; Ctrl+G asks for a bar by its number and goes there, in the text, on the
  score and for Play. All three are in the Edit menu.
- **A strip over the bottom bar shows the whole piece and how far it is**, with the bars that repeat
  shaded. A click goes to a bar and a drag moves through the piece, while it plays too, and the
  score follows; the bar under the pointer is named.
- **A click on the score of a recorded run goes to when the run was there**, while it plays too.
- **The first time the Loop button is used, the score says how bars are chosen on it**: Alt and a
  drag over them. It is said once, at the shaded bars, and never to those who do it already.
- **The problems of a text can be walked backwards**: Shift and a click on their count in the bottom
  bar, or *Previous problem* in the window that explains them.
- **View ▸ Fit the width** (Ctrl+0) zooms so the lines of a page fill the window's width, with the
  sheet's margins out of sight.
- **New can begin like the open score**: its staves, instruments, clefs, key and time, with a rest in
  each of as many bars as are asked for, or an empty score as before.
- **The Practice tab begins with what a run needs**: Start practicing and Restart, which stood under
  the loop in the panel and out of sight in a low window, then your part and the tempo. What is set
  once (what you play on, the delay, what the score shows) is behind a **Setup** button that says
  what the notes are played on. *How it went* stands first in the panel, *What to practice next*
  at its foot with a scroll of its own.
- **A right-click on the score opens a menu** while no tool is in hand: play from here, repeat from
  or up to this bar, and in Edit transpose, words, a rest or a copy for the note, which were three
  places away in the ribbon and the menus. With a tool in hand it puts the tool down, as before.
- **In Edit, the note the mouse rests on is named**: "D5 · bar 14, beat 2". Its name could be learnt
  only by a click. *Options ▸ Accessibility* switches it off.
- Android: **Import reads PDFs**, and a PDF can be shared to Euterpes from another app. Android
  draws the pages, homr reads them on the phone one after the other, and they make one score. A
  PDF was refused as a kind of file that cannot be read. The window that waits shows how much is
  read, of a picture too, and which page of how many; Cancel holds from the first moment, where one
  tapped while the reading was being prepared was forgotten.
- Android: **a layout for a phone on its side**. The pages stand along the left, the title and the
  playback controls share one bar, and the tools stand beside the music: the ribbon in Edit, the
  choices and buttons of Practice, Rhythm, Sight-reading and Dictation, the metronome's controls
  beside its picture, the tuner's tone and chart beside its dial, a piece's details beside the
  library's tree. The score is laid out for the wide screen. The upright phone's bars left the
  music hardly any height there.
- Android: **hold a finger on the staff to aim a note before it is written**. With a note value in
  hand the note shows on its line or space with its name above the finger, sounds at each new
  pitch, goes up and down at half the finger's speed, and is written where it shows once the
  finger lifts; off the music nothing is written. Dictation's answer staff has it too, silent.
  A tap takes the nearest note as far as a fingertip reaches, however small the page is shown.

### Changed

- **The bottom bar says what a click on the score does now, for as long as it does**: Read or Edit,
  the tool in hand by its name, which of its two notes a slur waits for, the bars chosen, the
  annotation tool. It was said once and gone after five seconds, and Read and the annotation tools
  were not said at all. Messages stand beside it, or in its place in a narrow window. Words too
  long for two lines are cut, whole in their tip, and the bar keeps its height.
- **Why a click on the score did nothing is told at the hand**, in a small tag that goes after a few
  seconds, and in the bottom bar as before: "Press E to change the score", a value that does not
  fit, a paste with no note chosen. A slur or a repeat asks for its last note there too.
- The first note clicked in Read is told, at the hand, what a click does and that E edits.
- **Undo and Redo say what they did**: "Undone: Staccato", in the bottom bar, where the bar changed
  may be far from the page shown. The tips of their buttons name the step each would do next. What
  is typed right after an edit made on the staff is a step of its own.
- **The text shows what an edit on the staff changed**: the words written, each note's when there
  are several, are tinted until something else is done or the text is typed in.
- **The Loop button names the bars that repeat**: "Bars 5 to 8", on every page, and a click ends it.
  A loop's numbers stood on the Practice page alone, and its shading may be far from the page shown.
- **Ctrl and the wheel keep the note under the pointer in its place** as the score grows or
  shrinks, also where the lines break anew; the zoom buttons keep the middle of the window. The
  music slid away, further with every step.
- **Space plays and pauses** wherever the score has the keys: from the start, in Dictation and in a
  recorded run too. In the text it is a space, and Ctrl+Space plays from anywhere, as before.
- **View, Edit and Move stand at the left of every ribbon tab**, in the same place on each. They
  were on the Write tab alone, away from the note values and the marks they are used with.
- **Cut, Copy, Paste, Duplicate, Delete and Transpose stand above the ribbon**, on every tab, grey
  while no note is selected; in a narrow window they give way to the tabs. The Edit menu's are grey
  then too, and it has Delete.
- Library: a **New category…** button beside *Add a piece…*. Categories were made only from the
  menu of a right-click, which the tree now tells of when the mouse rests on it.
- **One benchmark for the import of printed music**: one train set and one test set, each of
  scans, synthetic pieces and PDFs, defined in `tools/accuracy/benchmark.json`, in place of the
  many sets drawn one after another. `tools/accuracy/benchmark.py` reads it, each piece in a
  process of its own, with the files as they are or with the program of a commit, and goes on
  where a stopped run was; `accuracy_table.py` prints its ten columns. The test set is closed for
  work on the reader and on the engraver alike: the tools tell only its totals and read it only
  with the program of a commit. Three pieces of it whose text was in the repository became train
  pieces. `benchmark_table.py`, `scoreboard.py` and the old lists of sets are gone.
- Android: the app opens the piece that was open last time, unless Options says not to. The
  option was there, off.
- Android: **on a phone the view is in the menu of the Write page** (⋮ ▸ View): Pages, Scroll and
  Follow, two pages, the page in view and the zoom. They were in the last tab of Edit, which had
  to be turned on to change how a score is read. Horizontal is left out: it turns the sheets of
  the paper chosen, which a phone does not show.
- Android: Edit on a phone opens with the note values on screen; it showed no tool until a tab was
  tapped.
- Android: **Back goes one step out before it leaves the app**: another page to Write, then the
  tool in hand, the text, and Edit. It left the app from every page, unless a panel of choices
  was open.

### Fixed

- **The window can be as low as 480 pixels**: the Dictation page, even unseen, kept it from being
  lower than 725 on the Practice page and 629 elsewhere, more than a small screen has at 150 %. The
  exercises scroll now, and a low window opens the Practice page with the piano folded down.
- **In the narrowest window the bottom bar is whole**: the tempo stood over the metronome's button
  and "Bar 1" was cut. The bar gives up the time, then, and tells only the bar.
- **Import, Record and Export keep their names in a window 1440 pixels wide** in every language;
  in German and Russian they were icons.
- **The Practice page opens again on the tab that was left**: after a visit to any other page it
  opened on Dictation.
- **The whole width of the sheet is in sight on the Practice page too**, until a zoom is chosen: it
  was fitted beside the text, and the practice panel, which is wider, left its right edge out. It
  is fitted again also when the text is folded, opened or dragged to another width.
- With Ctrl held, **a wheel or a finger moved only sideways no longer zooms out**.
- **The parts of a symphony are called by their names where a part is chosen**: its first and
  second violins, which share a brace, read "Right hand" and "Left hand".
- **A key in a list is written as its language writes keys**, where a key is chosen to transpose to
  and over a melody of the Dictation tab: "C-Dur" and "C長調", which were "C Dur" and "C 長調".
- Scans: **a page's picture written again at once is read again**. The one kept in memory was known
  only by when its file was changed, and on Linux two quick writes can bear the same time; it is
  known by its size too.
- A score's text is read in about a tenth less time: notes and their marks were copied where
  nothing in them changed.
- Engraver: a grace note above or below the staff has its **ledger lines**, the slash of an
  acciaccatura stands on its stem and flag, where it had crossed the head, and grace notes that
  sound together on two staves share their room, where each staff's had taken its own.
- Update notice: **a new version is told of only once it can be downloaded**. The merge of a
  version built the website at once, and its `version.json` named the version before the tag's
  release had published the downloads, so Linux copies were told of a version they could not
  get. The Pages workflow now builds nothing while the version on `main` has no published
  release, and the release runs it once its files are up and the snap is in its store. The
  hourly check of the Microsoft Store, which ran for ever, is turned on by a release and turns
  itself off once the Store offers that release and the website tells Windows copies of it.
- Android: **the music in view stays in view** when the screen turns, Edit or the text opens beside
  the score, the view changes between pages, scroll and follow, or constant speed or an option of
  the score lays it out again: all went back to the first bar, or to bars further on. A line
  scrolled to has room over it for its slurs, fingerings and tempo.
- Android: **a piece opened shows at once that it is being opened**. The Write page comes up empty
  under the piece's title 0.6 s after the tap; the score open before stayed, for 6 s with a long
  piece, as if the tap had been missed. At the start the page no longer says "Untitled" and
  "Engraving…" while the first piece is read.
- Android: a score that takes more than a second to be drawn says so in words, "Engraving…", under
  the circle that turns.
- Android: **the text being typed stays in sight**. The keyboard opened over the line that was
  tapped, and on a phone on its side one typed blind; the text now moves to it, and a phone's bars
  make room while the keyboard is up.
- Android: the group of the Write tab named "Mouse", with one tool in it, is named after that tool,
  "Move": a phone has no mouse.
- Android: the bar that shows how much of a page is read is full once it is read, not already when
  the last staff was, with half a minute of words and other signs still to come.
- Android: on an upright phone the playback bar shows the time under the bar's number, both whole.
  They stood side by side and were cut ("Bar 1 ·…") in most languages, or with a warning beside.
- Android: **Undo and Redo bring the note they changed into sight**, and choose it unless a tool is
  in hand, as the desktop's do. Nothing was chosen after them, so that another try began with
  finding the note again. A single note chosen is lit, and no longer counted in a bubble
  ("1 selected") over the music.
- Android: **every button of Dictation is in sight** on an upright phone, on two lines; Clear, New
  melody and Options stood past the edge, and nothing told of them. A row that does scroll
  sideways (the ribbon's sections, the tabs of Options) fades out at the edge it goes on past.
  On a phone on its side the note values come before the words that say what to do: they stood
  at the bottom edge, with the tie below it.
- Android: with a note of Dictation's answer chosen, the words that say what the tool in hand does
  stay whole on a phone. The arrows beside them left them a word or two.
- Android: with 3/4 in hand only its own button is lit; "…" (another metre, another key, other
  words) was lit beside it. It is lit while what you wrote there is in hand.
- Android: the adventure's card keeps its task and its buttons in sight, and only the story
  scrolls. On a phone on its side "Begin the adventure" stood below the card's edge; there the
  picture now stands beside the words.
- Dictation tells you to write the melody on the staff, no longer on "the staff below": on a phone
  on its side the staff stands beside the words.
- Android: the message about a text with problems counts them as each language does ("1 problem",
  "3 problems"), where it said "problem(s)".
- Android: the Metronome page says that the metronome behind the score shows while it ticks, and a
  screen reader names the arrows that turn the pages and the − and + of the tempo and of the beats
  per bar, which it called "Slower" and "Faster". It names every slider too, and the − and + of
  the picture delay.
- Android: the screen stays lit while a scanned page is read or a recording listened to. It went
  dark in the middle, and Android may stop an app that is out of sight.
- Android: with a dark theme chosen in the app and a light one in the system, the clock and the
  battery were dark on dark; they follow the app's theme.
- Android, in Arabic: the arrows of the keyboard, the tuner, the pages and the lyrics box point the
  way they go. They were mirrored with the rest of the app, but keys, pitches and music run from
  left to right there too.
- Android: Follow shows its whole line of music on a low screen, down to the pedal marks, as long as
  that leaves it 60 % of its size; the lowest signs fell outside.
- Android: the tabs of the Practice page fit one line of an upright phone, and stand on two where
  one is too short, so none is out of sight.
- The line that says which tool is in hand names it alone in every language: in Japanese, Korean
  and Chinese, whose brackets and colons are other characters, the key and the explanation came
  with the name.
- Android: **scrolling and playing are smoother**. Each sheet in sight is kept as it was drawn and
  is drawn anew only when its music, its colours or the zoom change; the notes practice moves are
  painted over it. The app's own work for a frame, on an emulated phone: about 25 ms before and
  5 ms after while a nocturne plays, 17 ms before and 3 to 7 ms after while a concerto scrolls.
- Android: **beams and slurs are drawn smooth**. A beam came in a stretch for each of its notes,
  each painted for itself, and showed the seams between them: it is one shape now. A slur is a
  filled outline, not a filled and stroked one.
- Android: **note lengths are drawn as on the desktop**: outlined boxes one note head thick, each
  ending where the next note's begins. The app still drew the thin bars of before 1.4.0, from a
  sum of its own; both take them from the core now.
- Editing: **a tempo set at a grace note no longer turns it into a full note**, which moved
  the rest of the piece. A clef, key or time signature that replaces one keeps its note
  selected, and a time signature takes the place of the one before the note instead of being
  written beside it, hiding no clef or key.
- Speed: **long scores are laid out in less than half the time**. Hairpins were paired again
  for the whole score on every line drawn, and each beam priced the same places again for all
  256 pairs of its ends: both are done once now, with the same drawings (first movement of a
  piano concerto, 16 809 events, constant speed: 90.9 s before, 15.0 s after; engraved 32.8 s
  before, 13.6 s after). With the note-length bars on, the cursor repaints its two strips and
  the bars are found once for a layout, not at every paint (a paint in scroll mode: 64.5 ms
  before, 3.1 ms after). The metronome page takes its tempo words from the core, which held
  the same table.
- Speed: **a page is laid out in about half the time again**, with the same drawings. A page tries
  one size of staff after another until its music fits, and folded, analysed and measured the
  whole score for each; that is done once now. A line whose staves need no more room is not drawn
  twice, and a beam prices its likeliest places first and stops when no other can win (the same
  concerto on a phone's page: 16.5 s before, 8.4 s after; on A4 7.5 s and 4.3 s; a nocturne on a
  phone's page 0.43 s and 0.25 s). 3,816 layouts of 636 scores were compared: all are equal.
- Command line: **`--json` says the same whatever is written**. A conversion to MIDI, sound or
  a picture dropped `doubtful_bars`, `unread_pages` and `left_out`, which only a conversion to
  LilyPond told; sound and LilyPond's engraving told no `loses`; an SVG page read as a scan
  dropped its unread pages. `info` counts the problems `check` reports (it counted none for a
  command the reader does not know). The help of `--piece` names PDFs that print several.
- Android and the website: the strings of German, Spanish, French, Italian and Portuguese
  follow the corrected desktop words (41 strings).
- Translations: the other 949 entries of Arabic, Japanese, Korean, Russian and Chinese read
  again (51 more corrected; Russian staff is «нотный стан» and names «название», Arabic
  "unmute" and "duplicate"), their Android strings brought in line (Japanese staff 譜表), the
  Japanese colon made full-width in 183 texts, and «мультиоли» in the Russian guides.
- Guides: **the ten translations hold what the English pages hold**. Missing until now: the
  "Silent commands" section and nine list items of the score text page, the PDF row and the
  passages on scan layout and the bars to compare of the import page, the JSON fields of the
  command line page, "Ink to text" on the writing page, the metronome behind the score on the
  Android page, the accuracy tools on the development page. New in all eleven: the notices
  after a scan, and the keys of page mode, Escape, the lyrics box and the tuner.
- Guides: **19 sentences that no longer matched the program are corrected in ten pages**, in
  all eleven languages: the input delay is started with Calibrate, several staves can be the
  part to play, dragging a note needs the Move tool, the Marks and Score tabs are told as they
  are, the tuner's chart is "Tuning evolution" and its round buttons move a goal note,
  Horizontal on an Android tablet turns the sheets sideways, `--piece` also picks a part of a PDF.
- Guides: the writing, playback, practice, library, options, keyboard and tutorial pages tell of
  what is new above, in all eleven languages. The Japanese, Korean and Chinese pages no longer
  show an asterisk where a name should be in italics (28 places). The options page names the
  theme's entry on Linux, and the tuner page says where a muted microphone is let in.
- Guides: the Android page tells of the app as it is now, in all eleven languages: the phone on its
  side, aiming a note, Back, PDFs read on the phone, a phone's views in its menu.
- Website and guides: the pictures show the program as it is now; they were of 7 December.
  `tools/screenshots.py` opens the Epitaph of Seikilos as the program itself does, fitted to the
  window, and shows its page in the library.
- Translations: **124 entries corrected in German, Spanish, French, Italian and Portuguese**,
  all 1496 read again: keys of music said "keys of a keyboard" in four languages, ties and
  slurs are told apart, the staff is "Notensystem" and "rigo", the bar line "stanghetta", and
  menus no longer use one letter twice.
- Translations: **88 entries corrected in Arabic, Japanese, Korean, Russian and Chinese**, of
  the first 547 read again. Korean named A major as D major; Russian tuplets are «мультиоли»
  and double accidentals «дубль-диез», «дубль-бемоль»; Japanese brackets, glissando and
  sforzando; Chinese marcato and the counts of errors; Arabic "copies" for bars, which said
  "doubles", and the number agreement of sharps and flats.
- Scans: **a finder of hairpins that breaks down costs the page its hairpins and nothing
  else**: its staves, which every later reader of the page goes by, are measured first and by
  themselves. No worker is left running when the program that follows it gives up, and a line
  of the worker seen half written no longer breaks the reading. The same work is done once
  where it was done many times: the staff lines are kept as numbers once a page for the digit
  finder, the figures that run through beams are read several at a time, the pieces of a curve
  are matched to those after them all at once, and the heads are told apart from one look at
  the bare paper.
- PDFs read from their own signs: **a tuplet that begins outside its beam is seen where no
  figure is printed**. A sextuplet of a rest and five beamed notes, or of a note with a flag of
  its own and five beamed ones, was told only where its "6" stood; in the bars after, the
  quarter notes under it were shortened along with it, or the bar was left unread. A beam one
  note short of a tuplet the piece numbers is now tried with the rest or the lone note before
  it (one train piece: 1088 of 1236 notes in place before, 1236 after).
- LilyPond files: **five things that files of the Mutopia Project write no longer stop the
  reading**. A function the file defines in Scheme takes what its definition says each argument
  must be: `\moveTuplet 5 ##f \tuplet 6/4 { … }` stopped at its number ("Unexpected 5"), as only
  plain strings were read past; now all is read past but the music, which stays in its place,
  and the two names that came first until LilyPond 2.18 are known whatever they are called.
  LilyPond code inside Scheme inside the code of a function (`#{ … #`(text . ,#{ \markup … #}) …
  #}`) ends where it should, not at the first `#}`. Lyrics kept in braces with a setting before
  them (`words = { \set stanza = "1. " \lyricmode { … } }`) are lyrics for `\new Lyrics \words`.
  An articulation made in Scheme (`#(make-articulation "tenuto")`, also one changed after it is
  made) is that articulation after a note. `\pushToTag #'name ->` and `\appendToTag` with a sign
  alone put the sign on the note of that name, as LilyPond 2.26 does (it loses one appended to
  a chord). All 347 answer files of the train set are now read without an error; the other 344
  are read as before.
- LilyPond files: **bars whose length is set apart from the time signature are barred as
  written**. `\set Timing.measureLength` (or `Score.`) makes the bars so long from there on,
  prints no time signature and leaves the beats to the time signature in force. It was ignored,
  so every bar after it was cut in the wrong place, shown and played so; two pieces of the
  benchmark lost more than a third of their notes for it. Both spellings are read: the number
  LilyPond 2.26 takes (`#5/8`, `#(/ 5 8)`) and the moment of the versions before it
  (`#(ly:make-moment 5/8)`), which the files of those years have. MusicXML export and
  `euterpes-cli info` tell only the time signatures that print.
- Beams of the metre: **in a bar longer than its metre the beams begin again** each time the
  metre's length has gone by, and so they do in a pickup longer than a bar, as in LilyPond
  (eighths in a bar of 4/2 under 4/4 go four and four, not four, four and eight). The beats are
  those of the last `\time` also where the bars are set to another length at the same moment.
  46 more pieces measured with LilyPond 2.26 are kept with its answers.
- LilyPond files: the numbers a time signature only shows are read in the newer spellings too
  (`\set Score.timeSignatureFraction = 6/8`, and `timeSignature`, its name from 2.26 on).

## [1.4.1] - 2026-12-25

### Fixed

- Scans: **the words of a song stand at their notes again**. What a bar says beside its notes went
  by where the recognition saw each note, often nearer to the next one; it goes by the printed head
  now. On two songs, 382 of 388 syllables are at their note, where 238 were.
- Scans: **two lines of music that stand close are two**. Where no line down the page holds their
  staves together, they are no longer read as one, with half of the bars lost.
- Scans: **a line begins with the clef that is printed**, told by its shape: a tenor clef was now
  and then taken for an alto, or a treble for a bass, and the notes after it with it.
- Scans: **a line begins with the key that is printed**, told by its sharps or flats and how long a
  row they make: five flats were now and then read as three, and that line's notes with them.
- Scans: **plain notes over a long one are no longer triplets**. Bars that long notes filled passed
  for well read, whatever was read over them. In a guitar study all of the 646 notes are in their
  place, where 452 were.
- Scans: the clef and key of a bar whose upper hand begins late stand at its beginning, not after
  the wait.
- Scans: **a staff that lost a bar puts only its own line out**. The staves begin each line of music
  together, where one short of a bar was ahead of the others to the end of the page. In old music
  whose notes ring over the bar lines, such a staff no longer undoes that for the whole piece.
- Scans: **staves left out while they rest are told apart**. Many scores for voices or orchestra
  print only the staves that play. Each is given to its own part now, by its order, its brace and
  its clef, and the others rest. Two short lines are no longer taken for one of many staves. In a
  *Magnificat* for choir and organ 1,314 of 1,315 notes are in their place, where 1,189 were.
- Scans: **ties are ties again** in the bars that were read whole. The ones found on the page were
  dropped there, and many were written as slurs. A fugue has 100 of its 106 ties, where 78 were.
  A note tied over a bar line stays in its voice, so that the tie is drawn.
- Scans: on pages after the first, a metre that only the recognition worked out no longer says
  which bars are right, and the figure of a tuplet on one staff is no time signature.
- A score whose page head holds nothing but a space opens; it stopped with an error before.

## [1.4.0] - 2026-12-25

### Added

- A fifth **view of the beat**, the **polygon**: a figure with a side for each beat of the bar. A
  ball rolls along one side a beat and runs into the next on the click, which lights up; when the
  bar ends it is back in the corner it began in. Two beats go between two walls, one beat goes
  round a circle. On the Metronome page and behind the score, on the desktop and on Android.
- The **metronome behind the score**: large and pale behind the notes, ticking in the look chosen on
  the Metronome page. Its size is set in the arrow of the bottom bar's button, seen as it is chosen.
- Scans: **tuplets are read off the page**: a figure over a beam or in a bracket says which they
  are, and each bar is timed by them as a PDF's is. The recognition made them up where a bar
  seemed to want one, most often of three; a five read as a triplet and a bit is now a five.
  A bracket is followed from its figure to the hooks at its ends, and the notes in it are its own.
- Scans: **the pedal is read**: the release star is told by its petals and *Ped.* is looked for by
  its size, where the reader of words passed most of both by. Each goes to the note it stands
  under, however low, whether the page begins *Ped.* at its note or has it in the middle under it.
- Scans: **a small accidental over a note**, as an editor of old music sets it, is read: it is for
  that note alone, unless it is an ornament's.
- Scans: **rests are told by their shapes**: each is as long as its sign says, with its dots, and
  begins where it stands; those that were passed over are put in, and those that were made up are
  left out. A whole rest is as long as its bar.
- Scans: **notes that were passed over are put in**: a black head with a stem that no note was read
  at is one, as long as its beams, flags and dots say, or one more of the chord whose stem it is
  on. A black note that was read where the page has no head is left out.
- Scans: **accents, tenutos, wedges and hats are told by their shapes**, each at the note it stands
  by, and trills and fermatas are found where the recognition passed them over. What it made up of
  them goes: a dot nobody printed, a fermata where a turn stands.
- Scans: **slurs are followed on the page**, from the chord under the one end to that under the
  other, over the end of a line or a page too. The recognition says of each note whether a slur
  begins or ends there and passes many by, long ones above all. A slur over two notes of one pitch
  is told from a tie, and a tie to the next page is kept.
- Scans: **fingerings are told from what looks like them**: a tuplet's figure, a staccatissimo's
  wedge under its note, a turn and a rest are no fingers. A digit close over a slur or at the tip
  of a stem is read, and one over the staff goes to its note however far under it that hangs.
- Scans: **ties hardly wider than a dot**, between notes that all but touch, are found.
- Scans: **a tie over the end of a line** is found by its two pieces, and a ledger line is no longer
  taken for a tie.
- Scans: **old music whose bar lines stand between the staves only**: a note that rings on over
  one is a single note, as printed, from one page to the next too, instead of being cut there with
  all after it too early. Where a note of every staff rings on and no line is drawn, the bars are
  told apart all the same.
- Scans: **a tuplet has the figure the page prints**, and none where it prints none. Six notes under
  a 6 were written as two of three, and triplets left to be understood each got a 3.
- Scans: **turns, mordents and pralls are told apart** by their shapes on the page. A turn was
  written as the inverted one, a mordent was lost, and a prall became a trill.
- Scans: **a bar of rest is one**: the whole rest a page prints in an empty bar of any metre was
  written as a half rest in 2/4 and as a dotted one in 3/4 and 6/8.
- Scans: the **endings of a repeat** are read: the brackets over the music and their numbers, also
  where one goes on over the next line of music. Those the recognition made up elsewhere are gone.
- Scans: **what is printed on a page can be asked for without its notes being read**
  (`omr_worker.printed_on`): each word with its place, size and whether it is bold, and the five
  lines of each staff, in millimetres, as a PDF's own page has them.
- Scans: **a tremolo between two half notes is read** by the beams that join them, and lasts as long
  as one of them: read as two half notes, its bar came out twice as long as it is.
- Scans: **the words that are sung are read**: each syllable goes to its own note, in as many verses
  as are printed, with its hyphens, the lines it is held by, and two words on one note joined.
- A page quality tool (`tools/fidelity/page_quality.py`) counts, for the default layout of a
  score, the things whose ink collides, the ink off the paper and the lines of music.
- An index of the 342 engraver faults the library's makers recorded (`tests/fixtures/defects/`),
  grouped, with duplicates marked, as the list to turn into small test files.
- A census tool (`tools/census/constructs.py`) counts every command, override and setting
  in the corpora's LilyPond files and what the parser says of each, to guide engraver work.
- The accuracy tools can score the **share of clean notes** (`tools/accuracy/clean_notes.py`):
  the notes read with pitch, rhythm, slurs, ties, articulations, fingering and dynamic all
  right, the number the music library quotes.
- An **accuracy table** (`tools/accuracy/benchmark_table.py`) prints four corpora (Mutopia train
  and train2, synthetic, Kallimacheia) by notes and every kind of mark, each cell the share
  before and now, with the count of cells at 100 %.
- A **scoreboard** (`tools/accuracy/scoreboard.py`) reads every benchmark corpus, clean
  and damaged, and prints one table with one row each, to be saved with each change to the
  reader.
- The accuracy tools can **turn the benchmark's clean PDFs into scans of known damage**
  (`tools/accuracy/scan_damage.py`: tilt, blur, noise, speckles, at a chosen resolution and
  seed), so the reader is measured on tilted and blurred pages whose right answer is known.
- A PDF imported from its own signs **keeps its page**: the sheet and staff size, the
  margins, where each line and page begins, how far each line is indented and from the top, and
  where each bar line stood.
- A PDF's **title, composer, tempo with its metronome mark, words at notes and lyrics** are
  read from its text: lyrics keep their hyphens and extenders, and bar numbers, page numbers
  and footers are left out.
- A PDF's **articulations, dynamics, hairpins, fingerings, pedal signs and octave signs**
  are read from its signs: each is given to the note it stands at, and notes under an 8va or
  15ma sound where they should.
- A PDF's **ties, slurs, tuplets and grace notes** are read from its signs too: curves
  are joined to the notes they join, a tuplet's number (or a beamed three, five or seven that
  alone fills the bar) shortens its notes, and small notes become grace notes. Note heads far
  from the staff without a ledger line (the note of a tempo mark) are no longer taken for
  notes, and an octave clef's small 8 is found when it is set in a text font.
- A **PDF made by a notation program is imported from its own signs**, in about a second a page
  where reading it as a picture took minutes: bars, voices, pitches, clefs, keys, times and
  repeats come straight from the file, and no recognition engine is needed. Scans, and files
  whose signs cannot be read as music, go to the engine as before. On the 20 benchmark pieces
  the notes read right come to 92% by pitch (LilyPond 2.8 to 2.26 files alike).
- A PDF's **own symbols are read**: the music characters of its embedded fonts (named by fitting
  each character's box to its font's glyphs), its words with their faces, and its lines, boxes
  and curves, into a page of symbols. First step of reading born-digital PDFs without a picture.
- A **preface** set as a `\bookpart` of words alone takes pages of its own, a `\pageBreak`
  between its markups starting the next one, and the scores after it form the next part.
  A boxed column (`\box \column`) is framed, its `\justify-line` lines are spread over the
  `line-width` set for them, horizontal `\draw-line` rules are drawn, and
  `\unless \on-first-page-of-part` keeps footer text off a part's first page.
- A **picture** in a markup under or between the music (`\image #Y #16 "file.png"`) is drawn.
- `\omit TupletNumber` and `TupletBracket` hide them; `\tupletUp`, `\tupletDown` and their
  `direction` overrides put them above or below.
- `\once \stemUp` and `\once \stemDown` set the stem of the next note alone.
- A single note draws every fingering written after it (`c4-1-3`), not only the first.
- `\dynamicUp`, `\dynamicDown`, `^\<` and `_\<` put hairpins (and marks under `\dynamicUp`) where asked.
- `^(` and `_(` put their slur over or under the notes.
- An articulation written with `^` or `_` stands over or under its note whichever way the stem goes.
- `\tweak duration-log` before a note of a chord gives it an open head, as on the held notes of a tremolo.
- A start repeat sign written at the very beginning of a score (`\bar ".|:"`) is drawn; it was dropped when no repeat started later in the music. A score's own `\layout { indent = … short-indent = … }` sets that score's indents, and the old bar names `"|:"`, `":|"` and `":|:"` read as repeat signs.
- A file's own **footer** sets the items of one `\fill-line` level with one another, in bold or
  italic where it asks, keeps a block to every page but the first (`\unless \on-first-page`),
  and is raised as a whole by `\raise`.
- A file that **places its own lines of music** (`line-break-system-details` with a `Y-offset`)
  is set as LilyPond sets it: the header hangs from the top margin, lowered as `\lower` asks,
  the footer stands on the bottom margin, and words at notes take LilyPond's text size.
- `\tweak extra-offset` moves a **dynamic** from where it would stand.
- A line of words opening with `\hspace` is **indented** that much.
- **Words side by side** are set as they are written: a `\fill-line` or `\line` of columns,
  rules (`\draw-line`), `\hspace`, `\raise`, bow signs (`\musicglyph`) and words, such as a
  heading in two languages with a legend of signs under each. `\fill-line { \null "…" }` sets
  its words flush right. A lone `\vspace` moves what follows, up or down.
- The silent command `\euterpes-space "n"`, written between scores and markups, adds `n` staff
  spaces there, or takes them if negative, on Euterpes' page only; LilyPond's page does not move.
- `\laissezVibrer` and `\repeatTie` are drawn, as short ties after and before their notes.
- A score of one staff written `\with { \magnifyStaff #5/7 }` is set that much smaller than the
  other scores of its file, as a book's bowing exercises over an étude are.

### Changed

- **Scans are read with homr 1.0**, on the desktop and on Android, in place of 0.7.1. Where a bar
  it read adds up on every staff, that bar is kept as it was read; the rest is mended from the
  page as before, and the clefs, keys and metres are always the page's. On eight old prints that
  nobody had tuned anything to (3,606 notes), 99.7 % of the notes have the right pitch, 99.5 %
  the right length too and 99.3 % the right place, where version 1.3.0 had 93.3, 80.1 and 78.3 %.
  On twenty clean scans (12,495 notes) it is 97.8, 96.9 and 96.1 %, where 1.3.0 had 89.8, 87.7 and
  85.7 %; on 24 pieces kept aside and read once (19,598 notes), 92.1, 91.5 and 90.4 %, where 1.3.0
  had 83.2, 76.6 and 75.0 %. The About window says that the program uses homr, as its licence asks. A new homr is
  taken in by hand, after measuring, so Dependabot leaves it alone.
- **A scanned page is read in about two thirds of the time**, and on Android in half: a page of
  thirteen lines took 205 s on the emulator and takes 94 s. A staff's lines are measured once and
  not for each reader anew, a page's ink is looked at once for all its fingerings, and the
  triangles a bent staff is straightened by are asked all at once. Not a letter of what is read
  changes. The ring that turns while a page is read on Android turns by steps: drawn anew for each
  frame, it took from the reading the processors it needed.
- Android: **a scanned score is readable on a phone**. Its lines, measured for a sheet of paper,
  were squeezed into the phone's narrow strip until notes stood on their clef; there they are
  now broken and spaced for the strip. On a tablet, and on paper, they stand as the page has them.
- The rules of **where a beam lies, how long a stem is and which notes the metre joins** are written
  anew, from what LilyPond 2.26 does with thousands of small test scores and not from its source,
  which the two files before them followed. Beams of like and mixed values, of chords, of grace
  notes and over two staves lie where LilyPond lays them; a beam also keeps off the notes of
  another voice whose stems go through it. In the reference pieces three beams move, by half a
  staff space at the most.
- The reference drawings of the five test pieces, and the minuet's constant-speed reference, are
  today's: tenuto lines, dots and accents on LilyPond's side of the note, ties and slurs as they
  are now shaped, a clef change before its bar line, the larger tempo mark, and no bar number
  where a line begins inside a cadenza. Set side by side with those of 23 December and approved by
  the owner: the notes are the same, and no place along the line moved in the constant-speed
  layout.
- **No file of yours is opened by Pillow any more.** A picture's resolution is read from its
  header by Euterpes itself (PNG, JPEG, BMP and TIFF), and the pages of a TIFF file are taken
  apart by OpenCV, in the reader's own process and a page at a time, where the program opened
  the file with Pillow. A test keeps it so. Pillow itself is 13.0.0, which mends the faults known
  in 12.3.0; the security check passes over a single one, in a part of Pillow that nothing here
  calls and that no version mends yet.
  A TIFF file that is cut off is read up to its last whole page; one packed
  with LZMA or WebP, which OpenCV does not unpack, is no longer read. On Android a picture is
  still opened by Pillow 11.0.0, the newest that Chaquopy has.
- Dependencies: **Rational Web 0.7.0a1** builds the website, which is rebuilt with it (six pages
  were behind their documentation); RapidOCR 3.10.1, whose three models are the very files of
  3.10.0; hypothesis 6.177.1, ruff 0.17.8, mypy 2.5.0, markdown-it-py 4.4.0 and piper-tts 1.9.2; the
  Play workflow's cache action is the CI's. Five files are formatted and four typed as the new
  ruff and mypy ask.
- A scanned page, too, says where it prints its dots, accents, fermatas, ornaments and fingerings
  where LilyPond would set them elsewhere, and they are drawn there.
- A page read from a PDF says where it prints its accents, trills, other marks, fingerings and
  dynamics, where LilyPond would set them elsewhere (`\tweak extra-offset`), and they are drawn
  there. Such a setting on a mark or a fingering, by hand, is followed too.
- Where a file places its own lines, beams give way to the accidentals, the grace notes and the
  notes and stems of another voice between their own, grace notes have LilyPond's stems, beams and
  slurs, and a staccato, a wedge or a line touched by a tie goes past it, all as LilyPond does it.
- Arpeggios may have an arrow, a bracket or a parenthesis (`\arpeggioArrowUp`,
  `\arpeggioBracket` and their like) or run through both staves (`connectArpeggios`). Where a file
  places its own lines they are drawn as LilyPond draws them, they are heard so, and they come
  through MusicXML and from a page.
- When a page is read, its words are taken to be as wide as their letters: thin ones are no longer
  thought to meet what stands beside them, which moved a whole line of music by a millimetre.
- A text that ends in the middle of a slur's name (`c'\=`) is read like any other unfinished one.
- Scans of old, hand-engraved prints read much better. A worn accidental is told by the page's
  others, and one that fills in or breaks is no longer a rest. Stems that lean are followed to
  their beams, and one that stops at an inner beam to the outer one.
- Scans: a time signature is told by all staves of its line together, and stands where it is
  printed: half of a C is no rest, and each line of music has its own. Two threes under one beam
  need no figure where the metre says so. Nothing within a clef is a rest or a grace note.
- Scans: a tempo in the middle of a piece no longer begins a new one, which hid all the music after
  it. Letters of words, breath marks and slurs' ends are no longer taken for signs of the music.
- The dynamics ***fz*, *rfz*, *sfp*, *sp* and *spp* are drawn**: a file could have them and
  nothing was shown.
- In a file that places its lines of music, **the marks under a slur stand where LilyPond has
  them**: a trill, a segno or the ring of an open note past the slur, an accent, a mordent, a bow
  or a fingering past it only where it would run through them. A fermata stands clear of all that
  is on its staff there, slurs, ties and the other voice's notes.
- Sung words between two staves stand where LilyPond sets them, in files that place their own
  lines: as near their notes as the ink allows, and never pushed past the staff below them.
- PDFs and scans: words are read with the room their page leaves them, to their own notes and to
  the next staff, from every line of the song and not only its quietest.
- **Slurs and ties curve to the side the page prints them.** PDFs and scans are read with the side
  of each, also from `placement` in MusicXML files, and the file says it (`^(`, `_~`) only where
  the program or LilyPond would have chosen the other.
- In a file that places its own lines, ties have the shape and the place LilyPond gives them. They
  go over their heads or lie beside them as the lines of the staff leave room, start past stems,
  flags and dots, the outer two of a chord are alike, and all are as thick as LilyPond's.
- Scans: a tempo mark stands where the page has it, as large as it prints it, and the last words of
  a page no longer stand 2 to 4 mm too high.
- **Scans: rests stand as high as they are printed**, as those of two voices on a staff do.
- **The key and time signatures stand as far from the clef as the page prints them**, where that is
  not the usual room, with `Score.Clef.space-alist.key-signature` in the file, which the program
  now reads and draws as LilyPond does.
- Scans: the note of a metronome mark close over the staff ("♩ = 60") is no longer read as a note
  of the music under it.
- A second piece on a page whose lines may not break by themselves (`\autoPageBreaksOff`) no longer
  runs off the paper.
- **Chords written by name on a staff** (`\new Staff \chordmode { c1 g:7 d:m7/c }`) sound and
  show the notes LilyPond gives them, checked with 200 sorts of chord. They were left out, and
  the music after them began too early.
- **Music functions a file writes for itself** in LilyPond code
  (`trip = #(define-music-function (music) (ly:music?) #{ \tuplet 3/2 $music #})`) are followed:
  a call is read as what it stands for, with what it is given in its place. So are commands given
  in part (`trip = \tuplet 3/2 \etc`).
- `\partCombine`, `\partCombineUp` and `\partCombineDown`, `\parallelMusic one,two`, names with
  hyphens there, and `\repeat unfold #3` are read; the first ones lost their music.
- **Lyrics with more in them than words** are sung as LilyPond sings them: `\repeat unfold` and
  `\repeat volta` with their endings, a second line beside a part of the first
  (`<< { ... } \new Lyrics { ... } >>`), `\markup` as a syllable, `\set ignoreMelismata`, tuplets
  and `\time`. Their commands were sung as if they were words, and moved all that came after them.
- The end of a slur or a beam among grace notes ends what a syllable is held over, as it does in
  LilyPond.
- **The bars after a second ending are where LilyPond has them.** When the repeated part ends within
  a bar, each ending goes on from the same place in it, and a first ending that leaves its bar
  short ends it there; every bar line after such a repeat stood wrong before.
- Music that follows a staff in the same braces is written on that staff, not on a new one, and a
  `\change Staff` to a staff there is none of changes nothing, where it made one.
- PDFs, and MusicXML files that tell the places of their marks: a tempo mark ("Allegro vivace.",
  "♩ = 63") stands where the page has it and is as large, with `Score.MetronomeMark.font-size` and
  `extra-offset` in the file, which the program now reads and draws as LilyPond does.
- **Tempo marks clear the notes letter by letter.** A high note between two words no longer lifts
  the whole mark, and brackets hang under their line as far as LilyPond's.
- **More ways of writing read right**, each of which lost a note or moved the music after it:
  `# 1` with a space, `\ottava -1` without `#`, `\=1(`, `c4 .`, `c4 : 16`, brackets and quotes in
  Scheme code, and tremolos with a command between their notes (`\stemUp`, `\ottava`).
- **Quarter tones** (`cih`, `eeseh`, `cqs`, `dosd` and those of the other languages) are shown and
  played as the note of their line that is nearest, where they were left out; files that include
  `arabic.ly` are read, too.
- Notes written in a line of dynamics to say when a mark comes are no longer drawn on the staff,
  and `\section` ends its bar with a double line.
- **Short beams point the way LilyPond points them.** In "dotted eighth, sixteenth, eighth" the
  sixteenth's own beam points back at the dotted note instead of on at the eighth, and likewise in
  tuplets, in every metre and among grace notes, whose shorter values had no beams of their own.
- Beams are painted in one piece: they showed small steps where the parts of their notes meet.
- PDFs and scans: a footer's line that hangs over the edges of the music, or stands a little off its
  middle, keeps its place.
- PDFs and scans: **the words of a song stand where the page has them**. The words under a staff keep
  clear of slurs and low notes as one line, together with their hyphens, as LilyPond sets them, and
  the room a page leaves there is read, written as LilyPond's own setting
  (`nonstaff-relatedstaff-spacing.padding`) and kept.
- PDFs and scans: header and footer lines whose parts differ in size, style or spacing keep them.
- Exported PDFs draw words at their exact size: small print came out 1 to 3 % too wide or narrow.
- In files with lines of their own, a clef that changes inside a bar stands a space before its notes.
- **`\unfoldRepeats` writes out the repeats kept in a name**, too, or those of the kinds it names,
  so a score made to be heard has all its bars. `\volta 2 { ... }` and `\unfolded { ... }` stand
  in the passes they are for, and endings that name their passes (`\volta 1,3`) are played, and
  labelled over the staff, for those.
- **`\tag`, `\keepWithTag` and `\removeWithTag` choose the music**: what a score leaves out by its
  tags is not shown, where every version of a passage stood one after another before.
- **Everything a name can be given** in the text is read as LilyPond reads it: a setting, a mark
  with a look of its own, a number, a word, a whole `\score`, `\layout`, `\header` or `\with`.
  A file that began by naming a setting, such as the words of a *rit.*, came out empty; that
  score is now the one it writes. Names in quotes or with a dot in them are read too.
- **LilyPond's functions take what they take and no more**: after `\footnote`, `\parenthesize`,
  `\pitchedTrill`, `\bendAfter` and some eighty others, the notes stay where they are written.
  The signs these ask for are not drawn yet; `\finger "5-4"` is.
- In a file that places its own lines, slurs have the shape and the place LilyPond gives them. They
  start by the heads or the stems, bow as far as the notes under them ask, go round dots, dashes,
  accidentals, ties, tuplets' figures and shorter slurs, keep off the lines of the staff, and are as
  thick as LilyPond's. The dynamics under them stand as near as it sets them.
- There, the stems under a beam whose highest note is as far from the middle line as its lowest
  point the way LilyPond turns them.
- Imported scans, PDFs and MusicXML files keep **the side a tuplet's figure is on**, over its notes
  or under them. Where nothing says it, the figure goes where LilyPond puts it: to the side of most
  of its stems, or to the side of its voice where a staff has two.
- Scans: **the hyphens between syllables are read** wherever they stand: alone in a wide room, at
  the end of a line of music, or where a bar line crosses them. So is **the line after a syllable
  held over several notes**. Words that came out in pieces are whole words again.
- PDFs and scans: **footers with several texts in a row** ("Mutopia | Typeset using … / Project |
  Placed in the public domain …") keep each text where it stands, instead of one after another.
  A PDF's words in white, which nobody sees, are left out.
- PDF export and the page view set **sung text as LilyPond does** in files with a page of their
  own: a syllable held over several notes begins at the first of them, hyphens repeat over a wide
  gap, and the line of a held syllable ends where its last note does.
- They set **triplets and other tuplets as LilyPond does** there too: the figure and the bracket
  slope with the notes, keep clear of them and of the staff, and stand on the side most stems are.
- **A beam between notes far apart**, or whose stems were turned by hand both ways, is drawn
  between them. The directions given to such notes were ignored.
- PDFs: **the words at the notes keep their size, their look and their place**, and a title or a
  composer of several lines keeps how each line is set, in scans too.
- PDFs made with **LilyPond's Cairo output**, or printed to a new PDF from a viewer on Linux, are
  read as the first ones are; before, they were not taken for music at all.
- PDFs with **two pages on each sheet** are read page by page, and come out as pages of that size.
- PDFs: short exercises set two in a row no longer take words of the title, or signs of the one
  beside them, for their own.
- PDFs: signatures that LilyPond sets after another staff's grace notes are read, and with them the
  right pitches; a new key before grace notes keeps its last sharp or flat.
- PDFs: a trill or another sign over the number of a finger belongs to the left hand's note under
  both, and no longer to the right hand's.
- PDFs: the one dot after two notes of the same pitch side by side may be one note's alone, a
  second dot far over the staff is no longer lost, and eleven notes may stand for twelve.
- PDFs: a voice that sings a single word keeps it, and three remarks under a line of quick notes no
  longer become lyrics.
- PDFs: a short note with a flag keeps the strokes of its tremolo, and the thick last bar line of
  small staves is read where it is drawn as a box.
- PDFs and MusicXML: a tremolo between two notes whose second one is missing no longer stops the
  whole import, and `\appoggiatura` of several notes with a slur among them stays one command.
- Imported scans keep **where dynamics, hairpins and the words at the notes stand and how the words
  look**: their size, bold or italic, as far from the staff as on the page. MusicXML files that
  say it are read so too.
- Scans: **the title, the composer and the other lines over the music are told by where they
  stand** and by their size, not by their words alone, line by line where a field has several, and
  the running head at the top of the page goes to the page's header.
- Scans: long slurs that nobody printed, drawn from one voice into another that rests there, are
  gone, and a page whose staves are cut off at an edge no longer loses its layout.
- PDF export and the page view set **words over and under the staff as near to the notes as
  LilyPond does**, by the shapes of their letters, in files with a page of their own. A line that
  ends at the edge of the page has no warning of the next clef or key past it.
- A tempo such as *Sehr langsam. ♩ = 63.*, with a stop after the number, is read as one.
- Scans: **an accidental that a slur, a rest or another sign runs into** is read. The end of a
  slur, a stem, a flag, a letter of a dynamic or a bar line close before a note is no accidental
  any more, and no accidental is lost behind the heads of another voice.
- Scans: **a note has as many dots as stand beside it**, and never those of a voice further off. A
  black head is no whole note, the sign of a rest is no note, and what flags, slurs, sharps and
  bar lines close off between them is no half note.
- Scans: **notes go to the hand and the voice on whose staff and stem they stand**, and those that
  were made up beside the head of another note, or at a beam, are left out. An accidental holds for
  the same note right beside it in another voice too. Two notes a step apart on one stem begin
  together, and a whole note that touches the half note under it is read.
- Imported scans: **a change of key in the middle of a line stays there**; it is no longer moved to
  the first bar.
- PDF export and the page view set **a changed clef, key or time and what a line begins with as
  LilyPond does** in files with a page of their own: a clef stands before the bar line it takes
  effect at, repeat signs at the beginning of a line keep their room, and ties and slurs that go
  on from the line before begin beside the last sign there.
- Imported scans and PDFs keep **the side of the staff that accents, staccato dots, fermatas and
  ornaments are printed on**. MusicXML files that are exported say it too.
- PDFs of **orchestral parts**: rests of more than ten bars are read, with the changes of key, clef
  and time that stand before them, and so is a drum's staff of one line inside a score.
- PDFs of **worksheets and articles**: empty bars to write in, blanks, one-line rhythms and lines
  of text between the examples are kept.
- PDFs: a book of pieces that print no time signature begins a new piece at each heading, and in
  music without one a bar lasts as long as its notes, with no triplet that is not marked.
- PDFs: accents midway between the staves of a piano go to the right hand's note, and a flat or
  sharp written over a note by the editor no longer changes the key.
- PDFs: the notes in the tempo of a swing piece are no part of the music, an ending keeps its
  number under a chord name, and words in a font with wide letters are no longer broken in two.
- PDFs: **cues** printed in small notes are played in time, not squeezed in as grace notes; words
  and pauses over a long rest stay on it; a tie that goes on into a second ending is kept.
- PDFs of pages set **across the sheet** (LilyPond's landscape) are read; before, they were not
  taken for music at all.
- PDFs: framed names over a bar (*Trio*, *Verse 2*) are rehearsal marks with their frame, a new
  study with its heading and metre begins a new piece, and `*Ped.` is one change of the pedal.
- PDFs: a tremolo of two notes stays one when its stems are turned, whole notes of which only
  one is dotted are two voices, and drums on one line are read with bar lines of any height.
- PDFs whose staff lines are drawn bar by bar are read, and the name of a drum at the left of its
  staff is no word of the music.
- MusicXML: a cadenza of one long note stays one bar, and a note held over a bar line keeps that
  line, when a score is saved and opened again.
- Imported scans: **bar lines stand where the page has them**, and the notes that ring under a
  chord take their own widths; a bar's ends are measured on the page and no longer guessed from
  its notes. A repeat's beginning, too, is placed by its dots.
- Imported scans keep **the names before the staves**, the whole one before the first line and the
  short one before the others; the instrument that plays them is chosen by the name. A name that
  stands before one line only, such as that of a ground bass, is not repeated at every line.
- Imported scans keep the size, slant and weight of **lyrics and verse numbers**, and more of the
  headers and footers, web addresses included.
- **Dots of dotted notes stand where LilyPond sets them** in files with a page of their own: in
  one column at the right of a chord, each in the space beside its head.
- A note that a long rest shares a moment with no longer stops a page from being drawn.
- PDFs of **orchestra, choir and chamber scores**: the instruments have their names, short names
  and groups, and those that transpose their own keys. A staff that is left out of a line while it
  rests goes on in its own place when it comes back, and a solo part on a smaller staff is read.
- PDFs of **songs and exercises, several on a page**: each piece has its own heading, and the
  remarks and the further verses around it are kept as text.
- PDFs of **guitar music**: tablature and the frames of chords are left out, the number of a string
  is no finger, and the names of chords stand over their notes.
- PDFs: **slurs and ties in dashes or dots** are one curve each. Lines of dashes after a word such
  as *rit.*, trill lines, ties that only begin or only end, breath marks, *segno*, *coda* and
  rehearsal letters are read.
- PDFs: **tuplets inside tuplets**, figures such as `7:4`, long runs, tremolos of every length,
  breves and longas, four voices on a staff, notes on long ledger lines, and a voice that begins in
  the middle of a bar are read as they are printed.
- PDFs: in a bar longer than a whole note, **a whole rest beside other notes** lasts a whole note
  and not the bar.
- PDFs: **fingers stacked between two staves** go to one chord, and fingers in crowded chords each
  to their own note.
- PDFs: **an octave sign that goes on over the end of a line** keeps its notes in their octave on
  the next one, whichever side of the staff it stands on.
- PDFs: music printed **without a time signature or without bar lines** is written so too, and
  each line of it keeps its voices apart.
- PDFs of **beginners' books**: the heads with the name of their note in them are notes.
- PDFs: a remark that goes on in italics or with a raised "3rd" is one text, and the name of a
  variation over the clef is a mark and no title.
- PDFs: **turned pages** and miniature scores are read.
- Scans: **more fingerings are found**: on a bracket or a slur, whose thin line is taken out of the
  digit first; small ones whose strokes nearly close; one beside its note's stem, beside a flat or
  a mordent, and one printed against the figure of a tuplet. The numbers of pages and bars, a
  metre's digits, the figures of tuplets, an eighth rest and the stem of a grace note are no
  fingers: they are lighter or larger than the page's fingerings, or stand where none does.
- Such files show **dynamics, hairpins and the marks at notes where LilyPond sets them**: a
  hairpin and the dynamics at its ends on one line, as near the staff as its ink lets them, and
  dots, dashes, accents, fermatas and fingerings stacked in LilyPond's order. A page that sets
  its dynamics elsewhere, such as midway between the two staves of a piano, keeps them there
  (`DynamicLineSpanner.Y-offset`).
- Imported pages: a hairpin that ends while its voice holds a note **ends there**; it used to go
  on to the end of the music. An accidental printed as a reminder is kept inside a chord too.
- Two notes of one name with different accidentals in a chord stand side by side.
- Imported pages: **bar lines, double bars and repeat signs stand where the page has them**; a
  repeat sign in the middle of a line stood up to two millimetres to the right of its place.
- Scans: **a beat or a bar said once more by a sign is written out**: slashes after a beat, a slash
  between two dots in an empty bar, and the two slashes over a bar line that stand for two bars
  each become the notes they stand for. They were read as rests, bar lines or changes of metre, and
  every note after them stood in the wrong place.
- Scans: **bar lines that lean are found**: on a coarse picture of a page a little askew a bar line
  steps aside on its way down, and it was taken for no line at all. The two thick strokes that end
  a piece in French prints are a final bar line, not a double one.
- Scans: **notes and rests begin where they stand**: what stands over each other begins together,
  whichever voice it was read in, and what stands apart does not. A bar in which the recognition
  joined the wrong notes had all that followed too early or too late.
- Scans: **heads that touch are told apart**: a half note beside a black one, the notes of two
  voices a third apart, and a chord whose stem is thin or runs into a rest or a short line. A gap
  that beams and staff lines close off is no half note.
- Scans: **notes far over or under their staff** are read at their heads, up to fourteen spaces
  away, and a half note or a bar line that was passed over is put in. A piece of a clef, or the
  letter o of a text, is no longer taken for a note.
- Scans: a dot between the notes of two voices is the lower one's; triplets that go on without
  their figure are told by the notes of the other voice; and of two metres that look alike, a 3/4
  and a 9/4, the printed one is that which the bars fill.
- Imported PDFs and MusicXML files that place their notes: **headers, footers, names and bar
  numbers come out as the page has them**. Lines of a header or a footer keep their distances,
  their side and their size, a footer only the last page has is written so, a name on several
  lines stays on several lines, and a bar whose printed number is not the next in the count is
  given it (`\set Score.currentBarNumber`). A line breaks where the page breaks it even where a
  note of the top staff rings on into the next line.
- Such files show a **tempo mark as LilyPond sets it**: words in bold, the number plain and in
  brackets after them, and the beat as a small note.
- A bar that a cadenza of its own fills is not counted, as in LilyPond: the bar after it has the
  number it would have had without the cadenza.
- Scans: **music that prints no metre** has bars as long as the notes in them. They were cut or
  filled up to four quarters.
- Scans: **the pedal is read where its signs touch**: a release star printed against the next
  *Ped.* is told from it, and each sign goes to the note whose head it stands under the edge of.
- Scans: **the words of a page are read whole**: a line of words is read again by itself, without
  the bar line, the slur or the line of a held syllable that runs into its box, and no letter is
  cut in two where two boxes meet. Each letter keeps its own place, so that a syllable goes to its
  note where many stand close, and a small tie between two words on one note is written.
- Scans: **verses over the first staff** are read too, as where two voices on it sing apart. What
  is short for the player, a dynamic and a sign that looks like a letter are no syllables.
- Scans: **the lines over the music go where they belong**: a page's running head and number are no
  title, and a poet's name keeps the years under it. What the music is for (*Voice and Piano*,
  level with the names), the syllables of a hymn's lines (*8.7. 8.7. 8 8.7.*), a second line under
  the title and what the piece is called at the margin (*Aria*, *1. Prélude*) have fields of their
  own. A wide subtitle is no longer an instruction, and a tempo far over the staff is read.
- Imported PDFs and MusicXML files that place their notes: **stems, voices and rests come out as
  the page has them**. A stem that points the other way than LilyPond would turn it is written
  `\stemUp` or `\stemDown`, voices change sides (`\voiceOne`, `\voiceTwo`) where their stems do,
  and a rest set at another height is written there (`f'4\rest`). A voice that visits the other
  staff no longer turns the voices it finds there.
- Scans: **two dynamics printed close together are read as two**, as a *sfz* with a *pp* after it.
- Scans: **ties and slurs are told apart more often**: a slur is no longer made up of a tie whose
  end was not seen, a tie over a bar line is found when another voice moves in between, and a
  curve that the end of a line or of a page cuts in two is read as one. The bar of a letter, a
  ledger line through two heads and the steps of a staff line that leans are no curves.
- Scans: **hairpins are found where they are long and hardly open**, and one that goes on over the
  end of a line or of a page is one hairpin, with its second half as open as the first ended.
- Imported PDFs: **every note stands where the page has it**, along its line as well as on its
  staff, as those of a scan do: note heads within a millimetre of the print went from 53 in 100
  to 91.
- Imports: **lyrics come out as the page has them**: their size and weight, how far under the
  staff they stand and how far apart the verses are, in LilyPond's own words (`LyricText`,
  `nonstaff-relatedstaff-spacing` in `\context { \Lyrics … }`), which are read and drawn. A
  MusicXML file's own lyric font and heights are kept too.
- Imports: **bar numbers come out as the page has them**: a page that prints none gets none, and
  where they are printed, their size, weight, slant and place at the beginning of the line are
  kept, from PDFs and scans. The file says it in LilyPond's own words (`\override BarNumber`,
  `\omit BarNumber`), which are read and drawn, and a file that places its lines has its numbers
  where LilyPond sets them.
- Scans: every line over the music is measured, whatever it is, and its letters more exactly.
- Scans: **the title, the composer and the other lines over the music come out as printed**: how
  large they are, whether bold or slanted, and how high on the page is measured from their ink.
  The poet's name is kept, a line between the names of who made the music says what it is for,
  and the lines of a later page stand where that page has them, whatever its margin.
- Imports from PDFs: **the title, the composer and the other lines over the music come out as
  printed**, in their own size, weight, italics and height on the page, as plain LilyPond markup
  that LilyPond itself draws the same way. What is printed as LilyPond prints it is written plain.
  MusicXML files that say how their titles are set (MuseScore's do) are read so too.
- Engraving: in a file that places its own lines, **the titles stand as LilyPond sets them**: the
  sizes and weights of the title, the subtitles and the names, their rows, and the piece's name
  and opus over the music. What a field's own markup asks is drawn and kept: `\fontsize`, `\bold`,
  `\normal-weight`, `\italic`, `\raise`; and `top-markup-spacing`. A line of a page's header or
  footer written without braces keeps its size, its weight and the pages it is for.
- Engraving: **the brackets of first and second endings are drawn as LilyPond draws them**: their
  numbers in the music's own figures, clear of the notes, slurs and words under them, one height
  for endings that follow each other, open where the piece goes on. A tempo mark is as large as
  LilyPond's, stands nearer the staff, and keeps clear of slurs and brackets; rehearsal marks and
  text marks keep clear of all of them.
- Imports: **a rest of several bars stays one bar with its number**, from a PDF or a MusicXML file,
  as on the page: the file says `R1*12` once, under `\compressEmptyMeasures`. It was written as
  twelve bars. A thick bar and the old signs of a few bars are told apart. The bars stay apart
  where another part plays in them, or where the key, clef, metre or line changes. MusicXML files
  written by Euterpes say it too.
- **Marks over the bar lines are drawn as LilyPond draws them**: `\mark \default` and `\mark #5`
  with their letters or numbers, boxed or circled as the file asks, `\mark "Trio"`, a segno or a
  coda, `\textMark`, `\textEndMark`, `\sectionLabel`. They were left out, or set small over the
  next note. A segno and a coda written so are followed when the music is played, and the
  rehearsal marks, segnos and codas of a MusicXML file are read, and written.
- A Scheme vector such as `##(#t #t #f)` no longer makes the reader report errors after it.
- **Rests of several bars print as one, with their number**, where the file asks for it
  (`\compressMMRests`, `\compressEmptyMeasures`, `skipBars`): the thick bar, or the old signs of
  eight, four, two and one bars up to ten, as `MultiMeasureRest.expand-limit` says. At constant
  speed every bar is still drawn, so that the cursor keeps its pace.
- Scans of real paper, coarse and a little askew, are read far better (five pages of a printed
  flute method: notes with the right pitch from 90.8 to 98.3 %, notes invented from 65 to 8):
  - **bar lines are found where the staves slope across the page**, each measured against the
    staff where it stands; one at the very edge of the picture no longer costs the page all of its
    own, and the stem of a white note in the top space is none. A thick stroke is told by its own
    width, dirt between two strokes does not hide them, and a repeat of two thick strokes is one.
    A repeat that begins and ends in one bar has both its signs;
  - **a fermata over a bar line**, where a piece of a study ends, stays there: it went to a note
    of the next line, or was lost. A MusicXML file's own are kept too;
  - **breath marks** are told by the way a comma turns to the left, and nearly all are found;
  - notes seen far from their heads all along a line take them by their order and heights, a
    stretch of the line at a time, and two voices a step apart have each their own head;
  - a ring whose ink ran is no black head, a piece of one no rest, a digit on a head no fingering,
    what stands far from every staff no note, and a thick staff line no beam;
  - a line that begins with a clef nobody printed, where the scan is cut off, goes on in the one
    before it.
- Scans: **a head with a stem up and one down is a note of both voices**, and a dot goes to the
  head nearest to it.
- Accuracy: 20 more Mutopia pieces drawn at random (`train5`) and 20 composed (`synthetic4`), for the
  next first run.
- **Rests, beams and voices stand as LilyPond sets them.** A rest of an upper or a lower voice has
  LilyPond's height and moves only as far as the notes that begin with it need. A rest written at a
  pitch (`g'4\rest`) and one placed by `Rest.staff-position` stand there, and so do the ends of a
  beam that `Beam.positions` sets.
- `\voiceOne` to `\voiceFour` and `\oneVoice` undo the `\stemUp` or `\slurDown` before them, and
  `\stemNeutral` in a voice lets the pitch decide. Each `<< … \\ … >>` begins with voices of its
  own: what was set in the one before no longer runs on into it.
- A slur lies above as soon as one stem under it goes down, and the slur of a grace note below it.
- **PDFs that Euterpes made are read from their own signs**, nearly note for note: beams drawn in
  pieces, the notes of a third or a sixth (a PDF's text leaves out the second of two like heads
  close together), fingerings, the figures of tuplets and the clef with an 8 under it.
- PDFs: the number of bar 8 over a clef is no octave sign, and two heads a second apart that touch
  begin together, though the bar be short.
- **PDFs made with Sibelius are read from their own signs**, in seconds and without the scan reader:
  notes, slurs, dynamics, titles and the places of the lines. The fonts of Finale's older files have
  the same layout, and the signs of the newer standard (SMuFL) are known by their codes.
- PDFs: **a rest of several bars** drawn as one, with its number over it, is that many bars. **Parts
  printed one after another**, each under the title, are pieces to choose from by their names. A slur
  that comes over from the line before is told from the rest of a tie, bar numbers in italics over
  the clef are no words, and a tempo without a metronome mark is a tempo.
- **Each `\bookpart` has its own titles**, over the first of its scores, as LilyPond prints them:
  the file's header with the part's own fields in their place. The last part's title stood over the
  first part, and over the others none.
- Words in a file that places its own lines of music, as every scan does, are set as LilyPond sets
  them: lyrics, tempo marks, bar numbers, instrument names and words at notes have its sizes and
  its distances from the staff, and lyrics come nearer where the next staff is near. A line the
  file fixes is no longer broken in two for the width of its syllables.
- **Among several voices each voice's marks stand on its own side**, past its stems, as LilyPond
  sets them: the upper voice's dots, accents, fermatas and trills above, the lower voice's below,
  the fermata upside down. They used to run into each other between the voices, and two trills at
  once were printed one over the other. `_\fermata` and the like go below the note.
- **Ties stand where LilyPond puts them.** The ties of a chord bow outwards, a whole note's tie
  takes its side from the stem at its other end, and a tie starts over its head instead of far
  beside it. Ties and slurs are as thick as the music font asks, with round ends.
- **A voice that has the staff to itself in some bars** is one voice. Written with `\voiceOne` and
  `\oneVoice` by turns, as many files are, it was read as two, and a tie from one to the other was
  neither drawn nor held. Each note now keeps the number the voice has there.
- Scans, PDFs and MusicXML: a staff with a second voice in some bars is written with `\oneVoice` in
  the others, so there the stems follow the pitch, the rests stand in the middle and the slurs and
  marks go to their usual side. On twenty scans 96 % of the stems point as printed, where 80 % did.
- Scans: **the words sung find their notes more often**: a word that was read as one while its
  parts stand under several notes is parted among them, vowels sung on one note stay together,
  and a verse as evenly spaced as a sentence is told by how many notes it stands under.
- The list of recordings comes at once after a name is changed or a recording deleted: with sixty
  recordings of three minutes it took over a second each time.
- Scans: **the page's staves are measured where their lines are printed**, each followed along its
  five lines to its two ends, and every note is placed where its head is on the page. On twenty
  scans the share of signs within 1 mm of the page went from 30 to 63 %, of note heads to 78 %.
- **`\euterpes-places`**, a silent command beside `\euterpes-bars`: where the notes of a line stand
  inside its bars. A MusicXML file that says where its notes are (`default-x`) and a scan are
  written with it, and Euterpes prints the notes there; constant-speed spacing does not follow it.
- Euterpes starts a little faster (about a tenth of the work of starting): the exercises make their
  first music when they are first shown, and the reader of PDFs is loaded when a PDF is imported.
- Scans: the small tie under two words sung on one note, as in *la‿è*, is seen by its ink, not
  guessed from how close the words stand: the words come apart where it stands, and what it hid
  from the reader of words, a comma or a space, is read.
- **`\autoBreaksOff`** (also `\autoLineBreaksOff` and `\autoPageBreaksOff`) is read: from there
  lines and pages break only where the file breaks them, and a line kept on its page may reach
  into the bottom margin, as in LilyPond. Bars written into such a line later still begin another
  before its notes would touch. A scan or a PDF whose lines are all placed is written with it.
- Scans: the short lines that lead to a note far under or over its staff are no flags of it, and
  a note between two staves is on the staff they lead from, though the other one be nearer.
- Scans of old music with bar lines between the staves only: a note that **rings on through a whole
  bar** keeps both its bar lines. One was left out, and the staff and its words went on a bar early
  to the end of the piece.
- In a score set smaller than its page (`\magnifyStaff`, `layout-set-staff-size`), the places of lines
  and the room between lines and between staves count in the page's staff spaces, as in LilyPond.
- Scans: **triplets of chords** are recognised where only the beams show them, with no 3 printed, and
  so is a single bar of them that is then as long as the bars around it. The hook at the end of a
  tuplet's bracket is no longer taken for a 7.
- The words of a page, its head and its foot keep the page's size where a score sets its own staff
  size (`layout-set-staff-size`), as in LilyPond: they shrank with the staff.
- PDFs: a time signature printed twice in one place is read once (3/2, not 33/22).
- A dynamic or a hairpin printed over a staff stays over it when a PDF or an MEI file is imported,
  as it did from scans and MusicXML: it was written under the staff.
- Android: a scanned page is read in about half the time, with the very same reading (one page on
  the emulator: 78 seconds before, about 40 now). Small sums about shapes are done where they are
  asked for, and a step of the note reader is one call to the model library instead of dozens.
- The reference drawings of the Nocturne op. 9 no. 2, the Polonaise in F and the Prelude op. 3 no. 2
  follow the changes below: finger numbers of one size, stacked; a line that may end at a repeat
  sign inside a bar; *cresc.* and *dim.* as words.
- A photo or picture of a page that does not say its size is taken as a sheet of A4, so its
  lines of music stand on one page as in the picture, not spilt over a second one.
- A scanned line of music with a tempo mark over it stands where the page has it, not a few
  millimetres lower: its place is fitted once the words over it are settled.
- At constant speed, a score that places its lines by hand is set close together: its lines are
  broken anew there, and no longer sent to the places of the lines of the page.
- PDFs of a file with one score, or with none, keep its pages of words: those before a `\pageBreak`
  or in a `\bookpart` of their own were left out, and so were the words of a file with no music.
- A `\with-url` beside other words in a markup is a link on its own words; its address was printed.
- Scans: a metronome mark close over the staff is read: two staff lines were taken for its `=`.
- The accuracy tool counts metronome marks, and grace notes among the marks, with those a reading
  makes up.
- A markup with LilyPond's `\note {4.} #UP` is read whole: it ended at the note, and the music
  after it was lost. The note shows its own value, as does the beat of a tempo: a whole note or a
  sixteenth was drawn as a quarter.
- `up = #(set-octavation 1)`, an octave sign of old files kept in a variable, is read where the
  music calls it.
- Scans: the bar lines of a song's piano are read where the voice over it has its own.
- Each staff of a line stands at the distance the file sets for it (`alignment-distances`): the
  first distance was used for all, which pushed a song's piano staves apart, on scans above all.
- A hairpin printed above its staff is above it in what is read from a scan or a MusicXML file.
- Scans: a page with an empty bar and a tuplet's figure keeps all that is put right on it; a bar
  line that the scan broke is one; "dim. p" keeps its stop; a repeat after a double bar goes back
  to the beginning where nothing was repeated before; a tempo is taken for no poet's name, and
  music that nobody sings has none.
- A time signature that a MusicXML file hides and that changes nothing is not printed, and scores
  with the same `\time` in every bar open as fast as others.
- Scans are read faster: a digit that was read is not read again as a letter, and a search down the
  page for stems goes through it by columns.
- Scans: a dynamic with a finger's number beside it ("pp 3") is a dynamic, and no words too.
- Scans: **the figure of a tuplet that a slur or a finger's number runs through is read**: it is
  looked for at the middle of the beam, where it must stand, when its bar does not add up.
- Scans: **grace notes that were passed over are put in**, told by their small heads and stems.
- Scans: **each dynamic is read by itself**, by its letters on the page, and goes to the note it is
  printed at the middle of. One that was seen as a word or as another dynamic is now what it says.
- Scans: what stands between two lines of music belongs to **the line it is printed close to**, not
  to the nearer staff: words, dynamics and hairpins under low notes went to the line under them.
- Scans: words in a column are one text only where they share an edge or a middle, a word after a
  bar line goes to that bar, and *Primo* and *Secondo* go to the first note of their page.
- Scans: a short syllable, as *lu* or *o*, is sung, and what is short for the player, as *rit.*, is
  not. A staff that is sung on one page is sung on the next, with as many verses.
- Scans: a hairpin with little room before the next dynamic is read, and so is an octave sign whose
  hook was read as one of its letters.
- Scans: a repeat that begins a line of music is read, also where one ends the line before, and a
  note's stem beside a bar line does not make it another sign.
- Scans: a tuplet's figure goes to **the notes it is nearest to**, also from beyond their
  fingerings or under the line of music before. A 3 on a line of the staff was taken for a
  finger's.
- Scans: **two voices on one pitch, their heads side by side, are two notes**: they were read as
  three, one of them too long or too short, and their bar came out wrong.
- Scans: **each note of a chord is as short as the stem it is on says**: notes of two stems that
  were read as one voice, a quarter under a finger's number and a stem that starts at the other
  voice's head no longer have a wrong length, and the notes on one stem are one chord.
- Scans: **the poet's name**, at the left and level with the composer's, is in the header. It was
  written over the first note, and the tempo printed under it was lost in the same line.
- **A time signature written again is drawn again**, as LilyPond prints it at every `\time`, and
  one that a PDF or a scan prints again is written again.
- Scans: a double bar inside a bar is kept, and a repeat that no sign begins goes back to the
  double bar where its section begins. A plain bar line on the page stays plain where the
  recognition thought a repeat.
- PDF import: *Primo* and *Secondo* over a page after the first go to its first note.
- A tuplet of nothing but skips, as one that sets a dynamic at a triplet's second note, prints no
  figure and no bracket, as in LilyPond.
- Scans: a note or chord that was read twice, once beside its own head, is there once.
- Scans: where the figure of a tuplet was not read, its bar is no longer made to come out whole
  with tuplets nobody prints, as ten in the time of seven; it is timed by the other staff.
- Scans: a staff of which only a part was seen, as where a run of short notes covers its lines, is
  now followed to where its lines end on the page and read whole. Its other bars were lost before.
- Scans: a grace note no longer takes the place of a full-size note beside it that was missed, so
  that note is put in.
- Scans: a note may be ten spaces over or under its staff, no longer seven, and the notes under one
  beam are of one voice.
- Scans: **a bar that does not come out whole is timed by the voices that do**. One note missed or
  one length misread used to move everything after it; now the staves and voices that fill the bar
  say when each of its columns begins, what stands in a column begins with it, and the rest go on
  from the note before them. On generated pages, notes in their right place go from 83 to 90 %.
- Scans: a page that prints no time signature goes on in that of the page before it.
- Scans: **bars are written as the page times them**: what stands in one column begins together,
  and where a bar then comes out full, each note begins when it should and is in a voice of its
  own, a third one of a staff too. One length misread used to move all that came after it.
- Scans: a **time signature that changes in the middle of a line** is seen, and the bars after it
  are as long as it says, however many of them were read shorter.
- Scans: **a note that two voices share** has the length of its own stem in each, a quarter in one
  and a sixteenth in the other; beams close to the heads or beside an accidental all count.
- Scans: a note is the one its printed head stands for. The five lines of each staff are measured
  in the ink, so the line or space of a head is known to a hair, far over and under the staff as
  well, where the recogniser miscounts the ledger lines; each note of a chord has a head of its
  own, a second is two heads, and a note the recogniser saw astray takes the head left over at its
  place.
- Scans: a note is as short as the beams at its stem's end are many, counted on the page, and a
  black head with a bare stem is a quarter. The beams over chords are followed from the chord's own
  stem.
- Scans: sharps, flats, naturals, double sharps and double flats are read from the page by their
  shape and given to the head they stand at; with none printed, a note is altered as the key, the
  bar so far or a tie says. Double flats were hardly ever read before.
- The metronome's **bar and circle views follow the score's own bars** while it plays: over a waltz
  they showed the four beats set on the Metronome page.
- Android: the **metronome behind the score** too, set on the Metronome page with its size.
- A dense bar is timed about a quarter sooner, with the same answer.
- Scans are read **with about a third less work for the processor**, and a dense page sooner: the
  staves of a page, its words and its digits are read side by side, and a model that waits for its
  next step leaves the processors to the others. What is read stays the same to the letter.
- The accuracy table says why a piece could not be read, not only that it was not.
- Scans are read **from any folder on Windows**: with an accent or another script in the user's
  name (`José`, `Иван`), the recognition could not open its own pictures and every scan failed.
- Scans: a photo is turned the way the camera held it, clear paper is white instead of black, a
  camera's made-up 72 dots an inch no longer give a page metres wide, and every page of a TIFF is
  read, not only the first.
- **Scanned pages are read faster**: following stems and beams takes a small part of the time it did, and
  finding which of a page's marks touch each other a fraction on a full page. What is read is the
  same.
- Scans: **no page is lost without a word.** When a reader of a scan's pages breaks down, for want
  of memory as a rule, the page it was at is read once more by a reader alone; the pages no music
  was read from are named after the import (`unread_pages` with `convert --json`), and what was
  left unread on a page is in the log, whatever it is.
- When the reading of a PDF's own signs fails, the page is read as a picture instead.
- **A PDF is read about eight times faster**: a page of symbols answers once what every reader
  asks of it (its uprights, heads, flags, lines of text), things are looked up by where they
  stand, and the search for a bar's times stops at what another reading has already bettered. 123
  benchmark pieces read the same as before in 163 s, where they took 1,355.
- **Faults of the PDF reader found by a review** are fixed: signs inside a PDF's nested drawings
  and on cropped pages; two PDFs opened at one time; slurs after a repeated beat, octave signs
  after a repeated bar and repeats in two voices; a second metronome mark on a line and one for a
  breve; `3+2/8` and two metres side by side; an `8va` over a high note between two lines of
  music.
- LilyPond files: `\time` with a list of parts (`#'((3 2) . 8)`), `\compoundMeter` and `\tempo`
  with a `\breve` or a `\longa` are read.
- **The text of a PDF comes in like its page.** The poet, the instrument, the arranger, the
  metre and the catalogue number are told apart by the row and the side they stand in; a text
  over the music becomes one, its lines and italics kept; the running head, the footer and the
  page number are written as LilyPond's own `\paper` settings; accents and joined letters of
  fonts with tables of their own are right; a range of tempo (`44-52`) and accidentals that only
  remind are kept, and numbers of bars in italics are no longer words at notes.
- The page draws the poet, instrument, metre, arranger and third title line a file has, in the
  rows LilyPond sets them in, and the words of `oddHeaderMarkup`. A full-bar rest has no dot.
- **Signs that repeat the music before them** are read in PDFs: slashes for a beat, and the signs
  for one bar and for two become the notes that are played, with their slurs.
- **Lyrics of every voice** on a staff are kept when a PDF or a MusicXML file is imported, not only
  the upper voice's: each line of words is written for the voice that sings it, and one that passes
  from voice to voice stays one line. A slur of one voice holds no syllable of the other's.
  In a choir, words that stand over a staff are sung by it when its notes are the ones they are at.
- PDFs: a chord whose stem crosses the staves has its notes on each staff; ties that stand aside
  for another voice's notes; endings pushed high over the staff; headings that begin left of a
  line, and tempos at the top of a later page; bar numbers at the start of every line; a tuplet's
  figure over a fingering; the short line of a syllable held over one more note.
  A half note and the first note of a beam on one spot each keep their own head; a voice that falls
  silent with no rest printed is no longer stretched into a duplet the piece never numbers; notes
  printed partly over one another begin together; an instrument's name in several rows beside the
  first line is not taken for words of the next.
- LilyPond: a mark that a file makes for itself with `make-span-event` is read, and the marks
  written after it on the same note are no longer lost.
- PDFs made by **LilyPond before 2.4** (set by TeX) are read from their own signs and no longer as
  a scan: the old names of the signs are known, staff lines drawn as thin boxes are lines, and the
  numbers of their time signatures are read.
- PDFs: a held note past another voice's beam, a flagged grace note that crosses a beam and two
  voices with their stems on one line are each counted once and with their own beams, and a rest
  midway between two lines of music goes to the one it is set by.
- PDFs: a beam that passes **between the heads of a wide chord** is the other voice's, a tie to a
  note two voices share leads to its own voice, and a slur over the end of a page is no longer taken
  for a tie. A grace note under a metronome mark is kept, a tuplet's figure beside a word in another
  font is read, and a remark such as `dol. express.` in the piano of a song is not sung.
- PDFs of old music whose bar lines stand only between the staves: **a note that rings on over the
  bar line** is one long note, as printed, and where every staff rings over, the metre tells the bar
  line the page leaves out. There an accidental holds for its note and its repeats only, and a small
  accidental over a note (an editor's) is for that note alone.
- PDFs: an accidental that stands over another before a note is **no part of a key signature**, and
  a tie begins at the voice that plays nothing between its two notes.
- LilyPond: in `<< ... >>` outside a staff, **each part makes a staff of its own**, as LilyPond does,
  also when it is a `\new Voice`.
- PDFs: the **endings of a repeat** (the brackets with `1.` and `2.`) are read, so the music repeats
  as it is printed; they were left out before, and their numbers could be taken for fingerings.
- PDFs: **tuplets with rests**, tuplets whose figure stands between two systems, and dotted notes
  with a tremolo's strokes that stand for triplets are timed right, and a bar that adds up as it is
  printed is never taken for tuplets with no figure. Dots shared by two voices go to the chord they
  are enough for, a tie keeps its note's pitch, and grace notes beside a second stay grace notes.
- PDFs of songs: a dynamic or hairpin **under the words** is the next staff's and not the singer's,
  and a slur over notes sung each on its own syllable is kept as a phrasing slur, so no syllable is
  lost. A time signature set smaller than its staff is read.
- PDFs: a dynamic, hairpin, word, pedal or fingering **between two lines of music** goes to the notes
  whose ink it is nearest to, not to the line whose staff is. Hairpins as short as half a staff space
  and slurs that only begin or end at a line's edge are read, and a tuplet's bracket takes the notes
  from its one end to the other, rests and lone flags among them. Pedal signs go to the music over
  them, tempos to the music under them, and a text printed under the last line is left out.
- PDFs: an octave sign between two staves is for **the notes its hook turns to**. A slur cut by a
  line's end goes on in the very next line only, or over it whole, and a note that an octave chord
  shares with a second voice is kept in both.
- Files with `\set Score.repeatCommands` get their **repeat signs and endings**, a whole-bar rest
  counts the bars of its own metre (`R4*5` in 5/4 is one bar), and `((` opens one slur.
- PDFs of old music: **bar lines printed only between the staves** are read, and the short staves
  with the old clefs before the first system (incipits) and the range of each voice before its clef
  are no longer read as music.
- PDFs: the bracket of a tuplet between two staves **belongs to the notes its hooks turn to**, a
  natural right before a sharp is half of one sign, and an octave sign ends where its line does.
- PDFs: **two words sung on one note** (`se‿un`) and words with an apostrophe from another font are
  one syllable, and their line is read as lyrics. A silence for which the page prints no rest is
  written as one that shows nothing.
- LilyPond: `\hide Rest`, `\omit MultiMeasureRest` and their long forms hide rests,
  `\RemoveEmptyStaffContext` hides empty staves as in old files, and `\lyricmode { \lyricsto "tune"
  ... }` sings to that voice instead of showing its name as a syllable.
- The accuracy table has a column for rests and two new rows, `train3` (20 Mutopia pieces drawn at
  random) and `synthetic2`: music composed at random by `tools/accuracy/make_synthetic.py`, which
  makes new pieces from each new seed.
- PDFs made by a music program: **notes are timed by the columns they stand in, across all the
  staves**, so voices with unprinted rests, late entries and three voices on a staff keep their place.
  A piece printed with no bar lines and no time signature is read in the metre its lines tell; a
  second on a ledger line is no longer lost, a dot goes to the note it stands by, and a slur between
  two voices begins where it is printed.
- LilyPond: `\tuplet 3/2 4 {...}` and `\tupletSpan` print a figure over each group, and a tuplet made
  only of voices parted by `\\` prints none, as in LilyPond.
- Scans: an octave sign's **row of dots or dashes is followed along its slope**, and past the stems,
  beams and digits that cover some of it, so the sign reaches its last note.
- Scans: **staccato dots are looked for on the page itself**, over and under each head, at stem ends
  and beside digits, so the many that were missed are written; dots of letters, fermatas and
  repeats, and specks on staff lines, are not taken for them. **Fingerings go to the notes they
  stand at** in stacks over chords and in columns beside them, a word between two staves goes to the
  one where a note begins, and each note is matched to its printed head by the height its pitch is
  written at, which also joins more beams as printed.
- Scans: a run that one hand begins and the other ends under one slur is **written as one line that
  crosses the staves**, as the page has it. A slur that ends in another voice is drawn in one of the
  two and no longer hides those after it, and two repeats that meet get no `\bar` of their own.
- After a scan is read, Euterpes **names the bars to compare with the page**: those where a staff has
  a moment with neither note nor rest, or more than the time signature says. The window and Android
  show them; `euterpes-cli convert` prints them, and gives them as `doubtful_bars` with `--json`.
- Scans: the **time signature is read off its own printed figures** where the bars alone cannot tell,
  so a page of semiquavers no longer turns into triplets, and time signatures seen where a note stands
  are left out. **Hairpins are followed along their ink**, so long, faint and slightly slanting ones
  are found.
- Android: a scanned page keeps its fingerings, bar lines, tremolos, ornaments and octave lines, which
  were read on the desktop only.
- PDFs made by a music program: **clefs, keys, time signatures, bar lines, ties and slurs are read as
  printed**. Every C clef, clef changes inside a bar and an empty staff's clef are read; a bar cut in
  two by a repeat sign, a double bar or a line's end stays one bar; ties and slurs are told apart by
  the heads they join, and slurs stay in their voice.
- LilyPond: `\key` is transposed with its music, `\context Staff` with no name adds no empty staff,
  a clef after `\change Staff` goes to the staff the voice is on, and a second slur begun before the
  first ends is ignored, as LilyPond does. `doubleSlurs`, `timeSignatureFraction` and
  `#(set-octavation N)` are understood, and `:|:` is drawn with two thick lines.
- Soprano, mezzo-soprano and baritone clefs have names in every language.
- The accuracy table counts a bar cut by a sign as one bar, signs inside bars, and only the ties of a
  chord that are drawn.
- **Notes are beamed as LilyPond beams them**: over rests, by the beats a score sets
  (`beatStructure`, `beamExceptions`), and never past `\noBeam`.
- PDFs made by a music program keep their **beams as printed**, also across two staves, over a bar
  line and over the end of a line; and two voices on one staff are read far better: shared heads,
  notes side by side, and small notes played in time. Staves of one line are read.
- The accuracy table beams the true scores by the rules of the LilyPond version that made each page.
- Scans: **accents that old prints draw long are accents, not hairpins**; a mark or slur written on
  any note of a chord is kept; and an *8* with a row of dots is an octave line even where its figure
  was not read as text. On the library's Hanon pages, pitch goes from 92 % to 97 %.
- PDFs made by a music program: **words, lyrics, fingerings, articulations, hairpins, dynamics and
  pedals go to the notes they were printed at**. In the 148 benchmark pieces all of them are now
  found with none invented, but for 3 syllables of 1,649. Glissandos, the sostenuto pedal,
  organists' foot signs and chord names are read, and titles, running heads and catalogue numbers
  are no longer taken for words at notes.
- **Chord names** (`\chordmode`, `\chords`, `ChordNames`) are shown as words at the staff.
- A crescendo set as words is drawn with the file's own words, without dashes where the file asks
  for none, and lower where that keeps it clear of the notes.
- Fingerings written as markups, stacked, or changing on one key (`3-5`) are read, shown and
  exported; lyrics with lengths of their own, and `\melisma`, are followed.
- **Scanned pages are read much better where notes come in groups**: notes in plain groups are no
  longer taken for triplets, and real triplets are found by their beams. On 71 pages of the
  library's old prints, notes with pitch and length right go from 73 % to 91 %, invented triplet
  notes from 3,459 to 636, and fingerings found from 4,111 to 4,864 of 6,279.
- A scanned bar that holds **more than its time signature says keeps its notes**; what stood past
  the bar's end was cut off without a word.
- Beams on a scan are found by each note's own head: 1,056 of 1,345 in the train pieces read as
  pictures, from 882, with fewer invented. A digit over a note is no longer read as a trill, and a
  3 over the first or last note of a triplet is a fingering.
- An imported file that marks **only one of a tremolo's two notes**, or has a bar line between
  them, no longer gives a score that cannot be read: each is a note with a tremolo of its own.
- A PDF read from its own signs reads a tuplet whose figure the page does not print: when a bar's notes overfill it and fit it exactly as tuplets of the runs of equal beamed notes (three sixteenths before an eighth under one beam; ten equal eighths in a bar of 4/4 as fives), they are tuplets, written with no figure and no bracket (`\once \omit TupletNumber`), also in bars of several voices on one staff. A figure printed in the bar is shown by the first group of its size. Chopin op. 28 no. 8, the Spanish romance and Scriabin op. 11 no. 1 gain their lengths and places.
- A PDF read from its own signs reads two notes joined by tremolo beams (two half notes, or two quarters with beams between the stems that touch neither) as the two notes of a tremolo, each sounding half of what it shows, and writes `\repeat tremolo`; the importer reads MusicXML `tremolo` of type start and stop the same way. A grace note slurred to the next note (read from the page, or from MusicXML) is written as `\appoggiatura` or `\acciaccatura`, not as `\grace` with the slur lost. The older LilyPond `#'transparent` and `-visibility` tuplet overrides are understood.
- A PDF read from its own signs gives each staff its own key signature (a trumpet part in F over a piano part in E flat is read in both keys, not in the top staff's alone), and a line with a time signature and no bar lines is cut into bars by the metre when its notes fill a whole number of them, else it is left flagged. A slur that crosses to the other staff ends at the note played there, and a key signature is the row of accidentals on the notes of the order of sharps or flats, at one step, so a note's own accidental beside it no longer makes a key.
- The accuracy tool measures more truly: `\sustainDown` and `\sustainUp` (LilyPond before 2.12)
  are pedal marks, the slur an `\acciaccatura` or `\appoggiatura` draws is counted as a slur
  written, tuplets are counted by the figure the page prints (none for a hidden one or a
  `\scaleDurations` passage), a piece printed without bar lines is counted bar by bar when the
  reading has cut its bars by the metre, each piece's route (signs or picture) and its reason
  are recorded, and the temporary folders of a run are removed when it ends. The accuracy
  table lists, under it, the born-digital pieces read as pictures and the ceilings.
- A scanned page whose advice to the player is set in two columns, one language each, over three rows or more, keeps every line of it as the instruction: the end of a column's last line, standing near the middle, was taken for the page's title and the other lines were dropped (Wohlfahrt's page 8 lost 47 of its 52 words since the version before).
- A PDF made by an old LilyPond (2.6 to 2.10) is read from its own signs, not as a picture: a music character is named by its font's own encoding (a code the encoding leaves out is a glyph it leaves out, which is how 2.10 names its note heads), the box confirming it, and a page printed across the sheet (`/Rotate`, text turned a quarter) is matched upright and read as shown.
- A PDF whose systems print different staves is read from its own signs, not as a picture: a lone or braced group of staves is placed by its braces, its instrument name and the clef each staff ended its last line with, two equal fits are read and flagged, and a score printed after another (a vocal part after the score, a piano practice staff after a choir) is read as the next piece of the file (four practice PDFs: pitch right 98.5 % to 99.8 % in seconds instead of minutes).
- Reading a PDF's notes: tuplets under another staff's number, a beamed pair beside a rest, shared dots of two beamed voices, grace notes, key signatures that end on the first note's line, and systems that hide empty staves are read (53 practice PDFs: right length 89.6 % to 91.1 %, right place 85.0 % to 85.2 %, extra notes 3571 to 3006; the other corpora are unchanged).
- A scanned PDF of several pages is read by several workers at once, as many as the computer's
  processors and free memory allow, with the same result as by one.
- The accuracy table (`tools/accuracy/benchmark_table.py`) prints a line for each piece it reads,
  and shows the marks that were invented as well as those that were missed.
- **Ink to text** (formerly *To text*) is a bordered button in the freehand pen's settings, under
  the colour, and shows only while the pen is armed. One click reads everything written since the
  pen was armed, with no stroke to pick.
- **Ink to text** reads spread-out writing better: when the gaps between letters are wide, they
  are closed before the line is read and the spaces between words are kept (on drawn test lines
  with spread letters, 67 % of characters right became 77–82 %; ordinary writing is untouched).
- Reading a PDF's lyrics and beams: notes inside a beam written by hand hold one syllable, as in
  LilyPond; text set smaller than the lyrics under them is a footer, not a verse; `\autoBeamOff` is
  honoured (parser, beam groups, engraver) and written when a page shows fewer of the metre's beams
  than it hides; the reader now writes the beams it sees (lyrics found: train 274 to 290 of 330,
  train2 264 to 410 of 1295, invented 503 to 102; beams found: train 998 to 1114 of 1345).
- Reading a PDF's marks: a curve that starts at the middle of a head is a slur between like
  notes, not a tie (97 invented ties, 93 slurs missed fewer); `cresc.` and `dim.` with dashes
  after them are a hairpin set as words, no longer words (27 hairpins missed, 40 words invented
  fewer); the page footer (typesetter and licence lines), the title block's opus and instrument
  lines and a later page's running head are no words at notes; `sf` over another staff's letters
  is one dynamic; a sign a little off a shoved head still reaches it; arpeggios, the
  `prallmordent`/`prallprall`/`downprall`/`prallup`/`upprall`/`downmordent` ornaments, long and
  short fermatas, stopped notes, segno, coda and espressivo are read.
- Reading a scan: a leaning 3 over the middle of three equal short notes in a short measure
  (a pickup) makes them a triplet; two repeated notes that each bear a staccato dot or accent
  are under a slur, not tied (Wohlfahrt study 40: 45 of 125 slurs read, now 123); a page number
  or tempo mark on the row of a title or composer is no longer joined to it, so the head of a
  Hanon page reads its title, subtitle and composer; a title the PDF's text layer cut short is
  completed by the engine's reading.
- Reading a PDF's notes: a head takes one dot of a column, not two (a dotted chord was read
  double dotted); a bar whose voices stop short or number three or four is dealt into voices by
  where the page aligns its chords, with the unprinted rests put back; a pickup of two voices is
  as long as each voice; a repeated beamed figure is a tuplet when its twin is numbered; two
  voices on a unison (shared or doubled head) are two notes; the accidental of a note tied out of
  a bar reaches the note it ties to; an 8va sign over a line's first notes is no clef octave; the
  alternate 4 of the fingering font and dynamics next to each other (ff then sfz) are read.
- The practice duration bars are outlined rounded rectangles one note head thick, from the head's
  left edge to a clear end, with a small gap before the next note's bar.
- Notes stand as far apart as LilyPond 2.26 sets them: the room after a note is a spring from the
  piece's common shortest note, with a floor for each length, fitted to measured distances
  (`tools/fidelity/spacing_curve.py`), and a bar line takes LilyPond's room; so lines hold the
  bars LilyPond's hold. Constant-speed spacing is unchanged.
- The parser reads 28 more of the library's real Mutopia pieces without error: lyrics in
  `\context Lyrics` forms with no braces (bare declarations, `\lyricsto mel \new Lyrics \words`,
  a variable of several verses); a bare word after `^`, `_` or `-` as text (`d4^dolce`) or as
  the markup it names; `\tempo Adagio`; a space or comment between a note and its octave marks
  or `?`; `\accidentalStyle "modern-cautionary"`; names with `_` (`guitar_staff`); header
  values joined with `+`; a variable that holds words as a whole markup.
- `\unfoldRepeats`, `\simultaneous { }`, `\parallelMusic` inside braces and `\partcombine`
  (its two parts as two voices, said not to be merged) are read instead of dropped as unknown;
  `\textSpannerUp`, `\setTextCresc` and their like are kept and reported like the other style
  commands; clefs `G2`, `F4`, `C3`, `C4` and `tenorG` are known.
- `\set Timing.measurePosition` is a pickup (negative) or a start part-way into the bar
- Scans: **a bar not read in one part no longer sets that part a bar early on all the pages after
  it**: every page begins at the same bar in all parts, a repeat's endings are placed by the parts
  read whole, and the bar left empty is listed as one to check.
- **Any mix of repeat signs and endings is written as a file that opens again**: an ending with
  nothing before it to repeat, or a repeat begun inside another's ending, as a part misread on a
  scan can have, made an `\alternative` without its `\repeat`.
- Scans: **the notes of one chord have one length** where they are printed alike: of some the
  recognition took one note for a triplet's and the other not.
- Scans: a page that begins without a time signature goes on in the metre of the page before, and no
  longer in one worked out from its bars: 6/8 came out as 3/4 from the second page on.
- Scans: a time signature that is plain to read on the page is the metre, though its bars were read
  too long or too short.
- Scans: the **time signature of a study that begins in the middle of a page** is found where the
  recognition passed over it, before the first note of its line.
- Scans: a repeat's sign read as two bar lines in one part no longer puts an empty bar in that part
  alone, after which everything in it came a bar after the other parts.
- Scans: a time signature printed as a **C**, or a C with a stroke, stays one: it was written with the
  figures 4/4 or 2/2.
- A page read: a slurred run is taken for one voice handed from one hand to the other only where the
  first hand has fallen silent. A note still held there put every later note of the voice late.
- A page read: a beam whose first or last note was filed in another voice, or lost, is no longer left
  open in the LilyPond text, where it took in the notes after it.
- Scans of **old music**: the short staff in front that shows the source's clef is left out, and so
  are the notes of a voice's range before its clef; bar lines drawn only between the staves count.
- Scans: the **small 8 under a clef** is seen where the clef's tail touches it, so that a tenor's
  line sounds an octave lower as it should.
- Scans: a **half or whole note is set at its own white head**, and no head of another staff is
  given to a note, so that long notes, as songs and old music have many, keep their pitch.
- A scan of **several pages keeps its lengths, keys, metres and clefs** from page to page: a page
  that went back to what the first page had, after one that had another, lost it, and all its notes
  could come out twice as long or half as long.
- A scan's **ties** are read from the page: each note of a tied chord has its own, a tie under a
  longer slur no longer ends the slur, and a note tied over a bar line keeps its sharp or flat.
  Two notes that each have a dot, or a line, are struck, so what was read as a tie between them is
  the slur of a repeated note; two that each have an accent may well be tied.
  A line of a hairpin or the middle of a slur under two equal notes is no tie: it goes on past
  them.
- A scan's **octave signs** give no staccatos: a dot of their dotted line that stood right over or
  under a note was taken for one. The dots of a line stand closer together than two notes ever do.
  (positive), so `andre-sonatine` and `arioso` have no bar-check failures; an empty chord
  `<>\f` takes no time and gives its marks to the next note.
- Guitar fingering is read: string numbers (`c-3\5(`), `\rightHandFinger` and its aliases, and
  functions the file defines for fingering (`-\strXY #'(0 . 1) \4`). None is drawn yet; the
  first of each kind in a file is reported as kept.
- `\bar ":..:"` is drawn as LilyPond draws it: dots, two thick lines, dots.
- A `\bar` in the middle of a measure, or inside a `\cadenzaOn` stretch, is drawn at its
  position instead of being dropped.
- A `\time` that repeats the signature already in force is not printed again.
- Eighths and sixteenths are beamed as LilyPond beams them in 3/8, 5/8 (3 + 2), 2/8 and 4/8.
- Tremolo strokes are drawn as thick as a beam; under a beam they run parallel to it.
- `_~` and `^~` after a note of a chord make that note's tie go under or over, as written.
- A slur that would run through an accidental by its start now dives under it.
- A negative `indent` or `short-indent` is read, so a line may start left of the margin as
  LilyPond sets it; `line-width` of `\paper` or `\layout` is read and sets the line's width.
- `extra-offset` moves what it is set on: a tempo mark (`\override MetronomeMark`), a
  fingering, the words of a dynamic spanner and words in a markup (`\tweak`); `X-offset` and
  `Y-offset` of a `\tweak` move a dynamic.
- A dynamic written apart from its note (after a `\once \override`) goes to the note before
  it, and is no longer reported as an unknown command.
- A PDF's dot goes to the head right beside it, not to one hidden behind another chord's head, and a voice may carry on past the end of the other voice's last chord. Two voices that share a column of dots keep one dot each.
- Reading a PDF's signs: a voice that stops short of its bar, because its rests are not printed,
  is read with those rests put back (hidden) where the other voice shows they fall; dots are given
  to the heads they follow, tightest fit first. Training pieces: notes right with their length
  91.7% to 93.1%, in place 61.4% to 70.1%.
- Reading a PDF's signs: strokes slanted across a stem are read as a note trembled on its own
  (not as beams), so repeated-chord tremolos keep their pitches and lengths. Training pieces, notes
  right with their length: 88.8% to 91.7% (Schubert 64.5% to 96.9%).
- Reading a PDF's signs: a beam drawn in pieces counts once, a ledger line drawn as a filled
  shape is not taken for a beam, and a wide dotted chord gets one dot per head. Notes right with
  their length on the training pieces: 84.0% to 88.8% (waltz 46% to 93%, KV331 71% to 99.6%).
- `check --left-out` now lists the commands the parser drops without a word, such as
  `\slurDashed`, `\tieUp` and `\small`, so its list of what is kept but not shown is whole.
- The reader's **accuracy tool** lists what was missed and invented bar by bar (`--misses`), keeps
  reads and their seconds in a folder (`--reads`), writes every number as JSON (`--json`), counts
  bars wholly right, precision and edits per hundred bars, counts slurs, ties, tuplets, clefs, keys,
  times, lyrics, octave signs and beams, and counts notes right in place in their bar.
- A beam written by hand runs on over a rest or a grace note, as in LilyPond; the Chopin nocturne's display-list hashes change for two such beams.
- A scan's empty staff and the gaps between its notes are left blank: no rest is printed where the
  page shows none.
- A scan's double beam or the next note head is no longer read as a tremolo slash.
- A scan's fingering 2 is no longer taken for a double sharp.
- A scan's **fingerings** come out better: more of them are read, the digits of notes played
  together go to them by pitch, and the two hands' rows no longer disturb each other. A stem, a
  dash of a broken line, half a hollow note head, a rest, a natural and the digits of a metronome
  mark are no longer read as fingerings, and a figure is not counted twice.
- A scan's **metronome mark** (♩ = 120) is read, with the note drawn in it (half, quarter, eighth
  or sixteenth, dotted or not), so the piece plays at that speed. It was left out.
- A scan's bar that a repeat sign divides, where a section ends and the next begins with a pickup,
  is one bar again, and the piece's short last bar stays short: no silent beat is added, and bar
  numbers agree with the page.
- A line can be broken at a repeat sign or `\bar` inside a bar (`\break`), as in LilyPond; it was
  broken at the next bar line instead.
- A scan's **double sharps** are read: they were taken for a single sharp or a natural, so the
  notes sounded too low.
- A slanted scanned page takes its staff space from the staff lines the recogniser traced, so
  its signs are not looked for at the wrong size.
- A coarse scan's staff lines are no longer read as tremolo slashes: a slash is at least 0.36 of a staff space thick.
- A scan's **bare 8 over a dashed line** is read as 8va, so the notes under it sound an octave up. Many old editions write it so.
- A scan's **chords over a held bass** are no longer lost: the recogniser could file them with the bass note, start them after it and push them past the end of the bar. Only a bar that ran longer than the part's other bars is timed anew, so bars already right keep their lengths.
- A scan's **slashed stems** (a note or chord repeated, written as one) are now read: they were held for their whole length instead of struck again.
- A scan's **octave signs** (`8va`, `15ma` and their dashed lines) are now read: the notes under them came out an octave off.
- The OMR accuracy tool scores a file with several printed scores against all of them, not the first alone.
- A scan's **treble clef with a small 8 under it** (tenor and guitar parts) is now read as such: its notes came out an octave too high.
- A `\new Dynamics` line, between or beside the staves, is now read: its dynamics, hairpins, words and pedal marks are shown and played at the staff it stands under, where the whole line was left out before.
- The OMR accuracy corpus is 20 training and 20 held-out Mutopia pieces (was 10 and 5), with each new piece's source folder listed in the split file.
- A scan's italic **tuplet figures** (the 3 or 5 over a triplet or quintuplet) are no longer
  read as fingerings, nor is an open note head read as a 0.
- A scan's **pickup** is kept as one (`\partial`), at the start and after a repeat sign, where it was
  filled out with rests; the empty measure read at a repeat sign is no bar of rest.
- A scan of a piece that runs in **quintuplets** is read as five notes to four, with the figure printed
  over some groups or none; a gap no plain note values make up is written whole, as `s1*1/5`.
- An upbeat written as a **cadenza** shorter than its bar (`\cadenzaOn fis4 \cadenzaOff \bar "|"`) ends
  at that bar line, and a whole bar follows, as in LilyPond; every bar line after it was drawn early.
- Long scores in **follow mode** move smoothly (the cursor no longer lists every note each frame), its held
  clefs follow a change of spacing, a piano score's lines are laid out once, not twice, and many hairpins
  no longer slow layout.
- A recorded **practice take** no longer holds your muted part or a metronome that is off, and keeps every
  pass of a loop. Playing no longer hangs when sound cannot be rendered or a loop speeds up while it is
  being rendered; a take with many mistakes opens at once.
- A **tie** is held only where playing goes straight on: a note tied into a repeat or an ending is struck
  again when a jump reaches it. Long scores with many hairpins or a `rit.` are prepared far faster.
- Reading a scan no longer takes ordinary **triplets** for quintuplets, nor an upright 3 for a tuplet's figure.

### Fixed

- A PDF whose text font is there whole, with its `{` and `}`, **keeps its words**: the font was
  taken for one of music, whose braces have like names, and every word in it was lost.
- The metronome behind the score: as the cursor passed, half of a note at the edge of what was
  drawn again could stand a dot beside its other half.
- Command line on Windows: what it writes to a file or a pipe is UTF-8, where a title with letters
  or signs beyond Western Europe's ended the command with an error; and `check *.ly` works from
  Command Prompt and PowerShell too. A score that is not in UTF-8, a folder that is not there and a
  `render` to a kind of file that is no sound are told in words.
- Android: going on to Dictation while another game was still getting ready no longer says that
  something went wrong.
- Android: a tap on Donate on a device without a browser no longer closes the app.
- Android: the screen stays lit through a practice run on a MIDI keyboard, and while the metronome,
  the tuning tone or a recording sounds. It went dark after the phone's usual moment without a
  touch, and that stopped the run or the metronome.
- Android: writing on a score by hand keeps every stroke. Each stroke had the whole score sent and
  drawn anew, and one begun or finished meanwhile, as in writing a word, was broken off or answered
  with “The score changed while drawing”. A mark drawn, moved, changed or deleted now shows at
  once.
- A picture a score names is read again when its file changes: a cover cropped or replaced on the
  disk was shown and printed as it had been until Euterpes was started again. And the pictures of
  every score opened are no longer all kept in memory.
- Windows: uninstalling with the box to delete the data ticked deletes the library's pieces, not
  the whole folder they are in. Anything else kept in that folder, as when the library was put in
  Documents, went with them.
- Android: the tuner's tone and the on-screen keys let the phone's sound go a few seconds after the
  last note. They kept it open, silent, until the app was closed, at the battery's cost.
- Android: the sustain pedal of a MIDI keyboard counts in practice, as on the desktop. A note held
  by the pedal was called too short. Leaving the page during a recorded run deletes what the
  microphone had written.
- A loop over the end of a repeat plays the bars chosen: with bars 1 and 2 repeated, looping bars 2
  to 3 played bar 2 and then bar 1, and bar 3 was never heard.
- Android: a LaTeX block with a blank line inside a list, a centred passage or a group is drawn. It
  was refused as not closed. A comment after a line break is no longer printed.
- Measuring the input delay: a click you let pass, or answer very late, no longer keeps every tap
  after it from being counted, and the bar is full when the measure is done.
- Practice: a note with a trill, a mordent, a turn or a tremolo is asked for once. Before, Wait for
  me stopped at every quick note of a trill, 28 times in a half note. The quick notes you play are
  neither right nor wrong, however fast you play them, and the notes of a rolled chord are waited
  for together.
- The metronome counts on in a bar that `\partial` begins late inside a piece, and in the rest of a
  bar that a line break cuts in two: it began again from one, with its accent.
- MIDI: a repeat that begins before a change of metre or of key goes back to the first of them the
  second time, and a syllable under a trill, a tremolo or a spread chord is written once.
- A *D.C.* or *D.S.* in the last bar of a repeat, as at the end of a trio, waits for the repeat to
  be   played out: the music went back the first time that bar was reached.
- After an edit of one staff, only its sound is made again: the staves written after it, whose
  music   was the same, were made again too.
- A preferences file that asks for thousands of bars of count-in no longer keeps the program from
  starting: the count-in goes up to four bars, as everywhere it is chosen.
- Linux: the package's description spells "practice" as the rest of the program does.
- Android: a picture (PNG, JPEG or SVG) repeats the instruments' names on each line where Options
  asks for it, as the pages do.
- Android: a score saved just after typing, or with an error still in its text, keeps each scribble
  and note of yours on its own note; it could come back on a neighbour's.
- A preferences file with a folder's name that has a comma and no quotes, or a number that is none,
  is read as if nothing was stored there.
- MusicXML keeps the voices together where notes run past a bar line one after another: the first
  made its measure longer, those that began in the added part made theirs longer still, and in
  other programs everything after stood late in one voice.
- Undo and Redo take scribbles and changes of the text in the order they were made. A scribble made
  before a change of the text could not be undone, one undone before such a change could not be
  brought back, and Ctrl+Z in the text passed over a scribble that came last.
- A score written in several files keeps all its music in the library: what it reads with
  `\include` goes along when it is imported, added, opened from there or, on Android, saved there.
  The music in those files used to be gone, or the import said there was none.
- A soundfont or LaTeX compiler whose download breaks off, or that the disk has no room for, leaves
  nothing half made behind: such a compiler counted as installed and failed ever after.
- The MIDI keyboard chosen for practice is chosen again when it comes back under another port
  number, as after other devices were plugged in or Linux started anew; the on-screen keys took its
  place.
- Windows: when ffmpeg gives up on a video, what it says is shown, not "Invalid argument".
- A recorded run exported over an older video or sound file leaves that file as it was when the
  export is cancelled or fails; it was deleted, or left cut short.
- The practice history is not begun anew over the old one when another program, such as a backup,
  has hold of its file as Euterpes starts.
- Windows: the recording of a run is kept whatever its piece is called. It was lost for a title cut
  at a space (after 80 letters) and for one Windows keeps for a device, such as "Nul".
- Renaming a library piece never writes over another file in its folder, which it did on Linux
  without a word; and nothing is renamed by half.
- A large library no longer holds the program still after it starts (over four seconds with 3,000
  pieces), is shown again in less than half the time after a change, and when its audio is rendered
  again a piece that cannot be read no longer stops the others.
- An emoji or a musical sign in a comment no longer moves the underlines of the problems after it,
  their tips and the way to the next one.
- A file saved or exported under a name with a dot in it, such as "Nocturne Op. 9 No. 2", gets its
  ending: ".2" was taken for one. A name typed without an ending gets that of the kind chosen in
  the dialog, so a recorded run exported as MP3 ends in .mp3.
- A scan that is read for the library in the background no longer takes along the pictures of a
  score imported meanwhile.
- A score opened from the file manager while a dialog is open waits for the dialog to close: Save
  As wrote the score just opened under the name chosen for the other.
- An edit on the staff within a moment of typing, Undo or Redo no longer lands on the wrong letters
  of the text: the text is read first. The notes chosen stay the same notes when the text changes
  elsewhere, and are let go when another score opens, where Delete changed a note never chosen; the
  boxes for lyrics and chord names stay on their note too.
- A MusicXML file that writes the notes of two voices by turns keeps its **tuplets** whole: a plain
  note of one hand ended the tuplet of the other, and each of its notes became a tuplet of its own,
  or one inside another. A scan is read from such a file.
- A scan's hairlines stay whole: on many pages what is read without the staff lines stood a pixel
  too low.
- A scan's small italic **3** is no longer taken for a fingering when its strokes part.
- A scan's **tenuto marks** stay: a run of them was taken for the dashes of a `cresc.` line,
  wherever the page's text said `cresc.` or `dim.`, and dropped. Only the tenuto marks under a
  dashed line the page shows are taken for its dashes now.
- A scan's **beams** are kept where the page beams otherwise than the metre would: four eighths
  under one beam stay four.
- A scan's **breath marks** are read.
- The dashed line after a scan's `cresc.` or `dim.` is read, and written as `\cresc` or `\dim`.
- A scan's line over the title is kept as the dedication, and a first page that shows no page
  number is written without one.
- A block of words alone in a `\fill-line` stands in the middle of the page again, as in the
  translated verse under the Epitaph of Seikilos: it had slid to the left margin.
- Slurs are shaped as LilyPond shapes them: each end follows its own note, a slur on the stems'
  side sits on the stem tips or the beam, and a grace note's slur runs head to head. Short slurs
  are flat, not steep hoops. Fingerings, accents and trills stay inside a slur where they fit and
  stand beyond it where they would touch. Display-list hashes of the Mozart minuet, the Bach
  polonaise, the Chopin nocturne and the Rachmaninoff prelude change.
- A hairpin that runs over a line break is drawn on both lines, and a slur's second half starts
  where the line does, not just before its last note.
- Markups that hold only rules are no longer dropped.
- `print-page-number = ##f` leaves every page unnumbered.
- A `\laissezVibrer` or `\repeatTie` moved with `\tweak extra-offset` stands where it is put.
- Words around a score set smaller (`\magnifyStaff`) keep their place across the page, and a
  justified line with a bold word keeps its full width there.
- A slur starting or ending on a staccato or tenuto note passes outside the dot or dash, as in
  LilyPond, instead of running into it. Display-list hashes of the Chopin nocturne and the
  Rachmaninoff prelude change for such slurs.
- A picture sized by its height (`\image #Y`) is as wide as its file is shaped.
- A line whose words differ in weight or slant keeps each word's own, where the whole line
  came out italic or bold.
- An `\hspace` after a word of a `\line` keeps its room, and bold words no longer run into the
  words beside them.
- Lines of a column in a large font step far enough apart not to overlap. Pages laid out around
  such a column may have moved.
- A magnified score in a book of scores has its indent and line width scaled with it, and a
  magnified score standing alone no longer shrinks the page's own words.

## [1.3.0] - 2026-12-15

### Added

- A scanned page that **ends one piece and begins the next**, as a method book's pages do, is
  read as two scores, one after the other in the file as the book prints them. The new
  piece's head, its number (`N. 2.`) centred over the music and the instruction under it, is
  read from the picture and set between the scores as `\markup` blocks, the number in bold
  and centred, the instruction justified; the second score carries the key, the time and the
  clefs in force, keeps its footnotes, and its first line stands where the page has it. The
  head's words were set as words at the notes of the next line (17 invented words on one
  Hanon page, none now). In the MusicXML the recognition writes, the piece's first measure
  opens with an `other-direction` of `euterpes-piece` and the head's words, which any other
  program shows as words over the music. A line of a PDF's own text that fills the page from
  margin to margin is a line of a paragraph, no longer taken for a centred title, and the
  page's own titles go to the first score of the book. A score indented other than the file's
  first, as a book's exercises are for their numbers, is given its `indent` and `short-indent`
  in its own `\layout`, where LilyPond takes a score's own. The accuracy tool reads a
  recognised file as a book and counts a score's first bar as the beginning of a line.
- A scan's **layout** is read: the sheet's size and the staff size from the picture's
  resolution, the margins from the staves' extents, where each line of music stands and how far
  apart its staves are, and where each of its bar lines stands. The converted score sets them
  as LilyPond does, `\paper`, `set-global-staff-size`, `line-break-system-details` with a
  `Y-offset` and `alignment-distances` at each line, and `\euterpes-bars` (ADR 12) with the
  bar lines' places, so that it is engraved as the page was. LilyPond places a line by the top
  of its ink, not of its staff, so the converted score is written, read back and engraved
  once, and each line's `Y-offset` is set back by what the engraver draws above its staff:
  the staff lands where the scan has it, within half a millimetre on the Hanon pages tried.
  The staff size is measured on the page's own staff lines, not on the staff finder's boxes,
  which overstate a staff by the wander of its lines (Hanon: 23.3 pt, not 24.6). The same
  layout is read from any MusicXML file's `<defaults>`, `<system-layout>`, `<staff-layout>` and
  measure widths, and the LilyPond writer writes a score's sheet, margins, indents and line
  places from any source. A page drawn from a PDF says its resolution in its PNG.
- A scan's **bar lines** are read by kind: a double bar, a final bar, a repeat's bar line with
  its dots, each written where a bar ends at it. The strokes of ink that run a staff's height
  with nothing hanging on them, no head, no beam, are the bar lines; strokes close together
  are one sign, a much wider stroke is thick, dots beside the sign make it a repeat. homr
  reads the repeats and keeps them; the double bars it mostly missed: one of five on five
  pages of Hanon, now all five. The accuracy tool counts the bar lines with the other marks.
- A scan's **lines and pages** are kept: each line of music after the first begins with a
  `\break` in the converted score, and each page after the first with a `\pageBreak`, so the
  score is laid out as the page was. A MusicXML file's own line and page breaks (`<print
  new-system>`, `<print new-page>`) are read the same way, and written as the score's. The
  accuracy tool counts the lines with the other marks.
- A scan's **footnotes**, the sentences printed under its music, are read as paragraphs set
  after the music, each block one text, a word broken at a line's end made whole. They were
  words glued to the nearest notes: on five pages of Hanon, 73 of them. The page's footer, the
  copyright and the plate number in the bottom margin, is left out as before. The paragraphs of
  an imported score are now written into its file, before and after the `\score` as `\markup`
  blocks, so the instruction read above a page's first staff is in the file too, for the
  window and the command line alike; it was set as text annotations over the music instead.
- A scan's **fingerings** are read: the digits over and under the notes. The word reader found
  a third of them, since each stands alone; now they are looked for as ink, a piece standing by
  itself once the staff lines, beams and stems are taken away, the size of a digit and at a
  staff, read as a digit, and the digits of a passage, set in a row, are given to the notes of
  their columns together, each to its own note and in order, above or below it. The staff
  lines are rubbed out only where nothing crosses them, so a digit standing on the staff stays
  whole. A bar number, a page number, a triplet's 3 and a note head read as a digit, known by
  the stem it touches, are not taken for fingerings.
  `tools/accuracy/omr_accuracy.py --corpus FOLDER` scores any folder of pieces, each
  `NAME/NAME.ly` beside `NAME.pdf`, and counts the fingerings with the other marks; set
  `EUTERPES_OMR_DUMP` to a folder and a scan's reading writes what it found on each page
  there, as JSON, to look at.
- **Silent commands** ([ADR 12](docs/adr/012-silent-commands.md)): what a page needs and
  LilyPond cannot say, a score says to Euterpes alone, in no-op functions that LilyPond runs and
  ignores. The first, `\euterpes-bars "e1 e2 …"`, written where a line begins, says where its
  bar lines stand, in staff spaces from the line's left end, and the engraver puts them there:
  each bar's notes are spaced to its width, and the line ends at the last number, so an
  edition's layout is reproduced bar for bar. The block that defines the commands for LilyPond
  goes after `\version`, between `% euterpes-commands: begin` and `% euterpes-commands: end`;
  `check` warns when a file calls a command without it, since LilyPond could not run that file.
- `tools/fidelity/page_fidelity.py` measures an engraved page against the scan it reproduces,
  never by eye: the staves, systems and bar lines of both are found, each system's place and bar
  lines are compared in millimetres, and the run fails past a tolerance, 1 mm by default. It
  writes overlays to look at and prints the `\euterpes-bars` line each system of the scan asks
  for.
- **To text** (Write ▸ Annotations) turns handwriting into a text block: click a word drawn with
  the pen, correct what was read, and it takes the writing's place; one Undo brings the strokes
  back. It is read on your computer by the word reader that already came for scans: Latin and
  Greek letters, Chinese and Japanese.
- Phrasing slurs (`\(` … `\)`) are paired apart from slurs, so one of each may cross, and words
  under the music keep their notes: only a slur holds a syllable over several notes, as in
  LilyPond. *Legato* over notes that already have a slur writes a phrasing slur; it wrote a second
  slur, which LilyPond refuses. Scores imported with slurs inside slurs are written the same way.

- Markup is drawn in the size, colour and style it asks for, at notes and in the words set under
  the music: `\fontsize`, `\magnify`, `\abs-fontsize`, `\small`, `\large`, `\huge`, `\tiny`,
  `\teeny`, `\larger` and `\smaller`; `\with-color`, with LilyPond's colour names,
  `rgb-color`, `x11-color` or a CSS colour; bold and italics together (`\bold \italic`), which
  showed only the bold. `\box` frames the words under the music too, not only those at a note.
  The Android app draws them the same way. A colour stays the ink when it is black, so it reads
  on a dark theme. Words that change size partway (`\bold "Andante (" \tiny …`) are set in the
  size of their first words.
- Markup commands a score makes for itself without Scheme, as LilyPond allows
  (`\markup bolditalic = \markup \bold \italic \etc`), are read where they are called: the words
  after `\bolditalic` are set in bold italics. The definition is kept as written; it was taken
  for a mistake ("Unexpected =") and its name was shown as words under the music.
- `check --left-out` lists the markup commands whose effect the score does not show, each where
  it stands: `\hspace`, `\raise`, a command made in Scheme, and `\rotate` on words outside the
  music, which are set level. They are kept, never run, and still do not fail the check.
- `\include` of a file beside the score is read where it stands, as LilyPond reads it: music,
  settings and markup commands kept in another file are shown, as in Mutopia's Hanon, whose
  book includes each exercise. Notes written in an included file are shown but not changed from
  the score; what is wrong in one is reported at its `\include`. Files of LilyPond's own
  (`articulate.ly`) and files not found are kept as written, as before. Files are only read,
  never run, and only on this computer. On Android, a `.ly` opened from the phone's storage
  reads them too: Android lets an app read only the file chosen, so the app asks for the score's
  folder, or for the files themselves, and reads copies kept in its private storage.
- `\break` begins a new line of music and `\pageBreak` a new page, where the score asks, as in
  LilyPond; lines still break wherever the music does not fit. One inside a bar begins the line
  with the next bar. Both were kept and ignored.
- `\set stemRightBeamCount` and `\set stemLeftBeamCount` break the inner beams of a group where
  they ask, for the next note only, as in Hanon's exercises: eight sixteenths under one beam,
  their second beam parted in the middle. They were kept and the beams drawn whole.
- A tempo mark written as markup (`\tempo \markup \normal-text "(M.M. ♩ = 60 to 108.)"`) is
  shown, in bold unless `\normal-text` or `\medium` asks for plain letters, in italics with
  `\italic`; it was left out.
- A name given to a piano's staves together (`\new PianoStaff \with { instrumentName = "1." }`)
  stands in the middle of them, as LilyPond sets it. When its staves have names of their own,
  or for a bracketed group, it is kept and listed by `check --left-out`. A name written as markup
  (`instrumentName = \markup \fontsize #6 "1."`) is read for its words.
- Notes whose lengths `\scaleDurations` changes, which LilyPond prints as plain notes, are
  marked: the passage's first group carries its tuplet number and *sim.*, as engravers mark a
  run of like tuplets, so the page shows that the groups of Scriabin's Prelude Op. 11 No. 1
  are fives in the time of four.
- `\omit BarNumber`, `\hide BarNumber` and `\override BarNumber.stencil = ##f`, in a `\layout`
  or in the music, take away the bar numbers at the start of each line.
- Music printed without bar lines or time signatures is drawn so: `\hide BarLine`,
  `\remove "Bar_engraver"`, `\omit TimeSignature`, `\remove "Time_signature_engraver"` and
  their `stencil = ##f` overrides, in a `\layout` or in the music, take them away; with
  `\once` in the music they are all still drawn.
- A scanned page printed without bar lines, one measure a line of music, keeps each line whole,
  written without bar lines or time signatures as the page has them. The recognition engine
  measured every line by the first, and the notes over were lost or rests added.
- A file of several scores, as a `\book` prints it, is printed whole to PDF by `euterpes-cli
  export`: each score after the one before, with its piece name and the words written between
  them. On screen, the first is shown as before.
- A score's piece name (`piece` in its `\header`) is printed at the left above its music, after
  the words written before it, as LilyPond places it.
- A `\pageBreak` between two scores of a book, or at the start of a score's music, begins that
  score on a new page. One between scores was taken for a score of its own.
- The sheet, staff size and page numbers a file asks for are kept. `paper-width`,
  `paper-height` and `set-paper-size` in `\paper` give the sheet the page view shows and a PDF
  is printed on, exported from the window or by `euterpes-cli export`. `set-global-staff-size`
  sets the printed staff, on screen as on paper. `first-page-number` and `print-first-page-number` number the pages as the edition
  does.
- Lines of music stand as far apart as `system-system-spacing` in `\paper` asks: from staff to
  staff, as LilyPond measures, unless the ink would come closer than its padding. The staves of
  a piano staff stand as `StaffGrouper.staff-staff-spacing` asks, in a `\layout` or the piano
  staff's `\with`. A file set to fit an edition's lines to its pages fits them so.
- A line placed by `line-break-system-details` stands where the file puts it: as far below
  the line before as their `Y-offset`s differ, on one page, and with its staves as far apart
  as its `alignment-distances` say.
- An instrument name written larger (`instrumentName = \markup \fontsize #6 "1."`) is drawn
  that much larger, as the exercise numbers of a study book are.
- A file's own page footer is printed as it writes it, and its headers and footers place the
  page number: it stands where `oddHeaderMarkup` and `evenHeaderMarkup` (or the footers) put
  it, on the outer side of each page when they mirror each other. The lines of
  `oddFooterMarkup` are printed at the foot of the page, those under `\if \on-first-page` on the
  first page only, as a footnote and a plate number are. Other words in a header are not
  printed.
- A line of words set with `\override #'(line-width . N) \justify-line` is spread to that
  width, after the `\hspace` before it, as a paragraph copied line by line from an edition is.
- `\stopStaff` takes a staff's lines away from where it stands, and the bar lines after it
  leave that staff out; `\startStaff` brings them back.
- Words at a note written as a `\column` are set line under line. Words that take no room
  (`\with-dimensions #'(0 . 0) #'(0 . 0)`) hang from the staff's top line and move nothing,
  and a `\translate` moves words where it says: the closing words an edition prints where a
  stopped staff was stand there. Such a markup was cut short and its words read as music.
- A line placed with a `Y-offset` in `line-break-system-details` that opens a page stands that
  far below the page's top, and a piece whose first line is placed that way is put where its
  offset says on the page already begun, if it fits there. Its words never cover the music
  above them: it is set lower when they would.
- The page view and a PDF keep the margins the file's `\paper` sets (`top-margin`,
  `left-margin` and the others), two-sided ones too (`two-sided`, `inner-margin`,
  `outer-margin`), in place of the margin chosen in Options. On Android the tablet's sheets and
  the PDF export take the file's sheet and margins too; a phone keeps its narrow strip on
  screen. A bare `indent = 0` or `left-margin = 0` is read; it was ignored. A margin the file
  leaves unset is LilyPond 2.26's own (10 mm top and bottom, 15 mm at the sides on A4), which
  grows and shrinks with a named sheet size, and a two-sided score adds LilyPond's 5 mm
  `binding-offset` to the inner margin. Margins set in several `\paper` blocks are all kept.
- `#(set-default-paper-size "a5")` written at the top of a file sets the sheet, as
  `set-paper-size` in `\paper` does; it was ignored.
- Words written after a score and before a `\pageBreak`, as a footnote is, end that score's
  page under its music; they moved on to the next score's page.
- The file's own footer is set at LilyPond's text size for its staff, a step smaller or
  larger as `\fontsize`, `\magnify`, `\smaller` and the like ask, with the indent an `\hspace` gives, and
  a `\justify-line` with a `line-width` is spread to that width. It was small and ragged.
- `\concat` joins its words with no space between them, and `\super` raises a word, as an
  ordinal is written (`\concat { "3" \super \underline "rd" }`: 3ʳᵈ); `\underline` underlines
  it.
- `\noBreak` keeps the bar after it on the line, the line squeezed to hold it; a line was
  broken there when the bars did not fit at their usual width.
- A `\fill-line` of an empty item and words sets the words against the far side, as LilyPond
  does: `\fill-line { "" "C. L. HANON." }` flush right. It was centred.
- Diamond heads for `\harmonic` and `\override NoteHead.style = #'harmonic` (with `\once`
  or until `\revert`), as keys held down unstruck are written. A whole-note grace chord has
  whole heads and no stem, and `\set fingeringOrientations = #'(left)` sets the fingerings
  written inside a chord to the left of its heads.
- Grace notes show their fingerings, small, stacked over the notes (under them when written
  with `_`); they were left out.
- `\bookpart` is read: each part of a `\book` begins a new page, and a part's own `\paper`
  footer is printed on that part's pages. Lines inside `\if \on-first-page-of-part` show only on
  the first page of each part, and the separate lines of a footer's `\column` are set one under
  another.
- `\set Staff.ottavation = "8"` gives an octave sign its own words, which last until the next
  `\ottava`; it was always "8va".
- `\whiteout` in a markup breaks the staff lines around its words, as LilyPond's white
  backing does, on any paper or theme. The lines ran through the letters.
- A repeat sign that opens a repeat (`.|:`, `:|.|:`) and falls at a line break is split as
  LilyPond splits it: the line ends with its closing half (`:|.`, or a plain bar line) and the
  next line begins with `.|:`, after its clef and key. The whole sign hung at the end of the line.
- The closing chord of a piece, alone in its bar after a repeat sign, stands in the middle of a
  bar at least 9 spaces wide, as printed editions set it. It stood just after the repeat sign.
- The lines of a `\center-column` or `\right-column` at a note are centred on, or set flush right
  against, one another; they were all flush left.
- `\rotate` turns words at a note about their middle, on the screen, in PDF and SVG files and on
  Android, and a slanted word keeps clear of the notes its low end reaches. They printed level.
- An underline under raised letters (`4\super \underline "th"`) is drawn as a rule under those
  letters alone, raised with them; it stood apart, running on into the space after them.
- `\numericTimeSignature` in one score of a file numbers that score's 4/4 and 2/2 only; it
  numbered every score's. Written in a `\layout` it now counts too: for its own score, or for
  every score when the `\layout` stands outside them.
- `\once \set fingeringOrientations` holds for the next chord only, and a fingering written `^1`
  or `_1` inside a chord keeps the side it asks for, as in LilyPond; both were set to the left.
- A chord's fingerings written inside its `< >` with `-` are split as LilyPond sets them in a
  voice that sets no side: the lower half under the chord, the rest over it. They all stood
  over it.

### Changed

- A scan's **fingerings** are read more of them: a digit the recogniser was unsure of is
  vouched for by a row of sure ones up to two digit heights off (a passage's fingerings
  follow its notes' contour), each digit is read a second time at twice its size and the
  surer reading kept, and a digit with a parenthesis beside it, a footnote's `(1)`, is no
  fingering: Hanon 92% of 643 → 93%, the Mazurka's 51 of 66 → 55, the Scriabin unchanged.
- A scan's **staccatissimo wedge** is no fingering 1: a solid piece of ink widest at its top
  and tapering to a point is left to homr, where the recogniser read it as a 1 with every
  confidence (the Mazurka's invented fingerings 26 → 16). And a staccatissimo or a trill homr
  reads at a note where a fingering 1 stands was the digit, a stroke at the note, and is no
  longer written: on the Hanon pages, 9 of the 10 articulations invented were such.
- A scan's **words** are read in blocks: the instruction over the first staff is every
  paragraph set there from the page's left margin, each its lines run on into one text (a
  word broken at a line's end made whole), where only the last line of the last was kept
  and the first taken for a subtitle; a metronome mark with its range written `60 to 108`
  is dropped from the words as one with a dash is; a note to
  the player set in a few short lines one under the other, in a corner over a bar, is one
  mark at that note in as many lines, written as a `\markup \column`; a word past the
  end of a staff homr traced short of the page's other staves is kept; the arranger's line
  just over the tempo word is no part of the instruction; and an instruction the engine set
  over the lower staff's first note, as it writes a piano's lower staff first, is lifted
  into a paragraph before the music like one over the upper's. The Hanon pages read 18 of
  their 19 words with none invented (7, and 4 invented, before), the corner note among
  them, and each page's preface whole.
- A scan's **fingerings** on a staff line are read without the line: the digit's box is read
  off a copy of the page with the staff lines rubbed out where nothing crosses them, where
  the recogniser took a 1 with a line through it for a plus sign and a 5 for a 6. The piece
  of a slur or a tie between two staff lines, the size of a digit once the lines are gone,
  is no longer a 1: a thin stroke leaning more than 25 degrees from upright is no digit (an
  italic 1 leans 10 to 18). The Hanon pages read 92% of their 643 fingerings (90% before)
  with 2 invented (4 before); the Mutopia pieces are as they were.
- A scan's **fingerings** are read more surely: a staff line homr traced a pixel or two off
  its ink is still rubbed out (the ink nearest the trace, within the line's thickness), so its
  remnants no longer stick to the digits beside them and widen them past what a digit can be;
  each digit is read with white around it, three tenths of its height, where the recogniser
  took a lone digit cut to its ink for a letter or nothing; and what the digit finder found is
  read as digits and nothing else, never as a word or a pedal sign. The Hanon pages read 90%
  of their 643 fingerings (87% before) with 4 invented (8 before); the Mutopia pieces 78% of
  119 with 29 invented (36 before).
- A scan's **fingerings** are read with the notes' heads taken out of the ink first: a solid
  blob the size of a head, and the ring around a hollow head's white, an oval wider than
  tall. A digit standing on a head, as a 1 does, was lost with the head, and the two
  crescents of a half note's head, cut apart with its flat top and bottom, read as 2s. A
  stem is a run down the page on past its heads, through two heads of a chord, or from a
  head to a beam and no further, where a 1 standing on a head runs on past it; a 1 is a
  solid stroke no wider than half its height, where a beam's end is a solid block. The Hanon
  pages read 87% of their 643 fingerings (84% before); the Mutopia pieces, 36 fingerings
  invented (53 before). With `EUTERPES_OMR_DUMP` set, a scan's reading also keeps each page
  as the readers see it (`page-N.png`), its staves and staff lines in that picture's pixels
  (`page-staves-N.json`) and the boxes of ink the digit reader looked at
  (`digit-boxes-N.json`).
- The code review notes of the 1.1.0 work are no longer part of the documentation and the
  website; they are kept in `CODE_REVIEW.md`.
- A file of several scores is read once for all of them, so printing and exporting one is much
  quicker: 60 scores are read in about 1 s where they took 11.
- Words set under the music (paragraphs and taglines) are set at LilyPond's text size, a
  little larger than before, and stacked as LilyPond stacks markups. Justified lines no longer
  open wide gaps between their words.
- Instrument names follow the file, as LilyPond prints them: a staff's `instrumentName` stands
  before the first line only, its `shortInstrumentName` before the later lines, and nothing
  stands there when it has none. The full name stood before every line. The first line starts
  the `\paper` block's `indent` in from the margin and the others its `short-indent`; where the
  file sets neither, each line is set in as far as its own names need. Every line was set in as
  far as the first. The option *Abbreviate instrument names after the first
  page* becomes *Repeat full instrument names when there is no short name*, on the desktop and
  on Android, and is kept off or on as it was set.

### Fixed

- A scan's bar read with a tuplet that no note value spans, four semiquavers as a triplet, is
  read as the plain notes it prints when they fill the bar: the figure was a fingering or a bar
  number taken for a tuplet's, and the bar as read did not add up, so the rest of it came out
  as nested tuplets and invented rests. The notes are judged by the value they show, even
  when the engine opened one tuplet bracket after another and closed none. On a page of
  Hanon, seven bars of each hand did.
- A beam across two staves, its stems and the fingerings, marks and words on its notes no
  longer count for where a line stands. LilyPond places the staves before such a beam and keeps
  it out of the line's skyline, so a `Y-offset`, a `system-system-spacing` padding and a page's
  first line are measured without it, and it may reach past the line's ink. In Hanon, whose
  right hand begins each exercise in the lower staff with its fingerings over a crossing beam,
  the first line of exercise 20 stood 4.7 mm too low and three other lines 1 to 2 mm off. A
  line the file does not place keeps the program's spacing, which counts everything, so
  nothing collides.
- Beams stand on LilyPond's quants: the rules that place them count with LilyPond's beam and
  staff-line thicknesses, 0.48 and 0.1 spaces, and only the ink takes Bravura's, 0.5 and 0.13.
  The quant grid (a beam sitting on a line, hanging from one), the distance between beams and
  the shortest stems allowed are all written in terms of those figures, so a beam quanted with
  Bravura's landed a hair off LilyPond's position and, where two placements scored nearly
  alike, on the other one: a beam across both staves of Hanon's seventh exercise stood a whole
  space too high. Every beam moved by a hundredth of a space, so every system of the golden
  display lists changed; a handful of beams whose placements were nearly tied moved to the
  quant LilyPond chooses, checked against LilyPond's own score cards (`debug-beam-scoring`).
- A line placed by `line-break-system-details` lands where LilyPond lands it when its highest
  ink is a clef, a note head or a fingering: the engraver measures a line's ink with the heights
  of LilyPond's own glyphs, which Bravura's do not share. LilyPond's treble clef reaches 1.8
  staff spaces above the top line and Bravura's 1.4, so a line that begins with an empty treble
  staff stood 0.4 spaces (0.7 mm) too high; its fingering digits are 1.12 spaces tall and
  Bravura's 1.03, its heads 1.09 and 1.0. The heights are LilyPond 2.26.0's, printed for
  `tests/fixtures/lilypond/extents.ly`. The golden display lists changed for the 24 systems
  whose highest ink is one of those glyphs, since each moved.
- Fingerings stand where LilyPond puts them: half a space off the heads' ink, the staff's outer
  line or the mark before them, and half a space past the far edge of a beam. A stem alone is no
  support, so a digit may cross it, as in LilyPond, and under a down stem's flag the digit keeps
  half a space from the flag's ink, which curls back over it. The digits stacked on a chord
  stand half a space apart, not a quarter. Before, a digit stood no nearer than 1.2 spaces to
  the staff's top line or the head's centre, and 0.4 from a stem's end whether the stem had a
  beam or not: in Hanon, whose beams run inside the staff, every fingering over a beam stood
  about half a space (0.9 mm) too high, and the lines under them with it. LilyPond's answers
  for the 19 cases of `tests/fixtures/lilypond/fingerings.ly` are what the engraver is tested
  against; the golden display lists of the Chopin nocturne, the only golden piece with
  fingerings, changed.
- Android: on a tablet held upright, Save, Import, Scan, Record and Export were cut off at the
  right of the Write page. Where the ribbon's tabs and these buttons do not fit in one line, the
  buttons now stand above the tabs.
- Android: on a tablet held upright, the bar along the bottom lost the bar and time, the
  microphone and the speaker at its right. Its controls now break onto a second line.
- Beams run and stems end where LilyPond puts them. Each beamed stem has LilyPond's ideal
  length (3.26, 3.5 or 3.6 spaces for one, two or three beams), less when the stems point the
  way their notes would not; the beam is fitted through the ideal ends, its slope damped and an
  arch of notes kept level, and set at the best of the positions LilyPond allows, straddling a
  staff line, sitting on it or hanging from it, never between two lines inside the staff. The
  stems stop at the beam's centre and the inner beams hang 0.81 spaces further in, not 0.75. An
  unbeamed stem is 3.5 spaces long, 4.25 with three flags and longer still with more, and a stem
  pointing away from the middle line while its note stands beyond it is shortened by degrees,
  as LilyPond's are. Beams stood a fixed stem's length from the nearest head, wherever that put
  them against the staff lines, and a lone semiquaver's stem was half a space too long.
  LilyPond's own answers for 134 beams and 120 stems, printed by the probes in
  `tests/fixtures/lilypond/`, are what the engraver is tested against; every system of the
  golden display lists changed, since every stem moved.
- A line placed by `line-break-system-details` stands where LilyPond stands it: the top of
  its ink at the `Y-offset` below the top of the page's music area, on the first page too and
  whatever the titles and words above it. The engraver put its first staff's middle line there,
  ignored the offset on the first page of a single score, and lowered a score begun under
  another to keep its words after it: lines measured on LilyPond's output landed about four
  staff spaces too high, or too low. Now the words of a later score follow the score before
  and its lines keep their offsets. The staff distances a line sets (`alignment-distances`)
  hold whatever its ink does, as in LilyPond; a hand crossing into the other staff moved
  the staves apart.
- A score with `\include` no longer stops on a click on a note from the included file, on an
  error two includes deep, or on moving or transposing several included notes: those say they are
  not written in the text.
- `\include` never looks for a file, and `\image` never for a picture, on another computer
  (`//server/...`). A file included twice is read both times, one saved with a byte order mark
  gives no stray text, and one changed since it was read is read again when the score is opened.
  Marks and words drawn on an included file's notes stay on them when the score is edited.
- A `\score` for MIDI alone (`\midi` and no `\layout`) is left out of the printed book; it was
  printed as a second copy of the music.
- `\omit`, `\hide` and tempo settings written in a later score's music stay in that score; they
  changed the one shown.
- A `\paper` that sets only a footer keeps the page number where the default header has it; the
  number was taken away.
- A repeat sign inside a bar is drawn where it stands, as at the end of the exposition of
  Beethoven's first sonata; it was played but not shown.
- Constant-speed spacing no longer stops when a long instrument name leaves no room on the line.
- Large scores with braces or brackets are laid out about a tenth faster.
- A time signature or bar lines taken off one staff in its `\with` (`\omit TimeSignature`,
  `\hide BarLine`, `\remove Bar_engraver`) are left off that staff; they were drawn.
- A file saved with a byte order mark, as some Windows editors write it, is no longer reported
  as wrong by `euterpes-cli` or on Android.
- Words at a `\mark \markup` keep their alignment, turn, whiteout and placing, as words at a
  note do.
- Ties and slurs that share a note are drawn apart: the tie by the note heads, the slur round it
  and a longer slur round both, and one slur ends clear of where the next begins. They were drawn
  from the same point, over each other.
- A setting given a list of numbers with commas, as LilyPond 2.24 writes it
  (`\set beatStructure = 4,4`), is read whole; the comma was taken for a mistake.
- Words written at a note with `-` (`-"dolce"`, `-\markup`) stand where LilyPond prints them:
  below the staff, or above in an upper voice (`\voiceOne`, `\voiceThree`, the first voice of
  `<< { } \\ { } >>`). They were always drawn above. Words typed in Euterpes, chord names and
  rehearsal letters are now written with `^\markup`, so LilyPond prints them above the note too;
  before, they were written with `-\markup`, which LilyPond printed below. Those written so
  before can still be changed or taken away.
- Words written outside the music before it (a top-level `\markup` above `\score`) stand above
  the music, under the titles, as LilyPond prints them; they were set under the last line.
- A fingering written with `_` (`c4_1`, `<c_1 e>`) is set under the note, and one written with
  `-` goes under it in a lower voice (`\voiceTwo`, the second voice of `<< { } \\ { } >>`), as
  LilyPond prints them; every fingering was set above. MusicXML keeps the side both ways.
  Fingerings on the stem's side of a note stand past the end of the stem or its beam, as
  LilyPond sets them; they were drawn between the heads and the beam, through the stems.
- Words and dynamics between two staves no longer climb into the lines of the staff above when
  the gap is full; the staves move apart to make room.
- A dynamic written with `^` (`c4^\mf`) is set over the staff, as LilyPond prints it; it was set
  under it. MusicXML keeps the side both ways, and taking the dynamic away takes its `^` too.
- `\stemUp` and `\stemDown` hold for notes that `\change Staff` moves to the other staff of a
  piano score, as LilyPond keeps them; those notes took the other staff's stem direction.
- A beam that a voice carries from one staff to the other with `\change Staff` is drawn whole,
  as LilyPond draws it; it was cut into a part on each staff, and a note left alone on one staff
  was drawn with a flag. With no stem direction asked, the beam
  lies between the staves, the upper staff's stems down to it and the lower staff's up. A
  dynamic under such a beam steps aside rather than push the staves apart.
- A markup of space alone, outside the music (`\markup \vspace #2`), ends there; the word after
  it was taken into the markup, so a variable written next (`right = \relative c { … }`) was
  lost and its music shown wrongly.
- `\right-column` sets its words one under another, as `\column` does; they ran on in a line.
- A scanned page that holds the end of one study and the next, in another key, keeps each in
  its own key. The new key was taken for one the recognition engine had missed at the top of
  the page and moved to the first bar, so the first study was read with the second's sharps.
  The thick double bar that ends a study, as the engine writes it, is now read as a final bar.
- A scanned study in 4/4 followed on its page by one in 2/4 keeps its whole bars. The engine
  works a time signature out from the bars of the whole page, so the 2/4 of the longer study
  was declared for both, and every bar of the first was cut in half, its second half lost.
  When most bars of a section plainly add up to another meter than the one declared, that
  meter is taken; a few misread bars do not change it.
- A scanned page printed for two countries is read as it is set: a title given twice side by
  side (`Etuden. | Studies.`) is one title, `Etuden. / Studies.`, not a title and a composer;
  the instruction set in two columns, German and English, is kept whole, line by line, as words
  above the music, where only its last line was kept and its first taken for the subtitle. A
  composer's line with the catalogue number after it (`Franz Wohlfahrt.Op.45, Book I.`) gives
  the composer and the opus apart.
- A scanned bar of plain notes keeps them plain when a smudge or a pencilled figure under it
  was taken for a rest: the recognition engine made triplets of the notes around it, one of
  them of that rest alone, so the bar would add up, or it made them and still left the bar
  short. A tuplet of one note or of rests only is no printed tuplet: where the notes fill the
  bar as written, they stand so and any rest goes.
- Tempo words read over a scanned study (`No 2. Allegro moderato.`) are its tempo mark, printed
  bold above the staff, and a new section begins there; they were words at the note.
- `convert` of a scanned page keeps the sentences found over the music, as a `\markup` before
  the `\score`; the window set them as text, but the command line left them out.
- Bars that a `\break` keeps on one line are packed closer, as LilyPond packs them, when they
  fit at three quarters of their room; the last of them was wrapped onto a line of its own and
  stretched across the page, as in Hanon's No. 20 and the last bar of No. 1.

## [1.2.4] - 2026-12-09

### Fixed

- Windows (Store): the icon is sharp on desktop shortcuts, in Explorer and on the taskbar. The
  package carried the icon only at 44 pixels, which Windows enlarged into a blur; it now carries
  every size from 16 to 256 pixels, and its tiles at each display scale up to 400%.

## [1.2.3] - 2026-12-09

### Added

- Android: the rhythm game, sight-reading and dictation, as on the desktop: three tabs beside
  Practice at the top of the Practice page, with the same levels, bars, tempo, clefs and click on
  the beat. A game's bars are its own, never the open piece; Listen plays them, and a run is
  played on the big *Tap* pad (the rhythm), the on-screen piano, a MIDI keyboard or the
  microphone, marked on the staff and judged as on the desktop. Dictation plays a melody as often
  as wanted and takes the answer on an empty staff in its own tab, written with the desktop's
  dictation tools and never sounding; Check marks it in the desktop's six parts, out of 100, and
  shows the melody under it, its notes green or red, and Play yours plays the answer. The
  answer's lines break where the melody's do, so its bars stand over the melody's even when its
  notes and rests would like more room.
- Android: the on-screen keys play the chosen soundfont's sound, on the Practice page, while
  recording and when a note is written, as the score does. Their notes are rendered once, in
  the background, when the soundfont or its sound is chosen (half a minute or more), and kept;
  until then the keys play the built-in sound.
- A release sends the Android bundle, signed with the upload key, to Google Play's closed test
  when the repository has the Play secrets (`.github/workflows/play.yml`); without them it is
  built and kept as a workflow artifact.
- A release submits the Windows package to the Microsoft Store when the repository has the
  Partner Center secrets, with each listing's "What's new" in its language
  (`tools/msstore_notes.py`); the *Partner Center sign-in test* workflow checks those secrets
  without submitting anything.

### Changed

- A game shown with nothing playing looks again four times a second, not sixty, so it no
  longer keeps the processor busy; it goes back to full pace the moment it plays or a run starts.
- Moving the mouse over the score with a writing tool armed redraws only around the tool's icon,
  not the whole score.
- A text written on the score is laid out once and kept, not again at every redraw.
- A new push to a pull request cancels the checks still running for its older commit; on main
  every run finishes.
- On Windows the update notice waits until the Microsoft Store offers the new version, since its
  Download opens the Store: the website's build asks the Store which version it offers and writes
  it into `version.json` as `"windows"`, and an hourly *Store check* workflow rebuilds the site
  when that changes. The program's one request is unchanged.

### Fixed

- Android: a link written on the score is underlined, as on the desktop, so it looks like one.
- Android: a choice whose words are wider than the screen ends them in an ellipsis, so its
  arrow stays in sight.
- Android: a change of display size (screen density) switches between the phone's and the
  tablet's layout at once; it lagged one change behind, so a phone could be left squeezed into
  the tablet's layout. The Write page's text panel, the Tuner's step buttons and the Options'
  labels follow at once too.
- Android: in Keep tempo, a note let go too soon or held too long is judged as on the desktop,
  counted under the run's results and costing half a note; and the parts are named as on the
  desktop, in the app's language, an instrument's name first.
- A recorded run could lose a key played on the MIDI keyboard at the moment the player cut its
  sounds short, or as the take was being kept.

## [1.2.2] - 2026-12-09

### Added

- Keep tempo, the rhythm game and sight-reading judge how long each note is held: a note let go
  well before its end is *too short*, one held well past it *held too long*, marked in the
  colour of early and late notes and counted under the summary. Keys and MIDI keyboards always
  tell it, with the sustain pedal holding a key let go; the microphone only for an instrument
  that holds its sound, such as a flute or a voice, not a piano or a guitar.
- Android: a release bundle is signed with the upload key named in `android/local.properties`,
  for Google Play.

### Changed

- Leaving the Write page puts down the tool in hand (a note value or symbol, Move, a Bar tool or
  an annotation tool), so none is still armed when you come back. On Android too.
- Android: the Library's button says **Open this piece** and opens it on the Write page, as on
  the desktop; it said "Open to practice".
- The repeat, two-endings, double and final bar line tools say how they work when armed: click
  the first note, then the last, for a repeat; the last bar is the first ending. Every armed tool
  is named as its button names it, never by its command ("barline ||").
- A note held too short or too long counts as half a right note in a run's large figure, so
  100 % means every note right, in time and held its length.
- A wrong key played where a note was due counts once, as wrong; the note is no longer called
  missed as well, and the figure no longer counts the mistake twice. In Keep tempo, the rhythm
  game and sight-reading.
- Android: a build made for testing (`assembleDebug`) carries the music-reading models, so Scan
  works on any phone or emulator it is installed on, not only in the copy from Google Play.
- The games have six levels each, from quarter and half notes alone, or steps in C, G and F
  major, up to ties over the bar line in 9/8 and 12/8, or wide leaps in keys of four sharps or
  flats. A level chosen before keeps its number, which now names an easier level.
- Dictation: a note makes no sound as you place it, which gave the answer away. Once checked,
  **Play yours** plays your answer, and **Play** still plays the melody, so you can hear where
  they part.
- In the Rhythm and Sight-reading tabs, Play in the bottom bar plays the bars, as **Listen**
  does; it started a run. Space and **Start** still start one.
- The games' Level group is the same in every tab: the bars and the clef on one row under the
  level, with no gap after "Bars". Ctrl and the wheel, or Ctrl+Plus and Ctrl+Minus, zoom a
  game's staves, and every game keeps that size.

### Fixed

- In page view, what is drawn or written in the blank of a page stays on that page: it showed on
  the next one, or a click there did nothing. A PDF puts it on the same page too, and a click in
  the blank no longer writes a note into another page's music.
- A picture of a single staff no longer comes in sung by "voice oohs": the engine that reads
  pictures names any lone staff a voice, a guess from the layout, which is now dropped with
  its sound.
- Sight-reading: the computer's keys play the on-screen piano as a run starts, wherever the
  focus was left (another tab, the Bars box); every note was missed.
- Dictation: Undo and Redo in the quick tools and the Edit menu, and Ctrl+Z, follow the answer's
  changes; they stayed grey, following the open piece's.
- The bottom bar shows a game's music playing, and its bar and time; Play pressed again in
  Dictation stops the melody instead of starting it over; Esc stops the bars heard in the Rhythm
  and Sight-reading tabs, as it stops a run.
- After the second click of a repeat, the bottom bar stops saying "Now click the last note".
- Android: Scan shows in a copy of the app without the models that read music, and says so when
  tapped; it was missing with no word why. A picture imported there says the same, not
  "Something went wrong".
- Android: Back closes the Practice page's options instead of leaving the app.
- During a practice run the text is read only and Undo waits for the run to end: a change read
  the score again under the run, and its colours could land on other notes.
- Typing lyrics or chord names note by note keeps up on a long score: the score is laid out
  when the typing pauses or the box closes, not after every word, which took most of a second
  on a symphony while the keys piled up. The box keeps to its note as the score moves.
- Practicing a loop in Keep tempo, the first note of a pass played as the loop came round could
  count as wrong, then missed: it was judged against the pass just ended. It counts for the new
  one now.
- Stop in the bottom bar stops the game shown, its run or its music, as Play starts it.
- Sight-reading follows **Any octave counts** in the Practice tab, as practice runs do.
- Undo keeps the last 200 scribbles, not every one since the score was opened, so a long
  session of drawing no longer makes the program grow.
- A MIDI sustain pedal that sends every depth as it moves no longer floods the notes waiting to
  be judged: only its going down and coming up are passed on.
- The colours that never set red against green mark the notes on the score too, as the option
  promises; the score kept the theme's own green and red.
- Translations: Japanese names a staff 譜表, as musicians do, not 譜 alone; Italian names a
  bar's beat « movimento », keeping « battiti » for beats a minute; French calls the colour of
  early and late notes « ambre » everywhere, since orange marks a wrong note in the colour-blind
  set; an Arabic message reads more naturally.
- Android: the bar and time in the bottom bar no longer flicker on a narrow screen: its digits
  are all one width now, so the line no longer grows and shrinks as the time goes by.

## [1.2.1] - 2026-12-08

### Changed

- Euterpes is in the Microsoft Store: the website shows the Store's badge, which downloads the
  Store's own installer, and the guides say to get it there. The website leaves out Google Play
  until Euterpes is listed there.
- The website and its documentation pages are rebuilt for 1.2.1.
- Two library pieces of the same composer and title are always listed in the same order, by the
  names of their folders. On Linux the order could change from one disk to another.
- The interface tests draw words on Windows however they are run, as the program does.
- The Microsoft Store package is made with the name and publisher the Store gives Euterpes.
- **Faster engraving**, with the same result: a long score is laid out about a quarter sooner,
  and a piece with much pedal is made ready to play sooner.
- Editing is quicker, most on a score of many staves: the Instruments window is brought up to
  date only while it is open.
- The window opens about a third of a second sooner, and the program reserves some 220 MB less
  memory: numpy no longer sets up threads Euterpes never uses.
- An edit reads the score once instead of up to five times: a tap on a long score answers
  several times sooner, most felt on a phone.
- Follow view draws only the part of the line that shows, with the same picture: on a long score
  it moves about three times more smoothly.
- Practice and recording replay no longer slow down as you play: each note played is placed on
  the staff once, not again every frame. Felt most on a phone.
- A mark swept over many notes, or put on every selected one, is applied about three times
  sooner: the score is engraved once at the end, not after each note.
- The window no longer stands still after an edit, an opening or a tempo change while the sound
  is prepared: about two seconds each time on a symphony, a fraction of one on a nocturne.
- The update notice's *Download* no longer opens GitHub's releases page. By how Euterpes was
  installed, it opens the Snap Store, the newest `.deb`, the Microsoft Store (on Windows) or
  the downloads on the website.
- The update notice says in one sentence, in your language, what is new in the newer version.
- The Android and privacy pages are up to date in all ten translations.
- The new messages are translated into all ten languages, and the docs say what Save does when
  another program has changed the file and that annotations stay with their notes.
- The window opens a little sooner: the PDF engine and the download code are loaded when first
  used, not at start.
- Moving the mouse over a dense score takes far less work: the note under the pointer is found
  about eight times sooner.
- Playback redraws only around the cursor, with the same picture: drawing each step takes several
  times less work, most on dense pages.
- A layout made a moment ago is used again instead of being engraved anew: zooming a page back,
  going between Write and Practice and showing or hiding the text are quicker.
- Exporting audio takes much less memory, with the same files: the sound is converted a few
  seconds at a time. Writing a piece of three and a half minutes takes 3 to 15 MB beyond the
  sound itself instead of 74.
- Exporting FLAC takes about half as long, with the same file.
- Typing in a long score's text is far quicker, with the same colors: only what a change touched
  is read again. On a symphony a key press takes a few milliseconds instead of more than a tenth
  of a second, and opening the text is faster too.
- Where Euterpes draws its own icons (Linux), they are drawn about three times sooner, with the
  same pictures: each file is read once, which shortens start-up and a change of theme.
- The Practice, Tuner and Metronome pages use far less of the processor while nothing runs on
  them.
- With a large library the window shows sooner: the pieces are listed just after it appears.
- A library piece's PDF shows its first page at once; the other pages follow a moment later.
- Android: the music, practice and a recording's replay pause when another app takes the sound
  or the headphones are unplugged; unplugged, the metronome and the tone stop too.
- Android: drawing, moving or undoing an annotation no longer lays the score out again; on a
  symphony that took several seconds each time.
- Android: the library's search waits for a pause in typing instead of searching at each letter.
- Android: opening a piece, and the rest of the app, no longer wait while the library engraves
  the preview of a long piece.
- Android: the app starts sooner: the math library is loaded at the first sound made with a
  SoundFont, not at start.
- Android: a library piece's PDF shows each page as soon as it is drawn, not all of them once
  the last one is.
- Android: listening to the microphone takes less of the processor, with the same notes heard:
  each sound is compared only up to the length at which it repeats.
- Android: playing, practicing and the metronome redraw only what moves, which spares the
  processor and the battery.
- Android: the app is about 3.6 MB smaller: files it never uses are no longer packed into it.
- Android: scanning no longer keeps a second copy of its models, some 190 MB of storage. Each
  scan makes the copy while it reads the page and removes it after, so it starts a little later.
  The copy an earlier version kept is removed.
- Android: exporting a very long piece as a PNG or JPEG picture now says that the picture came
  out small, and that a PDF stays sharp.

### Fixed

- Memory no longer grows each time you zoom a score that has pictures: only the size on screen
  is kept.
- Two scores whose pictures have the same file name no longer show each other's picture.
- Android: the microphone is closed if a practice run fails to start.
- Android: unsaved work is no longer lost when Android closes or restarts the app; it comes back
  as you left it.
- Android: a recorded, scanned or imported score now counts as unsaved, so Euterpes asks before
  replacing it.
- Android: a LilyPond file that is not UTF-8 is refused with a message instead of being opened
  with letters replaced, which Save then wrote back over the file.
- Android: Save works after you remove the open piece from the library; it asks for a title.
- Android: saving a library piece can no longer leave it half written.
- Android: the score redraws again as you type in the text panel.
- Library folders keep names written in any alphabet, instead of becoming `untitled`.
- Two pieces of one name added one right after the other are both kept.
- The *Tap* button of the input delay window counts again.
- Fixed a possible crash when measuring the input delay with a MIDI keyboard.
- Practice hears your MIDI keyboard again after you record with it.
- Changing the practice input in the middle of a run opens or closes the microphone to match.
- A single practice effect or soundfont is remembered after restarting.
- Closing *Recordings* while its sound is being prepared no longer causes an error.
- A finished recording asks before replacing changes you made while the Record window was open.
- Saving keeps a file's line endings, byte order mark and non-breaking spaces.
- A file name typed without its extension no longer replaces an existing file unasked.
- Quitting during a LilyPond export no longer loses the file.
- Undo no longer brings back the annotations of the unsaved score open before.
- Opening a file that ends inside its header (`\header { title`) no longer fails half way, after
  which Save could write the previous score over that file.
- Exporting more than about half a minute of music as Ogg Vorbis no longer closes the program.
- Sweeping a whole page, or pressing Ctrl+A, with a mark armed no longer closes the program.
- The *Titles* window no longer writes a name twice into a header field made of several parts,
  such as a composer with the years in small print; OK with nothing changed changes nothing.
- Android: after an edit that changes nothing (OK in *Titles* as it was, or a refused staff
  change), the score answers taps again.
- Importing an ABC or LaTeX file written in the older Windows encoding keeps its accented
  letters instead of showing `�`.
- A damaged compressed MusicXML file (`.mxl`) is reported as unreadable instead of raising an
  error.
- Saving a score that has no annotations no longer leaves an empty `.annotations.json` beside
  it.
- The *View* menu's ticks follow what is shown (pages, follow, themes), however it was chosen.
- An export of a library piece or an unsaved score is offered under its name, not `score`; a
  recording's under the recording's name, without characters a file name cannot hold.
- Closing *Options* no longer engraves the score again when the spacing did not change.
- Transposing, or moving several notes, in `\relative` music no longer changes the octave of other
  notes. A variable read from two places that would need two spellings is refused.
- Repeats that are written out no longer climb an octave at each pass in `\relative` music.
- Repeat endings written inside the repeat's braces are no longer lost.
- A duration on its own (`c'4 4 4`) repeats the note before it instead of disappearing.
- Quotes and backslashes in names, tempo words and lyrics are read correctly.
- Repeats of three or more times, measures that are short, long or empty, and a `\partial` in the
  middle of a piece now work.
- `\transpose` and `\octaveCheck` inside `\relative`, an unquoted `\clef treble_8`, `\afterGrace`
  with a fraction, `\volta`, a beat structure in `\time` and `\addlyrics` after two voices in one
  staff are read as LilyPond reads them.
- Adding a second voice keeps the bar's lyrics, ties, slurs, tuplets and grace notes; typing past
  a full second voice goes on in the next bar.
- Changing one syllable leaves the rest of the lyrics as written.
- Deleting, copying or moving bars takes their lyrics along; copying and pasting keeps triplets
  and whole-bar rests.
- The bar-line tool works where grace notes end the piece, and a key signature is placed in the
  score's own note names.
- MusicXML export keeps a repeat that has a bar line written on it.
- Transposing instruments keep their transposition through MusicXML and MEI.
- Importing ABC and MEI carries an accidental tied over a bar line, and reads MEI's rests of
  several measures and its repeated-measure signs. A long piece imports much sooner.
- A file that ends after `\parallelMusic` is reported instead of raising an error.
- Practicing in tempo no longer counts a miss when two voices share a key.
- The key of a recorded tune is guessed right much more often.
- A damaged soundfont whose presets point at missing sounds is refused with a message when it is
  added, instead of failing when a note first plays.
- A library `metadata.json` edited by hand, with a number as the year or the character, no longer
  raises an error.
- Android: the list of problems shows only the part of a very long line around each problem, so a
  damaged file no longer makes the app handle many megabytes of it.
- Recording from a muted microphone now says so instead of recording silence, as practice does.
- Stopping a practice run or the tuner no longer closes the microphone under a Record window, or
  a run, that is still listening.
- Starting practice on a score with no staff says there is nothing to practice, instead of asking
  you to tick a staff.
- Quitting during a long audio export no longer loses the file: Euterpes closes once it is
  written.
- Asking for a second audio export while one is being made says so at once, not after its
  questions have been answered.
- Save no longer silently replaces changes another program made to the open file: it asks first,
  and keeps the changed file beside it under another name.
- Chord names and words typed above a note are kept as typed: `F#m7` no longer loses everything
  from the `#`. Changing words written without braces no longer overwrites music further on.
- Making a tremolo between two notes no longer deletes what is written between them: a comment is
  kept, and anything else is refused with a message.
- An ABC tune with a repeat sign both before and after its first ending (`:|[1 ... :|[2`) imports
  as that repeat with its endings, instead of as a score with errors.
- Error messages say in plain words what went wrong when a file is not UTF-8 text, a folder to
  save into is gone, a library piece is moved onto a folder of the same name, or a recording was
  deleted by other means.
- In Arabic and other right-to-left interfaces the writing screen works again: the score, the
  music of exercises and recordings and the LilyPond text read from the left, and the text
  panel's edge and arrow sit where the panels meet.
- A damaged MusicXML, MEI, ABC or MIDI file asking for an impossible octave, number of staves,
  dots or length no longer makes the import use gigabytes of memory: the value is brought within
  reason, or music longer than 20,000 bars is refused with a message.
- A text with an enormous duration such as `R1*999999` no longer takes most of a minute and
  hundreds of megabytes to read: the multiplier is cut to 20,000 whole notes and reported as a
  problem.
- Opening a file with braces nested thousands deep reports a problem in the text instead of
  raising an error.
- Annotations stay with their notes when music is added or removed before them, instead of
  moving to other notes, on the desktop and on Android.
- The *Save* button of the program's questions is worded as the File menu: in French it said
  *Enregistrer*, the word used for recording.
- Android: words typed in the text panel are no longer lost when a note is changed on the score,
  or Undo is used, right after typing them.
- Android: exporting a long piece as WAV or MP3, and playing or exporting a long recording, no
  longer run out of memory: the sound is made and written a block at a time, with the same result.
- Android: a very long piece is exported as a JPEG instead of failing: its picture is made no
  taller than the format allows.
- Android: changing the metronome while it ticks no longer leaves two ticking at once, and the
  same for listening stopped and started again at once.
- Android: typing on while a long score is still being read or drawn no longer leaves Undo steps
  that do nothing.
- Android: a second tap or drag on the score while it is still being drawn again is ignored,
  instead of being read against the new layout, where it could change another note.
- Android: restarting a practice run that records closes the recording of the run before, a MIDI
  keyboard opened twice no longer gives each note twice, a microphone that stops answering is
  reported, and keeping the unsaved score no longer holds up the screen.
- The text's colors stay in place after an emoji or a musical symbol such as 𝄞, and typing `%{`,
  a quote or `#(` colors the lines it takes in at once, not only as each is edited.

## [1.2.0] - 2026-12-08

### Added

- **LaTeX blocks on Android.** *Write ▸ Annotations ▸ LaTeX block* places one on a phone, and
  *Edit* changes it. A phone has no TeX, so it draws the block itself: its formulas as MathML in
  the phone's web view, its words with the common text commands (bold, italic, sizes, accents,
  line breaks, lists). It is kept as a picture the size of the desktop's, so it shows alike on
  both; what the phone cannot draw is named in the block's window, to be put right. A LaTeX block
  is now drawn in the text's colour on Android, as on the desktop.
- Three **exercises**, each a tab of the Practice page with a staff of its own; none touches
  the open piece. Their music is made like a phrase, at three levels: a bar comes back, another
  answers it, a half close in the middle of longer ones, and a held note at the end; melodies
  come home to the tonic by step.
  - The **rhythm game**: a few bars to play in time after a bar of clicks, on any key of the
    computer, the *Tap* button, a MIDI keyboard or the microphone. Only the timing is judged,
    as in Keep tempo; each note is coloured on the staff, and the end gives the share in time.
    *Listen* plays the rhythm on a woodblock of the program's own.
  - **Sight-reading**: a few bars never seen, in the clef chosen, played once in tempo after a
    bar of clicks; the pitch and the timing are judged together, as in a practice run.
  - **Dictation**: hear a short melody and write it on the tab's own staff, with the writing
    tools in the tab's ribbon (and Undo). *Check* gives six marks, each on its own (intervals,
    pitch, rhythm, articulation, dynamics, rests and ties), their sum out of 100, and the
    melody under the answer, each note green or red.
  - Space starts a run and Esc stops it; the choices of each exercise are remembered.
- **Scan a page on Android:** *Scan*, beside Import (in the ⋮ menu on a phone), photographs a
  page with the camera app, and homr reads its music on the phone in a minute or a few; the
  score opens as a new one, not saved yet. Import, *Add a piece…* and a photo shared from the
  gallery read a PNG or JPEG picture the same way. The phone reads what the desktop reads of a
  picture, note for note: the notes, the marks, the pedal and the words (title, composer,
  *dolce*, chord names). Nothing leaves the phone, and the app asks for no camera permission;
  the usage reporting the ONNX Runtime library would start on its own is left out, with the
  network-state permission it asks for, so the app's one use of the internet stays the
  soundfont download.
  The models come with the app from Google Play.
- **Recordings import on Android:** Import, *Add a piece…* and a recording shared from a recorder
  app (WAV, MP3, FLAC, Ogg, Opus, M4A, AAC) are listened to on the phone as the desktop listens,
  and the notes heard become the score. Android's own decoders read the sound; nothing leaves
  the phone. MEI and ABC files are read on the phone too.
- **Soundfonts on Android** (*Options ▸ Sound*): add any SoundFont 2 file, or download the
  desktop's list (Light, Standard, Best and the playful ones, each checked against its SHA-256).
  The score plays in the sound chosen, each staff in its own instrument, rendered by the
  desktop's own synthesiser on the phone; the built-in sound plays until the render is ready,
  then gives way to it at the same moment. WAV and MP3 exports use the soundfont too.
- **FLAC export**, from the window (*Export ▸ Export as FLAC*) and from the command line
  (`export` and `render` to a `.flac` file): the WAV's 16-bit samples exactly, in about half the
  room, written by the program's own encoder (numpy only, nothing to install). The file carries
  the copy of the score in a comment block, as every export does.
- **Ogg Vorbis export**, from the window (*Export ▸ Export as Ogg Vorbis*) and from the command
  line (`export` and `render` to an `.ogg` file): a small, open format, about a sixth of the
  WAV's size, encoded by libsndfile, which now ships with the program (`soundfile`). The copy
  of the score rides in the file's comments.
- A tremolo over a run of notes: the two-note tremolo tool (*a~b*), clicked on the first note
  of a run and then on its last, makes a tremolo of each two notes in turn, and takes them all
  away again.
- An **Accessibility** page in Options. The size of the whole program (100 to 200 %) is put
  on Qt before the application is made and is used from the next start, offered like a new
  language; a scale set with `QT_SCALE_FACTOR` in the environment wins. *Calm motion* is one
  switch that stops the throb, the awaited chord's breathing, the shake, the bursts, the
  fireworks, the bouncing cursors (they stand as dot and emoji) and the tutorial spotlight's
  pulse. Verdict colours can leave red and green out of it: blue in time, yellow or ochre
  early or late, orange wrong, a set for light themes and one for dark ones, over the
  program's theme and the score's alike. The stylesheet rings the control the keys act on,
  and every focusable button of the main window has an accessible name.
- The words of a scanned picture are read: the title, the composer, a catalogue number, a
  subtitle and the tempo word over the first staff of the first page, and on every page the
  words over, under and between the staves (*dolce*, *cresc.*, *poco rit.*, *a tempo*), each
  set at the note where it begins. A text reader does it (RapidOCR, with three PP-OCR models
  that come with the program, 32 MB) that runs on this computer and downloads nothing.
  Before, only a PDF that held its words as text gave them.
- The hairpins of a scanned page are read too: each crescendo and decrescendo drawn over, under
  or between the staves is set from the note where it begins to the note where it ends, and one
  a line break cuts in two goes on into the next line. homr, which reads the notes, leaves them
  out.
- The sustain pedal of a scanned page is read too: *Ped.* puts it down at the note under it and
  the star lets it up; a *Ped.* while it is down, its star unread, lifts and presses again.
- A file dragged from Explorer or a file manager onto the window opens, if it is a LilyPond
  score, and is imported otherwise (a recording, a scanned page, MusicXML, MIDI). Dropping a
  file used to do nothing at all.
- German note names: Options offers German letters beside Letters and Solfège, H for B and B
  for B♭, wherever the program names a note or a key; on Android too (the tuner, the piano,
  the colours of the note names), where the tuner's A4 and *Pitch of A4* are named as chosen.
- Android: *Open with* Euterpes, and *Share* to it. A LilyPond, MusicXML, MIDI or LaTeX file
  from a file manager, a mail or another app comes in as the current, unsaved score, as one
  imported on the Write page does; unsaved changes are asked about first.
- Android: the desktop's *Instruments* window: add a staff; move a staff up or down, rename,
  remove or extract it; check its range against the instrument that plays it (a note out of
  range, tapped, is chosen and shown) and give it that instrument. *Titles* edits the header
  as one Undo step, and *Transpose* goes by an interval or to a key, for the chosen notes or the
  whole score. Extract part and Transpose used to be shown but did nothing.
- Android: *Loop* repeats the bars of the chosen notes, shaded on the score, and keeps them
  through edits; *Solo* plays one staff alone; out of Edit, a tap on the music puts the cursor
  on the note there for Play to start from.
- Android: the Write tab's *Selection* section, as the desktop's keys: select all notes, and
  move the chosen ones up or down a step or an octave. *Options ▸ General* opens the
  documentation and a problem report, as the desktop's Help menu.
- Android: *Record*, as on the desktop. Play on the screen's keys, a MIDI keyboard or the
  microphone, with the tempo, time signature, rounding, metronome and count-in chosen, and the
  notes come out as a new score, not saved yet, written as the desktop writes them: chords,
  both hands on two staves, ties, rests and the key. A note is timed against the clicks as the
  speaker played them, less the input delay *Calibrate* measures. *Record* used to be shown
  but did nothing.
- Android: Undo and Redo take back annotations too, drawn, written, moved or removed, in the
  order things were done along with the text's edits. Before, a stroke could only be removed
  by choosing it and deleting it.
- Android: the text's problems, as on the desktop. Errors and warnings are marked in the text
  panel, and a warning button in the bottom bar, with their count, selects the next one in the
  text and tells it in a window: which of how many, its line and what is wrong, with *Next
  problem*. Before, opening a score only said how many errors it had.
- Android: on a tablet, the text is made wider or narrower by dragging its slide tab sideways,
  as the desktop's divide, and keeps its width the next time. The score keeps at least a third
  of the screen.
- Android: the desktop's symbols and emoji, and its Tempo window. *Text* has a ☺ beside its
  box that opens the grid of music signs, arrows, maths, punctuation, accented letters and
  emoji; the palette's ☺ opens it at the emoji and puts the one tapped above the note. *Tempo*
  asks for a word, chosen from Grave to Presto or written, and the crotchets a minute, each
  optional, a word offering its usual speed. Before, both were a bare line to type in.
- Android: a file that holds several pieces, as a LaTeX document may, asks which one to take,
  as the desktop does, on Import, Open with and *Add a piece…*. Before, the first was taken
  without a word.
- Android: the text and the score follow each other's cursor, as on the desktop. A note tapped
  on the score is selected in the text panel, and the text's cursor put on a note chooses it on
  the score and brings it into view.
- Android: a LilyPond file opens in place, as on the desktop. Opened from a file manager or
  with Import, it is the file itself, its text unchanged, and Save writes back to it wherever
  Android lets Euterpes write; elsewhere Save puts it in the library, as before. A file outside
  the library keeps its text, not its annotations.

### Changed

- The English text names note values one way, the American way already used by the note palette:
  quarter notes, eighth notes and sixteenth notes in the time signatures, the exercise levels,
  Record's tempo and rounding and the tempo mark, on the desktop, the phone and in the guide,
  where crotchets, quavers and semiquavers were left. Translations are unchanged.
  `tools/i18n.py rename` carries a reworded string's translations over.
- The roadmap is retired. Beyond bug fixes, only two things are planned, now told in the README:
  method books offered by the installer, and more accurate PDF import.
- The guides, the README, the tutorial and the website's landing page were checked against
  the program, sentence by sentence, and brought up to date with this version. PRIVACY.md now
  also names the Tectonic download for LaTeX blocks and the chiptune soundfont's address.
- The website and *Getting started* point to Euterpes on the Snap Store, with its badge.
- The website's screenshots were taken again from this version, on the Epitaph of Seikilos: the
  Write page with its text readable beside the score, Practice with its panel and piano, the
  tuner, the metronome, the library with the piece's preview, the Instruments tab and the
  tutorial, in the light and the dark theme.
- The website's download section opens each system with its store: the Microsoft Store for
  Windows, Google Play for Android (a row of its own) and the Snap Store for Linux, each with the
  store's own badge, kept with the site. The installers and archives of the GitHub release stay
  beside them. The install steps and the line under the title name the three stores and the
  three systems, in every language of the site.
- The website shows the Android app: *On your phone too*, after the gallery, puts its Write,
  Practice, Tools and Library pages in phone frames, in the light and the dark theme, with the
  Google Play badge under them. The screenshots' descriptions now name the Epitaph of Seikilos
  they show, and the desktop pictures keep their own proportions (the page gave most of them a
  taller height than they have). The tuner is shown without the 0 its gauge has lost.
- **Scans and pictures are read by homr, in place of Audiveris.** On fifteen test pieces homr
  gets more notes right in pitch and length (73 % against 64 % on the five held out) in about
  two thirds of the time, and the Seikilos epitaph of the library comes in note for note. It
  runs in a process of its own, beside the program, with its three models in the package
  (157 MB, where Audiveris, its Java runtime and its text data took 229 MB), and Stop ends it.
  It reads no words itself (a text reader beside it does, see above), and it finds fewer
  articulations and dynamics than Audiveris did. A PDF page it finds no music on is
  left out and the others kept. The *Get Audiveris* window is gone with it.

- A recording being imported shows how much of it has been listened to, and Stop stops it.
- The tuner's "A4 =", its Long tone tip and Options' pitch of A4 name the note as Options
  chooses (La4 in Solfège); they said A4 whatever was chosen. Transpose writes its keys with ♭
  and ♯ (E♭ major), not "flat" and "sharp".
- Russian: the Write page is «Ноты»: it was «Запись», as Record and Recording are.

- The German, Spanish and Arabic translations (desktop catalogues and Android strings) were
  hand-reviewed: wrong terms fixed, literalisms rewritten, accents restored; Arabic saw the
  largest corrections (~261 desktop values). The French and Italian followed: French note
  values and a few phrasings corrected (8 desktop, 2 Android values), Italian saw 47 desktop
  and 10 Android values rewritten, including the broken Euterpe story lines. The Japanese
  (33 desktop, 8 Android values) and Korean (8 desktop, 4 Android values) followed, fixing
  wrong terms and stiff phrasings. Brazilian Portuguese (7), Russian (23 desktop, 6 Android,
  with proper CLDR plural categories) and Simplified Chinese (40 desktop; 148 Android strings
  still in English were translated) closed the review of all ten locales.
- A second full review went over every locale's guides (22 pages each), website strings and
  Android strings as well as the app: labels in the guides now match the buttons they name
  (the practice groups Part, Tempo and Input, *Long tone*, the cursor-delay option, the
  *Epitaph of Seikilos*), and stiff or wrong phrasings were rewritten in all ten. The German
  website now says *du*, as the app and the guides do. The short labels were then checked
  against the code that shows them, which caught words translated in the wrong sense: "Right"
  (a note played right) as the direction in Portuguese, "Scroll" as a verb, "Theme" as a
  musical theme in German, the dynamic *p* as the instrument in Russian, tempo as rhythm in
  Arabic, and about thirty more. A random sample of 734 units found 98.8 % correct (95 %
  interval 97.7–99.4 %); the README says so.
- The Arabic, Russian, Japanese, Chinese and Korean Android strings were reviewed beside the
  screens that show them and the desktop's words for the same things: 185 labels put right.
  The Russian Tools page is «Утилиты», no longer named like the Instruments window.
- The Arabic, Japanese, Korean, Russian and Chinese guides to Android and to importing and
  exporting caught up with the English: Scan, the MEI and ABC imports, the FLAC and Ogg Vorbis
  exports and the building steps, with the app's own labels throughout.
- Every translated guide was compared with the English and brought up to it, in all ten
  languages: practice and its exercises, the command line, the architecture notes, importing and
  exporting, and the Android page, which now tells of soundfonts on the phone.
- The guides, the program's new messages and the landing page are translated again after the
  1.2.0 review of the English: the Appearance page of Options, the exercises' keys, soundfonts on
  Android, the importers' errors and the Snap Store, in all ten languages. Some unclear English
  was reworded (rounding the rhythm in Record, the dot, German note names in the tuner).
- *Fit the window*, the paper that follows the window, is translated; it showed in English in
  every language. The messages after adding a staff or changing its instrument name the
  instrument as the menu does, no longer through an unrelated string ("Piano" was the dynamic).
- The English guides name the controls as they are: the practice groups, *Long tone* in the
  tutorial, *Delay the cursor to match the sound*, *Your soundfonts*, and the update notice
  points to Help ▸ Check for updates at startup, not a Tools menu that has no such item.

- Android: the on-screen piano of Practice reaches the whole 88 keys, A0 to C8, not only C2 to
  C7. A phone still shows two octaves and a tablet five, and arrows at its ends move along it.
- **Options has OK, Cancel and Apply**, as Windows' own settings windows: a change waits for
  Apply (greyed out until something changes) or OK, and Cancel forgets it. Stepping the
  *Printed score size* used to lay a large score out again at every 5 %; it now does so once,
  on Apply. Buttons that act on files (soundfonts, the library's folder) still act at once.
- *Repeat* and *Repeat with two endings* arm like the other tools: click one, then the note the
  repeat starts on and the one it ends on (or sweep across the bars). They used to act at once
  on the bars already selected, and only said "Click a note first" when none were.
- *Legato* stands with the Articulations under Marks, where the other marks drawn onto
  notes are, no longer among the note values.
- With a note value armed, the ledger lines the note would need where the pointer stands
  are drawn faintly under its icon, above or below the staff, so where it lands is seen
  before the click.
- Android: *Two pages* and *Horizontal* join the View tab's Pages group, as on the desktop;
  practice's bars, shadows, bursts and word boxes follow the spread of two sheets.
- Android: the app sleeps between the screen's frames while nothing moves (no music, metronome,
  tone, listening, practice run or replay), where it used to wake at every one of them, 60 to
  120 times a second, as long as it was open. The text panel colours a large score's text again
  only when the text changes, not at every move of the cursor.
- Android: the tempo goes from 25 to 400 % in steps of 5, as on the desktop, where it stopped at
  200 % and moved by 10.

### Fixed

- Linux: choosing a ribbon tab could shift the row by a pixel and bring up scroll arrows beside
  the tabs.
- Building from source: the type check finds `latex2mathml` after installing the development
  requirements, the Android 16 KB check passes on a build of one processor type, and a ribbon
  test allows for Linux's wider font.
- The dependency audit skips the 42 advisories of Pillow 12.3.0 listed in the CI workflow: homr,
  which reads scanned pages, does not yet accept the Pillow that fixes them.
- The tuner's gauge loses its 0, which ran into the edge of the note wheel above it; the wheel's
  pointer marks the middle. On the desktop and the phone.
- A soundfont damaged in a part read only when a note first needs it is reported as damaged, on
  the desktop as on the phone, instead of stopping the playback or export with a programming
  error.
- Opening a file built oddly, or to do harm, gives the ordinary "could not be read" or opens what
  makes sense, instead of a programming error, a freeze or the memory filling up:
  - ABC or MEI with a tuplet of no notes, a mark at an impossible beat, or music nested hundreds
    of levels deep;
  - a few characters of ABC asking for millions of bar rests or one enormously long note;
  - an MEI key of millions of sharps;
  - MusicXML or MEI declaring XML entities, refused before anything is expanded;
  - a carried copy of the score that would unpack to gigabytes.
- A LilyPond preview page that declares XML entities is read by the same careful parser as an
  imported file, so it is refused in any text encoding (it then gives no click links) instead of
  being expanded.
- A scanned page whose opening key signature was missed no longer turns a printed natural into a
  sharp or flat.
- Putting the score's copy into an exported file can no longer leave a broken file when the disk
  fills up: the export stays as it was first written.
- On Android, the soundfont sound:
  - a font damaged inside no longer closes the app when the score plays; the phone says so
    and goes on with the built-in sound;
  - a WAV or MP3 export is no longer called off by typing, a tempo change or Solo meanwhile, and
    a long one goes to the file without being held in memory;
  - adding a font with the name of one already there keeps the old one if the new is unusable;
  - an interrupted download leaves no hidden file behind, and the download no longer names the
    phone's model to the server;
  - after an update the score is played afresh, not from a sound kept by the old version, and
    closing the app stops a render still going.
- On Android, a cancelled scan or recording import no longer spoils the next import, and two files
  of one name no longer overwrite each other while read; Solo keeps its part when staves are moved
  and lets go when its staff is removed; saving a file back where it came from can no longer
  leave the end of the old version after a shorter text.
- When reading a scanned or photographed score breaks, the cause is written to the log instead
  of being thrown away, and no longer looks like "no music found"; the words, hairpins and pedal
  marks left unread on a page are logged too. Pictures left by a reading the program was closed
  in the middle of are cleaned up at the next scan.
- Cancel stops a scan on the phone within moments and frees its memory, so the next photo is
  read at once.
- The word reader of scanning can no longer download anything, on the computer or the phone:
  all it needs comes with Euterpes.
- Dictation and Sight-reading no longer crash at level 3 with one bar, nor at every start
  afterwards; a melody of one note sits on its clef's staff, not far above the bass staff.
- Dictation marks only what is written: the given first note no longer earns points on an
  empty answer, both halves of a tied note show green when right, and a dynamic on a tied note
  is marked.
- Dictation's answer staff has a tie tool (‿, under Note): level 3 melodies hold notes over the
  bar line, and there was no way to write one.
- In the Chinese, Japanese, Korean and Arabic guides, bold labels followed by a colon or a
  particle (**Expected:**, **Rename…** and the like) showed their asterisks on the website, or
  made the wrong words bold. A test now renders every guide as the website does and fails on any
  stray `**`.
- On Android, what the staff's tools say ("Nothing armed: a tap selects", "Bar 2 of 3", "3
  selected", "Copied 3", a refusal) was English in every language; it is now in the app's
  language, and says *tap* where the desktop says *click*, as does the Instruments window's
  range check ("Tap one to see it").
- On Android, a loop from the first bar of a line no longer shades a strip past the end of the
  line before.
- On a phone, a ribbon section with more buttons than fit across (*Selection*: *Down an
  octave*) squeezed the last one into a column a letter wide; it now goes on a second row.
- On a phone, the windows were laid out as on a tablet: the Record window's keyboard showed five
  octaves, each key too narrow for a finger. It now shows two, as the Practice page does.
- On a phone, a setting's name in *Options* could break one letter to a line beside a wide
  control (*Note names*); on a narrow screen the name now stands above its control.
- Android: *Open to practice* in the Library opened the piece on the Write page; it opens on the
  Practice page, which shows at once, before the score is engraved.
- Android: the Write page's hint "Reading: drag to move, pinch or double-tap to zoom" stayed
  over the next page shown; it goes with the Write page. A search of the Library lets go of a
  piece chosen before that it does not find, whose details stood beside pieces they were not
  about. *Options* keeps the page last shown, between runs too, as Tools does.
- A pickup no longer stands alone on the first line, spread across it, when the first full bar
  does not fit beside it (Chopin's nocturne on a phone): the two share the line, closer
  together, as long as no two notes touch; where even that cannot be, the pickup keeps its
  own width.
- The ribbon is as tall as its tabs and groups: height left over went to the row of tabs, which
  stood apart from its groups, by more on one page than on another. The Practice page's two
  input switches stand apart instead of running into each other.
- No more scroll arrows beside the ribbon's tabs after going from one page to another: the
  import, record and export tools kept or gave up their names for the tabs of the page left,
  and their names pushed the tabs of the page shown under arrows in a window with room for
  them.
- Android: *Text* left empty clears the words above the note, as its prompt and the desktop
  say. It said "Nothing was written" and left them.
- A scanned page keeps its staccatos: a dot standing alone was dropped as a speck, which lost
  most of a melody's staccatos (the Chopin nocturne kept 41 of 191, now 146). Only a lone dot
  where a slur begins or ends, which is the slur's end, is dropped now.
- The paper's tooltip in Options and the Writing guide say *score*, not "partiture", which is
  no English word; the Tuner guide's flute goes sharp as it warms, in every language, not flat.
- After recording, German names the rounding with its capital ("auf Sechzehntelnoten (1/16)
  gerundet"); every language's name had been lowercased whole.
- A LilyPond file's own short names for marks are read as it defines them: with `sn =
  \sustainOn` and `sf = \sustainOff`, as Mutopia's Chopin Mazurka writes, `\sf` lets the pedal
  go. It was read as a sforzando, and the pedal was lost.
- A count is worded as its language counts: "Copied 1", "{count} selected", the pages saved or
  previewed, the pieces of a file, the notes outside a range and the sharps or flats of a
  practice suggestion take the plural of each language (Russian and Arabic have three and six
  forms). The Transpose window's keys on Android read E♭ and F♯, in German letters B and
  H, as the desktop's; the practice panel's heading is *Recording*, the text-size tips name
  Ctrl+Plus and Ctrl+Minus as the menu does, and the unit of a delay is translated.
- Android's practice suggestions were in English in every language; they are translated.
- Why a file could not be imported or a page could not be read (a damaged MusicXML file, an
  MEI or ABC file with no music, a MIDI file timed in frames, homr's missing models), the
  phone's own refusals, Import's file filter and the soundfont names Light, Standard and Best
  in Options were in English in every language; they are translated. The practice switch for
  the note at the cursor is called one way in the panel and in Options, and the recording
  status names the *Stop and make the score* button.
- Android 8.0: the light theme's navigation bar could hide its own buttons, as a light bar
  needs Android 8.1; there it is black now.
- In Arabic, the arrows of a menu path point from right to left (◂), as the text reads; they
  pointed the other way (▸), in the program and in the guides.
- The translated guides tell of Android's new windows, Loop, Solo, Help and German note names,
  and their Composition page names the Instruments tab.
- Android: the pictures of scores and of annotations were kept in memory for as long as the app
  ran, those of every score opened and of every version of a text block; they are kept within
  32 MB each now, the least recently drawn let go first.
- Android: the ribbon's section names and the names its long press gives the symbols were in
  English whatever the language, and so were the messages of the instrument commands; they are
  translated, and the keys are named in letters or solfège as Options says from the start.
- A screenshot, or a picture cut out of a book at a few hundred pixels, whose staff lines
  stand under 10 pixels apart and grey enough to vanish when the picture is binarised, reads,
  and reads right. Such a picture is measured first and drawn again at once, with Lanczos
  resampling (which keeps noteheads, dots and thin beams apart), at two sizes (lines 17 and
  21 pixels apart), binarised so grey lines count as ink; Audiveris reads both at the same
  time and the reading whose bars add up more often is kept. The Chopin prelude that was
  reported reads 37 of its 48 notes right instead of 15, its first system no longer lost; the
  Elgar 57 of 65 instead of 44; each in about 15 s instead of 40 to 50. Pages of six Mutopia
  pieces drawn at 96 and 120 DPI, from which nothing was read, now read. Pictures with
  transparency (as screenshots often are) are read as ink on white paper.
- The notes before a key signature Audiveris missed at the start take its sharps and flats:
  the Elgar cut-out's first F is F sharp.
- An instruction printed over the music of a scanned page ("Do not play this too fast...")
  comes in as a text block above the first staff, which can be moved, edited or removed,
  instead of a title running off the page.
- Turning a grace note into a rest (with the *Rest* tool or Delete) left a grace rest that
  stopped the engraving with "min() iterable argument is empty". A grace note has no rest:
  it is taken out, with the *acciaccatura* or *appoggiatura* before it, and a grace rest
  that comes from elsewhere is drawn as nothing instead of stopping the engraving.
- Slurred notes are heard joined: each sounds on briefly into the next, as legato does, and the
  last note under the slur lets go on time. A slur used to change nothing in playback.
- Russian: "Метроном" capitalised like every other menu entry.
- The keyboard shows all 88 keys, A0 to C8, instead of five octaves.
- A wheel's zoom bursts lay the score out once, at the zoom they reach, so turning it
  no longer relays the whole engraving once per step.
- The ribbon's tabs ask for the width their names really paint: the theme pads every
  tab, Qt's own hint never counted it, and the last name was cut in two even in a
  window with room to spare. A chosen tab is painted heavier and grew when chosen,
  pushing the tools beside it; every tab reserves that width now, so choosing one
  moves nothing and no arrow shows on an ordinary screen. The quick tools stand at
  the far left, before the tabs, as a word processor's do, square icons like the
  marks tools; the corner tools give their names up when the row runs short, and a
  truly short window still scrolls the tabs under an arrow.
- A scanned page whose key signature the engine missed at the start no longer reads in
  C major until the bar where it finally declared it: one late declaration on a staff
  that opens in the plain key is that key from the first bar. The reported Elgar cut-out
  now reads in D major from the first note, sharps and all.
- The two accidentals of such a missed key signature, which the engine read as a chord
  of grace notes before the first note, are taken out again: a piece declaring a key
  later, with none at its opening, has no ornament there. The Elgar cut-out opens on
  its half note, not on a chord that is not on the page.
- The words of a scanned page are the titles they are, not a mark on the first note. A
  tunebook's line above the first system ("91. Edward Elgar, Pomp and Circumstance"),
  where the page has no other title, is the score's title; the credit lines a page
  prints at its head, which the engine cut to one sentence, are read whole, the first
  as the title and the one under it as the subtitle.
- A title or subtitle wider than the page is set on as many lines as it takes, centred
  one under the other, instead of running off both edges of the sheet.
- Double-clicking words at a note above the first line of music edits them, instead of
  opening the titles, which their height used to be taken for.
- The notes Audiveris leaves out of a measure it numbered with a letter ("4C") are put
  back; the letter used to stop the whole repair.
- A MusicXML file that keeps time with 0 divisions is refused with a reason, not
  "Fraction(1, 0)".
- The SVG export draws its words and glyphs as filled outlines, so a viewer without
  the fonts shows the score instead of empty squares.
- The bar below shows, while a sound export renders, how far it has gone.
- Windows: renaming, moving or deleting a piece or category in the Library could fail with
  "Access is denied", now and then. The Library watches its folders to notice changes made
  outside the program, and on Windows a watched folder is held open; it lets go of them while
  it changes one.

## [1.1.0] - 2026-12-02

### Added

- **Two pages and horizontal pages**, under *Page x of y* in the View tab's Pages group: two
  sheets side by side, as a book's spread (the arrows turn both at once), and the sheets turned
  sideways, to landscape. They combine, and the choice is kept. On the desktop and on Android.
- **Page numbers, a header and a footer**, in Options (View): where the number stands (or none),
  the number of the first page, whether the first page has one, a header from the second page on
  and a footer on every page, where `{title}`, `{composer}` and `{page}` stand for the score's own
  words. They show on the screen's sheets and in the PDF. Page numbers now show on the screen too,
  and a PDF numbers its pages in the margin.
- **LaTeX text blocks find their program**: the one named in Options (General ▸ LaTeX), then
  `pdflatex` or `xelatex` on the PATH, then a small engine (Tectonic) the program can download
  when you ask, as soundfonts are; nothing is downloaded otherwise.
- Freehand scribbles and moving them switch from View to Edit, and Undo and Redo take them back
  and do them again, in order with the edits of the text.
- The name of a piano (two braced staves) stands in the middle of its two staves.
- While the sound is prepared before playing, the mouse shows the wait cursor.
- **Playful soundfonts to download**, under *Just for fun* in Options (not in the installer): an
  8-bit chiptune one, a toy keyboard and a cartoon set, all freely licensed.
- Page margins: the instrument names of a score stand inside the sheet's left margin, where they
  used to hang over its edge (and were cut off) while the lines stopped short on the right.
- **Printed score size**, in Options (Score view): how large the music is on paper and in the
  PDF, as a percentage of the automatic size, apart from the zoom of the screen. A larger size
  can need more pages; a line of music too tall for the sheet is made smaller to fit.
- **On Android**: page numbers, a running header and footer, the printed score size and the
  abbreviated names, in Options and on the Write page's Score tab; a PDF takes the size of the
  paper chosen, no longer always A4.
- **Abbreviate instrument names after the first page**, in Options (Score view), off at first:
  the pages after the first name each staff by its short name (`shortInstrumentName`), as
  printed orchestral scores do.

### Changed

- **The Snap Store gets the stable release**: the snap is built at stable grade and published to
  the `stable` channel, no longer `beta`. The README, the website, the FAQ and the package
  metadata no longer call Euterpes beta software.

### Fixed

- A cadenza (`\cadenzaOn` … `\cadenzaOff`) with a spacer after it, as in the library's Beethoven
  symphony, drew an empty bar after it in every staff. LilyPond puts no bar line there until a
  whole bar has gone by, so the spacer belongs to the cadenza's bar; Euterpes now does the same
  (unless the score asks for a bar line with `\bar`).
- Large scores engrave much faster (the symphony's pages 5.4 s to 3.8 s and its follow view
  66 s to 9 s on the desktop; the concerto's pages 36 s to 8 s); Mutopia's two-line copyright
  block shows as two lines in the footer.
- The strict type check now runs in CI and covers the LilyPond parser too.
- **Large orchestral scores print on about as many pages as LilyPond's**, not twice as many: a
  score of twelve staves or more is drawn with smaller staves, and a line of music too tall for
  the sheet is made smaller to fit, in place of running off it. The library's Beethoven symphony
  takes 52 A4 pages (LilyPond's 49) and the concerto 103 (LilyPond's 102).
- Slurs and ties bend round the accidentals and turns under them, tempo words and their dashed
  lines move clear of slurs, and lines of music stand a little closer together.
- Android: switching back to a view of a large score is immediate (each view is kept), the
  score is laid out while its sound is prepared, and a follow or scroll view draws only what is
  on screen. Opening new text no longer keeps the previous library piece's Save target, which
  could have saved the new score over it.
- Android: *Orpheus' Journey* speaks the phone's language (it was English in every language),
  and shows "·", "−" and "⋮" where it showed "Â·", "â" and "â‹®". A drop-down list keeps its
  width whichever item is chosen, so the Metronome's controls no longer jump to another line
  when its view changes. Italian: "Pendolo", not "Pendulo".
- Notes hidden with `\hideNotes` are no longer drawn, nor the slurs and beams that reach them; a
  slur around them is kept whole.
- Brackets end in curved hooks, and a brace inside a bracket stands to its left without touching
  it or the instrument names.

- The window can be snapped to half of a small screen on Windows: its smallest width was 784
  pixels, wider than half of a 1280-pixel screen; now 588. The ribbon's tabs scroll under
  arrows when there is no room, and the bar at the bottom drops its *Tempo* caption, its
  *Constant speed* box (still in Options) and the metronome's name, in that order.
- Choosing another language in Options offers to start Euterpes again, which uses it; the
  choice used to be kept and seemed to do nothing until the next start.
- The Key group of the ribbon names its keys in solfège when Options says so (Sol, Si♭, in the
  buttons, their tips and the *Another key…* list).
- Piano and forte sound closer together: the gap between *pp* and *ff* was 21 dB with a
  soundfont and 16 dB with the built-in sound; it is now 15 and 12.
- An instrument keeps its sound when a score goes through MusicXML or MIDI: a violin part saved
  and opened again played as the piano, because neither format carried the sound. MusicXML now
  has it (`midi-program`) and MIDI's program changes are read; a part named for an instrument
  (*Violino I.*, *Flauti*, *Corni in Es.*, *Basso.*) in a MusicXML file or a scan plays that
  instrument.
- Importing a scanned PDF: music in triplets with the sign only on the first bar (the nine
  eighths of each bar of *Jesu, Joy of Man's Desiring*) lost the last three notes of every bar,
  because Audiveris leaves them out of its MusicXML; they are put back from the sheet it saves
  and the bar's notes are made triplets. A tempo mark such as "♩ = 120", which the engine reads
  as the word "J 120", is a tempo, and one above the first bar plays from the start.

## [1.0.0] - 2026-12-02

### Added

- **Android:** Practice, with the on-screen piano: your part, waiting for you or keeping tempo,
  loops that speed up, marks on the score, results and what to practice next. It also takes a
  MIDI keyboard or the microphone, measures the input delay, and has the desktop's shadow, pulse,
  length bars, effects and cursor styles. Runs can be recorded, watched and heard again, and
  exported as WAV.
- **Android:** write notes by tapping the staff, choose several notes (press and hold, or hold
  and drag a box), and delete them. The Move tool drags notes to another pitch, beat or staff, and
  the Bar tools add, move, duplicate, empty and delete bars.
- **Android:** lyrics and chord names are typed in a box under the note tapped, going note by
  note as on the desktop.
- **Android:** Options has the desktop's pages, with note names, paper and spacing, coloured
  notes, own colours, the score's theme, the text editor's choices, starting on the last piece,
  the warning before an export that loses something, and a copy of the score in exported files.
  A Black theme.
- **Android:** MP3 export, of a score and of a practice recording.
- **Android:** the piano's C labels follow the note names chosen in Options (Do5, not C5).
- **Android:** the screen stays on while music plays or practice listens.
- **Android:** the View tab's page turning sits with the three views, greyed out outside Pages.
- **Android:** Options is laid out as Tools is: its pages side by side, a swipe from one to the
  next, under a pill title that marks the page shown and switches by a tap.
- **Android:** linked words in a score (as the Seikilos epitaph's Wikipedia line) open in the
  browser when tapped; the adventure's card can be dragged by its title; the Move tool takes a
  note grabbed within a finger's width, so that a drag near it no longer scrolls the page.
- **Android:** the score shows as pages, as one long scroll or as one line that slides past
  the cursor, and notes can be spaced by time (*Constant speed*).
- **Android:** *Orpheus' Journey*, the desktop's adventure, with its story and pictures and its
  tasks worded for touch; offered at the first start and kept under *Options*.

### Changed

- **Android:** editing is the desktop's: a symbol arms and each tap applies it, instead of
  choosing a note first. The repeats arm too; only Cut, Copy, Paste, Delete and Duplicate act
  on the notes chosen.
- **Android:** the Write tab is the desktop's: the *Pitch* and *Add a note* buttons are gone
  (Move and the note values do their work), and the clipboard has the desktop's icons.
- **Android:** on a phone each ribbon tab has a row of sections (Marks: Articulations,
  Ornaments…) and shows the symbols of one at a time.
- **Android** (alpha) carries the program's version, and its tuner listens from 40 to 4300 Hz, as
  the desktop's.
- **Android:** the Metronome and the Tuner share a Tools page, switched by a swipe or its title.
- **Android:** the Composition page is gone; an Instruments tab on Write adds instruments and
  changes them.
- **Android:** the Tuner is the desktop's, with its note wheel, goal note, and the chart and summary
  of the session. The Metronome clicks with the score while it plays, and has a count-in.
- **Android:** the Library is the desktop's, with search, a preview of each piece, categories to
  make, rename, move and remove, and *Add a piece…* for LilyPond, MusicXML, MIDI and LaTeX files.
- 4/4 and 2/2 print as C and ¢, as LilyPond prints them; `\numericTimeSignature` keeps numbers.
  MusicXML keeps the choice both ways.
- Plain eighth notes are beamed together across a whole bar of 3/4 and half a bar of 4/4, as
  LilyPond beams them.

### Fixed

- Writing an imported score as LilyPond text keeps a clef, key or time change that falls on a note
  inside a triplet or other tuplet group, where it moved to after the group.
- MusicXML import puts the end of a hairpin written on spacer rests in the voice its start is in,
  so the text, which pairs them within a voice, no longer loses both.
- A transposition that changes inside a part (the horns of Beethoven's Third Piano Concerto, from E flat
  to C) sounds from where it is written, instead of the last one applying to the whole staff.
- `\musicglyph #"scripts.ufermata"` in a mark is read as a fermata, as the quoted spelling is.
- A PDF of a score of many staves (Beethoven's Fifth) is drawn smaller so each line fits its page
  and clears the page number, instead of running off the foot of the page.
- Instrument names stand clear of the braces and brackets before the staves.
- An octave sign over several voices of one staff is drawn once, as LilyPond does.
- **Practice, Wait for me:** keys struck before the music gets to a note no longer count for
  it, right or wrong. A run of keys struck ahead used to play the next notes for you, so the
  music stopped waiting, and to mark them failed.
- Practice offers each staff under its instrument name (Flute, Horn in F), as the score names it,
  not as "Staff 4 (bass clef)"; two staves of one instrument are told apart by their number.
- Instrument names are measured at several sizes, so none is cut off at any zoom; a name of
  several words is set on two lines when that makes its column narrower.
- **Android:** Legato and Emoji work; hairpins, octave signs and repeats with two endings take a
  first and a last note; the unfinished Scribble tile is gone.
- **Android:** instrument names are no longer cut off at the edge of a phone's page, nor wide
  symbols such as *D.S. al Coda* in the ribbon.
- **Android:** letting go of a dragged note no longer says that something went wrong.
- *Rest of the same length*, clicked on a note, now makes it a rest instead of doing nothing.
- **Playback ▸ Solo** plays one staff alone.
- Double-click a chord name above a note to change it.
- Notes a staff's instrument cannot play are drawn in red on the screen.
- Drag a note across and up or down at once to move it in time and pitch; selected notes that
  follow each other move as a block.
- Tremolos between two notes (`\repeat tremolo`) are drawn as one, with a tool to make them, and sound as the two notes in turn.
- Practice suggestions also tell of a part that goes wrong far more than the others, and of a habit of playing early or late.
- Lines of words such as *poco ritard. - - -* (`\startTextSpan`) are drawn, and `euterpes-cli check --left-out` lists what the text keeps without showing.
- Cadenzas (`\cadenzaOn` to `\cadenzaOff`) are one bar, set on one line even when the music has to be packed tight.
- A dynamic written inside words (*sempre pp*) is set on the words' line, as LilyPond sets it.
- Two orchestral scores join the library: the openings of Beethoven's Fifth Symphony and Rachmaninoff's Second Piano Concerto.
- Laying out a large score is ten times faster: a seventeen-staff concerto takes half a second, so edits to big scores appear sooner.
- PDF import joins a part name printed over two staves (*3 Tromboni e Tuba*).
- **2nd** gives a bar a second voice, with a rest to click and write notes into.
- Tools that draw a pedal line or a trill line from one note to another.
- *rit.*, *rall.*, *accel.* and *stringendo* change the tempo of playback gradually; the metronome
  and practice follow.
- A guitar part imported from a PDF sounds at its true pitch, no longer an octave high.
- LilyPond files whose chord names are held in a variable beside the notes open again.
- LilyPond files that use `\scaleDurations` open with their notes in the right bars.
- Importing no longer fails on a tempo printed as a range, such as 63–76, or without a number.
- Hairpins keep clear of barlines and look higher up for room, so fewer of them cross notes.
- Rendering with a large soundfont uses less memory: the samples kept in memory are capped, and
  notes share them instead of copying them.
- Pieces that a newer version ships reach a library made by an older one, once; a piece you
  delete is not added again. This is so on Android too.
- The library's Beethoven *Symphony No. 5* and the new *Piano Concerto No. 3* are the whole first
  movements from hand-typeset LilyPond sources, in place of readings of scans that were full of
  errors. The *Rachmaninoff Piano Concerto No. 2* reading, which was too, is gone.
- PDF import no longer invents most staccato dots (the ends of slurs and specks): one that stands
  alone is dropped. A fermata under a note is no longer read as a caesura.
- A multi-bar rest comes back from MusicXML as the bars it fills, not as one long bar.
- LilyPond files open that write `\repeat "volta"`, the old `#'a #'b` override path, `-|` and
  `^|`, `\shape`, `\tupletSpan`, `\compressFullBarRests` or a negative decimal as a value.
- Staves are spaced from what is drawn: where the notes, marks or words of one staff touched
  those of the staff under it, the line is drawn again with room between them.
- Words that a slur ran through are moved clear of it.
- The trill line, the pedal line and the two-note tremolo tools take a first note and a last one,
  as the slur and hairpin tools do; they wrote nothing before.
- Instrument names are no longer cut off at the left of the page.
- A PDF whose page crashes Audiveris, or that has a page it cannot use, is read a page at a time,
  a failing page drawn again at another size, and the pages that were read are joined.
- A turn with its accidentals (the Chopin gruppetto) is drawn as the stack the page shows; a turn
  set as a sign in a markup is the turn ornament.

### Known limitations

- The built-in engraver spaces and breaks lines differently from LilyPond: large scores take more
  pages, and a few rarer constructs are left out.
- Printed music read from a scan needs checking. On a test set of fifteen pieces about two notes
  in three come out right; two-staff pieces are read almost perfectly, dense orchestral and piano
  pages much less.
- Android is an alpha: it has no import of scans or recordings, no soundfonts, and no LaTeX text
  blocks.

## [0.9.0] - 2026-12-01

The first public beta, for Windows and Linux.

### Added

- **Writing.** A score is a LilyPond text file, edited as text or on the staff: notes, rests,
  chords, ties, slurs, tuplets, grace notes, articulations, dynamics, fingering, pedal, lyrics,
  chord symbols, repeats and more, with undo throughout.
- **Reading and engraving.** A built-in engraver with page, scroll and follow views, and
  print-quality PDF through LilyPond when it is installed.
- **Playback.** A built-in synthesizer or a SoundFont, a sound for each instrument, rendered ahead
  of playing, with tempo from 25 to 400 per cent, loops, count-in and a metronome.
- **Practice.** With a MIDI keyboard, the on-screen keys or a microphone: wait for me or keep
  tempo, delay calibration, loops with a tempo ramp, and suggestions for what to practice next.
- **Tuner** and **metronome** pages.
- **Library** of pieces with eight to start with, and a composition page for fourteen instruments.
- **Import** of MusicXML, MIDI, LilyPond in LaTeX files, printed scores in PDF (experimental,
  through the included Audiveris) and recordings (experimental).
- **Export** to PDF, PNG, JPEG, SVG, MIDI, MusicXML, WAV, MP3 and LilyPond.
- **Command line:** `euterpes-cli` checks, converts, exports and renders scores.
- **Interface and documentation in eleven languages**, six colour themes, and *Orpheus' Journey*,
  an adventure that teaches the program.

### Known limitations

- The built-in engraver spaces and breaks lines differently from LilyPond, and leaves out some
  rarer constructs. In places, hairpins cross notes.
- Large scores use much memory while rendering, and edits to them take a few seconds to appear.
- Imported scans and recordings need checking.
