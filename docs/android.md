# Euterpes on Android

Euterpes runs on Android tablets and phones through **Chaquopy**, which embeds Python in a normal Android
app: native Kotlin and Jetpack Compose screens, laid out as the desktop's, drive the same Python
core the desktop uses through the Qt-free facade [`euterpes.mobile`](../euterpes/mobile.py). Why:
[ADR 7](adr/007-android-with-chaquopy.md).

## Status (alpha, tablets first, phones begun)

Checked on a tablet-sized emulator (1280 × 800 dp, landscape), light and dark, 23 November 2026:

- **The window** as the desktop's: the rail of pages (Donate and Options at its foot), the page,
  and the bottom bar (play, stop, loop, solo, tempo from 25 to 400 % in steps of 5, the
  metronome, the bar and time, sound).
- **Playing**, as on the desktop: out of Edit, a tap on the music puts the cursor on the note
  there, and Play starts from it. *Loop* repeats the bars of the notes chosen, shaded on the
  score, until it is switched off; an edit keeps the same bars. *Solo* plays one staff alone, or
  all parts.
- **Soundfonts**, as on the desktop (*Options ▸ Sound*): add any SoundFont 2 file from the
  phone, or download Light, Standard, Best or the playful ones from the desktop's list (the
  download is checked against the file the list names, and is the one time this goes on the
  internet, only when asked). The music plays in the sound chosen, each staff in its own
  instrument when the soundfont has it; WAV and MP3 exports use it too. Android's own
  synthesizer cannot load a soundfont, so the phone renders the score's sound first, with the
  desktop's synthesizer, on a thread of its own: the built-in sound plays until it is ready
  (a note shows how far it is), then gives way to it at the same moment of the music. The
  sound is written as it is rendered, so a long score needs no more memory than a short one.
  The last three sounds rendered are kept, so playing the same thing again starts at once.
  The on-screen keys play the chosen sound too, on the Practice page, while recording and as a
  note is written: their notes are rendered once in the background when the soundfont or its
  sound is chosen (half a minute or more) and kept, and the built-in sound plays until then.
- **Open with and Share:** a LilyPond, MusicXML, MEI, ABC, MIDI or LaTeX file opened from a
  file manager, or shared from another app, opens in Euterpes as a new score. A recording (WAV,
  MP3, FLAC, Ogg, Opus, M4A or AAC), shared from a recorder app or chosen with Import or *Add a
  piece…*, is listened to on the phone as the desktop listens to one, and the notes heard become
  the score: one tune, sung or played on one instrument, comes out best. Android's own decoders
  turn it into sound the core reads, and nothing leaves the phone. A file that holds several
  pieces, as a LaTeX document may, asks which one to take, as the desktop does; so do Import
  and *Add a piece…*. A LilyPond file, opened from a file manager or with Import, opens as
  itself, its text unchanged, and Save writes back to it, as on the desktop, wherever Android
  lets Euterpes write; elsewhere (a file shared from another app, say) Save puts it in the
  library. A file outside the library keeps its text, not its annotations.
- **Scores that include files:** where a LilyPond file opened this way reads others with
  `\include`, Android lets Euterpes read only the file chosen, so it asks for the folder the
  score is in, or for the files themselves. It reads copies of them, kept in the app's private
  storage, remembers the folder for next time, and never writes to the included files. *Save*
  in the library keeps the score's own text, without them.
- **Write:** the ribbon (Write, Marks, Score, Instruments and View tabs; New, Open, Save, Import,
  Scan (when the app has its models), Record and Export at its right), the LilyPond text coloured as on the desktop with its slide tab (tap it to hide
  or show the text, drag it sideways to make the text wider or narrower; the width is kept), and the
  score engraved by Euterpes' own engraver on A4 sheets with 2 cm margins: pinch to zoom, drag to
  scroll, Fit, page turning, and a cursor following playback. The score is light whatever the
  program's theme, as on the desktop. A phone has no View tab: its views are in the ⋮ menu, under
  *View*, in Edit and out of it.
- **Editing, arm then apply, as on the desktop** ([ADR 9](adr/009-read-and-edit.md)): a symbol
  of the ribbon arms and stays pressed, a line under the ribbon says what is armed, and each tap
  on a note applies it; the same symbol again, or *Stop*, puts it down. A note value writes
  where you tap on the staff and changes the length of a note you tap. Legato, hairpins and
  octave signs take two taps, the first note and the last, as the repeats do for the first and
  last note of their bars. The Write tab includes Move, the Bar tools, note values, rests,
  accidentals and the Clipboard (with Delete, a key on the desktop). The desktop puts the
  note values, rests and accidentals on its separate Notes tab. The Marks tab
  has the articulations, ornaments, dynamics, words, repeats and pedal; the Score tab the clefs,
  keys (*Another key…* lists all thirty) and metres. A long press on a symbol names it. A phone
  shows one section of a tab at a time, named in a row under it, and Edit opens on the note values.
- **Aiming a note:** with a note value armed, a tap writes on the nearest line or space. Hold the
  finger on the staff instead, and the note shows where it will be written, with its name above
  the finger, and sounds at each new pitch; move the finger to aim (the note goes up and down at
  half its speed) and lift it to write. Off the staff nothing is written.
- **Words:** *Lyrics* or *Chord* arms; a tap on a note opens a box under it, as on the
  desktop, and puts the tool down. For lyrics Space goes to the next note and a hyphen joins
  the syllable to the next; the keyboard's Done or ✓ writes and closes, ‹ and › go back and
  on (Shift+Tab and Tab on an attached keyboard), ✕ closes without writing. A phone hides its
  bars while the box is open.
- **Text, emoji and tempo, as the desktop asks for them:** *Text* asks for the words above a
  note, with a ☺ beside the box that opens the desktop's grid of symbols and emoji (music signs,
  arrows, maths, punctuation, accented letters, emoji): a tap writes one where the cursor is.
  The palette's ☺ opens the grid at the emoji, and the one tapped goes above the note. *Tempo*
  asks for a word, chosen from Grave to Presto or written, and the quarter notes a minute, each
  optional; choosing a word offers its usual speed.
- **Annotations**, in the Write tab's *Annotations* section: *Freehand* with the *Pen* (colour,
  width, opacity), *Text block*, *LaTeX block* and *Move annotations*. A phone has no TeX, so
  it draws a LaTeX block itself, its formulas as MathML in the phone's web view and its words
  with the common text commands, kept as a picture the size the block has on the desktop; what it cannot
  draw is named in the block's window (see [Writing music](writing.md#annotations)).
- **Choosing notes:** with nothing armed a tap chooses a note. Press and let go to add one to
  the selection; press, hold and drag to draw a box (with a tool armed, the box gives it every
  note inside). Only Cut, Copy, Paste, Delete and Duplicate act on what is chosen, as the
  desktop's selection commands: they never arm. The Write tab's *Selection* section, as the
  desktop's keys, chooses every note and moves the chosen notes up or down a step or an octave.
- **Move:** the hand of the Write tab arms, and a finger put on a note drags it: up or down for
  its pitch (named as it goes), sideways for its beat in its own voice, or onto the other staff
  of a piano. A note of the selection carries the whole selection. Dragging elsewhere still
  moves the page.
- **Bars:** *This staff* or *All staves* arms and the bar lines show ⊕ signs: tap one to add a
  bar there, tap a bar to choose it (it is tinted; press and hold to reach to another), and drag
  a bar sideways onto another to move it. The *Bar actions* menu inserts, duplicates, deletes,
  empties or moves the bars chosen.
- The tools are the desktop's own (`euterpes/core/editing/`). Undo and Redo stay at the top
  whatever the tab, and take back annotations too (drawn, written, moved or removed), in the
  order things were done. The text panel is editable too: the score follows once typing pauses.
  Its errors (on red) and warnings (on amber) are marked as the desktop marks them, and the
  bottom bar's warning button, with their count, shows the next: selected in the text and told
  in a window with its line, *Next problem* going on to the one after. The text and the score
  follow each other's cursor, as on the desktop: a note tapped on the score is selected in the
  text, and the cursor put on a note in the text chooses it on the score and brings it into
  view.
- **Instruments**, the tab that took over the Composition page, as on the desktop. *Instruments…*
  opens the desktop's window: add a staff for one of the instruments; choose a staff to move up
  or down, rename, remove or extract as a part of its own; and say who plays it, which checks its
  range (a note out of range, tapped in the list, is chosen and brought into view) before *Use
  for this staff* gives it the instrument's name, sound, clef and transposition. *Titles* edits
  the dedication, title, subtitle, composer and opus as one Undo step. *Transpose* goes by an
  interval up or down, or to a key the nearest way, for the chosen notes or the whole score.
- **Three ways to show the score**, as the desktop's, on the View tab (on a phone, ⋮ ▸ *View*): *Pages* (sheets of the
  paper chosen), *Scroll* (one long strip, its lines as wide as the view at the zoom you
  have, laid out again when you zoom) and *Follow* (one endless line without the titles, which
  slides past the cursor held still at a fifth of the way in, the clefs, key and time held at
  the left over the bars passing under them). *Constant speed*, in the bottom bar, spaces
  the notes by time so that the cursor moves at one speed, in any of the three. The choice is
  kept. In *Pages*, *Two pages* shows the sheets two at a time, as a book's spread, and
  *Horizontal*, on a tablet, turns the sheets sideways, to landscape, as on the desktop. The music
  in view stays in view when the way it is shown changes, or the screen turns.
- **Edit or read:** *Edit* (beside Undo) switches between editing and reading the score: out of
  Edit, one finger moves the music any way and flings it on, two pinch, a double tap zooms in
  or back to the sheet's width, and nothing is chosen or armed. A phone shows the ribbon's tabs
  only in Edit. Android's *Back* goes one step out at a time: from another page to Write, then out
  of the tool in hand, the text and Edit, and only then out of the app.
- **New and Save**, as on the desktop: New starts from the desktop's short melody; a bundled
  piece opens as a copy, so its first Save asks for a title and keeps it as the player's own
  under *My Scores* in the library (its pictures with it), and later saves write back there. A
  star before the title marks unsaved changes, and New or opening a piece asks first whether to
  save them. A recorded, scanned or imported score is unsaved from the start.
- **Unsaved work stays.** Android may close an app in the background, or make its window again,
  at any time. A score with unsaved changes is kept meanwhile in the app's private storage,
  outside backups, and comes back with its text, its annotations and where Save writes. Undo's
  history, the tempo, the solo and the loop are not brought back.
- **Export**, the desktop's list, each asking where with Android's file picker: PDF on the chosen
  paper with page numbers and running header and footer, one tall PNG, JPEG or SVG picture (the SVG
  carries the music glyphs as outlines and the pictures inside it, so it needs no font), MIDI, WAV (the
  soundfont chosen, or the built-in sound: the desktop's additive synthesizer, carried into
  Kotlin in `Rendering.kt`), MP3 (the same sound,
  at 192 kbit/s, through LAME: `lameenc`, which Chaquopy's package index has built for Android),
  MusicXML and a copy of the LilyPond text.
- **Record**, as the desktop's: play a piece and Euterpes writes it down as a new score, not
  saved yet. Choose what to play with (the on-screen keys, a MIDI keyboard or the microphone,
  which hears one note at a time), the tempo in quarter notes a minute, the time signature, the
  note value to round the rhythm to, and whether the metronome clicks, with up to four bars of
  count-in; press *Start*, play after the count-in, then *Stop and make the score*. The notes
  are written as the desktop writes them, by its own recorder and notation
  (`euterpes/mobile_recording.py`): chords, both hands on two staves, ties over bar lines,
  rests, and the key guessed. The window's piano can be played whatever the input, two octaves
  on a phone. A note is timed against the clicks as the speaker played them, less the input delay
  that *Calibrate* measures in Practice. The microphone is analyzed and never recorded, the
  notes you played are kept in memory only, and a take stops after twenty minutes.
- **Scan**, beside Import (in the ⋮ menu on a phone): the camera app photographs a page, and
  homr reads its music on the phone, as the desktop reads a scan, in a minute or a few (a bar shows
  how far it is, and Cancel calls it off). The score opens as a new one, not saved yet. Import and
  *Add a piece…* read a PNG or JPEG picture the same way, and a photo shared to Euterpes from the
  gallery opens so too. They read a PDF as well, chosen or shared: Android draws its pages, and
  homr reads one after the other into one score, so ten pages take ten times as long; the screen
  stays lit meanwhile. The desktop reads a PDF made by a music program from the signs the file
  holds, faster and with fewer mistakes; the phone reads every PDF as a scan. The phone reads what
  the desktop reads of a picture, with the same readers (homr and RapidOCR): the notes, the marks,
  the pedal and the words (title, composer, *dolce*, chord names). Nothing leaves the phone: the
  picture is deleted once read, and the app itself never opens the camera, so it asks for no
  permission. homr's models and the text reader's come with the app from
  Google Play, in an asset pack; each scan copies them into the app's storage (about
  205 MB) and removes the copies when it ends, and their memory is given back too.
- **Library**, as the desktop's: a search box (title, composer, number or folder), the folder
  tree, the chosen piece's details with *Open this piece*, and its pages (up to twelve, from its
  PDF, or engraved by the core without one). A long press makes, renames, moves (*Move to…*, in
  place of dragging) or removes categories and pieces; removing a piece deletes its files, since
  Android has no bin. *Add a piece…* reads a LilyPond, MusicXML, MEI, ABC, MIDI or LaTeX file, a
  recording or (when the app has its models) a PDF or a PNG or JPEG picture of a page, and asks for its details. The library lives in the app's storage: there is no choosing its folder. A phone
  shows the details under the tree and the pages over the whole screen (*Preview*).
- **Practice**, as the desktop's: tick your part; *Wait for me* or *Keep tempo*; hear your part
  too, sound the notes you play, any octave; loop bars, starting slower and speeding up; Start,
  Stop and Restart (the bar's Play does the same); judged notes coloured on the score, the awaited
  ones in the accent colour; the result, the last note and *What to practice next*, kept on the
  device. It is played on the on-screen piano, the whole 88 keys from A0 to C8 (five octaves
  showing on a tablet, two on a phone, with arrows to move along), with the bottom bar's tempo and the Metronome's count-in. The desktop's own practice
  service judges it (`euterpes/services/app_practice.py`) on a silent player; the app sounds the parts
  to be heard from a MIDI file kept in step with it. The input is the on-screen keys, a MIDI
  keyboard (USB or Bluetooth, through Android's MIDI service) or the microphone, one voice; and
  *Calibrate* measures the input delay by tapping along with clicks. *On the score* shows the
  notes played as a shadow, makes the note at the cursor throb and draws note lengths as bars;
  Options holds the effects of a note hit (shake, halo, glow, sparks, stars, hearts, fireworks),
  their palette, and the cursor's look (bar, dot, bouncing dot, emoji), as the desktop's. *Record this
  run* keeps the run on the device, with the microphone's sound when that is the input;
  *Recordings…* replays it on the score, lists its mistakes, renames, deletes and exports its
  sound as WAV or MP3. There is no video export.
- **Rhythm** and **Sight-reading**, tabs over the Practice page, as the desktop's games: a few
  bars never seen before at a level (one to six), with how many bars, the tempo, the clef for
  sight-reading and *Click the beat*; *Listen* plays them after a bar of clicks, *New rhythm*
  or *New bars* makes others, and *Start* plays a bar of clicks, then judges every note as it
  comes. The rhythm is tapped on the Tap pad (or any key of the input: the pitch never counts),
  held its length; sight-reading is played once, in time, at the written pitch, on the piano or
  the input. The result, the counts and the colours on the staff follow. The bars are a
  document apart: the open piece is never touched, and a game's runs are neither remembered for
  *What to practice next* nor recorded. The games' words are the desktop's, in its
  translations.
- **Dictation**, the third tab, as the desktop's: a short melody never heard before at a level
  (one to six), with how many bars, the clef and *Give the first note*. *Play* plays it after a
  bar of count-in, as often as wanted, and *New melody* makes another. The answer is written on
  an empty staff of its own in the tab, with the desktop's dictation tools (note values, the dot
  and the tie, rests, accidentals, articulations and dynamics), armed and tapped on the staff as
  on the Write page; the notes chosen move a step or an octave, or turn into rests with Delete.
  Nothing sounds as a note is written. Undo, Redo and Clear work on the answer alone. *Check*
  marks it in the desktop's six parts, with the sum out of 100 (tap a part for what it judges),
  and shows the melody under the answer, its notes green where the answer has them at the right
  pitch and moment and red where it does not; *Play yours* then plays the answer. A phone keeps
  the tools in sections under the answer and the level, bars, clef and first note under
  *Options*; a tablet sets them in bars over it. The open piece is never touched.
- **Tools:** the Tuner and the Metronome on one page of the rail. Swipe left from the Tuner
  to reach the Metronome, right to come back, or tap their names in the title, which marks the one
  shown. The pendulum's stick and the tuner's wheel take drags that start on them.
- **Metronome**, as on the desktop: drag the pendulum's stick to set the tempo (silent while held,
  beating from where it is let go), tap it to stop; 30 to 250 a minute, beats per bar, accent,
  tap tempo, and a count-in of up to four bars before the score. It is the one metronome of the
  bottom bar: while the score plays it clicks with the score's beats (wood blocks written into the
  MIDI file that is played), and otherwise it ticks on its own.
- **Tuner**, as on the desktop: the wheel of notes, turned by dragging it, tapping beside the visor
  or the step buttons, with the cents needle inside and *Listen* in its hub; *Set as goal note*;
  A4 from 400 to 480 Hz; the reference tone, held or struck, for each instrument's strings or any
  note; and the chart and summary of the session. The YIN pitch tracker
  (euterpes/dsp/pitch.py, in Kotlin in `Listening.kt`) listens from 40 to 4300 Hz; the core keeps
  the session. Leaving the tuner stops listening and the tone. Android asks for the microphone the
  first time; nothing heard is kept.
- **The microphone's global mute** in the bottom bar, as on the desktop: muted, nothing listens.
- **Options**, in the desktop's pages. *General*: note names (letters, German letters or solfège), starting on
  the last piece (on unless switched off), the copy of the score kept in exported files (not in a PDF) and the warning of
  what a format cannot hold, Donate, and the desktop's Help menu (*Documentation*, *Report a
  problem…*, both in the browser). *Appearance*: the themes, accent, text and selection
  colours of one's own, the score's theme, the text editor's size and line breaks. *Score view*:
  paper, orientation, margins, printed score size and spacing (a tablet's sheets and the PDF; a phone lays the
  music out to its width), and notes coloured to read them. *Practice*: the run's mode, input
  and switches, the slow loop, the input delay, effects and cursor. *Sound*: silence, the
  microphone's mute, count-in, the pitch of A4, the soundfonts, and the picture's delay behind
  the sound (0 to 500 ms, set by ear with the metronome ticking). The desktop's language,
  library folder, update check, LaTeX program, microphone choice and Accessibility page are not
  here.
- **Printed score size** is a percentage of the staff size the file sets
  (`set-global-staff-size`), or else of the automatic physical size, separate from
  screen zoom. A larger value may need more PDF pages; a system too tall for a sheet is reduced
  to fit. On phones the on-screen sheet is narrower than the paper chosen for PDF.
- **A file's own paper** wins: the sheet and margins its `\paper` sets are used in place of those
  of Options, on a tablet's sheets and in the PDF.
- Instrument names follow the file, as LilyPond prints them: a staff's `instrumentName` before
  the first line, its `shortInstrumentName` before the later ones, and nothing there when it has
  none. **Repeat full instrument names when there is no short name**, off initially, sets the full
  name before every line of a staff without a short name.
- **Page decorations**, in *Options ▸ Score view* and the Write page's Score tab, apply to the
  on-screen page view and PDF export. Choose page-number position or turn numbers off, whether to
  number the first page, and the first number. Running header and footer templates accept `{title}`,
  `{composer}`, `{page}` and `{pages}`; the header starts on the second page.
- **Orpheus' Journey**, the desktop's adventure, offered once at the first start and kept under
  *Options ▸ General* (resume, restart). The story, the order of its eleven chapters and what
  solves each are the core's (`euterpes/core/quest.py`), shared with the desktop; the app words
  each task for touch, outlines the control to use and watches for the task to be done. A phone's
  card folds to its task as soon as you reach past it.
- **Views of the beat**, as on the desktop: besides the pendulum, a bar of beats, a swinging
  ball, a circle and a polygon (Metronome, *View*); a tap on them starts and stops the metronome.
- **The metronome behind the score**, as on the desktop: *Show it behind the score* on the
  Metronome page, with its size. It shows pale behind the notes, in the view chosen there, while
  the metronome ticks. The paper, the metronome and the notes are three layers, so a frame of its
  swing draws neither of the others again.
- **The icon** is adaptive, made from the desktop's drawing (`tools/lyre.svg`) by
  `tools/make_icon.py`: the launcher masks it to its own shape, and themed icons tint the lyre.
- **Phones** (one app, which takes the phone's layout on a screen narrower than
  600 dp or lower than 480 dp, and switches at once when a tablet turns or a phone unfolds):
  Write, Practice, Tools, Library and Options (≡) along the bottom, with shortcuts to the Tuner
  and the Metronome in the bar of controls; a slim top bar with the page's name (the score's title
  on Write, with Edit, Undo, Redo, the text and the file commands; on Tools the two names to
  switch between);
  the ribbon's tabs along the foot of Write, each opening a row of its sections (Marks:
  Articulations, Ornaments, Dynamics and so on) and above it the symbols of the one chosen,
  the score still in sight to tap notes in; the text in place of the score; and the score
  engraved on paper 100 mm wide, so the staff keeps a readable size and the music reflows to
  the screen. Play, stop, where the music is, the Tuner, the Metronome, the tempo (its menu holds
  the metronome's switch), the microphone and sound stay in sight. The Library sets the details
  under the tree; the Metronome's controls wrap, and the Tuner's cards scroll.
- **A phone on its side** has the pages along the left, the title and the playback controls in one
  bar, and the tools beside the music instead of under it: the ribbon in Edit, the choices of
  Practice and its games, the Metronome's controls beside its picture, the Tuner's tone and chart
  beside its dial, a piece's details beside the library's tree. The score is laid out for the
  wide screen.

Not yet on Android: in Practice, choosing loop bars on the score and exporting a recording as
video; the FLAC and Ogg Vorbis exports; and the tuner's tone in a soundfont (it is the plain one).
The ghost of a note that the desktop shows as the mouse hovers comes here while a finger is held
on the staff.

## Building

The Gradle project lives in `android/`.

- Install the Android SDK (API 36 and build-tools 36.0.0), NDK 30.0.16248370, JDK 17 or
  newer, Python 3.13, Bash, and GNU make. First build the local LAME wheels from the repository
  root (replace the NDK path):
  `python android/build_lame_wheels.py --ndk "$ANDROID_HOME/ndk/30.0.16248370"`.
  On Windows use Git Bash and GNU make, and pass their executable paths using `--bash`, `--shell`
  and `--make` if they are not on PATH. The shell path must have a space-free short path.
  Then open `android/` in Android Studio or run `gradlew assembleDebug` there.
- The app's version is the program's, read from `euterpes/__init__.py`.
- Chaquopy installs `lameenc` and the rebuilt LAME library only from `android/build/lame-wheels`;
  it cannot silently fall back to the old 4 KB-aligned library on the package index. The wheel
  builder verifies pinned source and upstream wheel hashes, uses the NDK to link LAME with
  16 KB alignment, and removes the unused old command-line executable. These wheels are private
  to this app: the rebuilt library targets API 26 although its inherited wheel tag says API 21;
  the Gradle build enforces API 26 or higher. The builder needs network access for its pinned inputs.
  Chaquopy needs Python 3.13 on the computer to match the app. Where the default `python` is
  another, set `euterpes.buildPython=<path to a python>` in `android/local.properties`.
- The camera scan's wheels (numpy and Pillow, with the libraries they link) come from
  Chaquopy's package index, pinned by hash and checked for 16 KB alignment:
  `python android/fetch_wheels.py`, once, before the first build.
- homr's six models and the text reader's three ship in an install-time asset pack
  (`android/models`), which Google Play installs with the app: `python tools/fetch_engines.py`
  puts them in `engines/homr`, and the build links them into the pack (hard links, or copies
  where the disk allows none). An APK carries no asset pack, so an APK from `assembleDebug`
  has the models among its own assets instead, and Scan works on any device or emulator it is
  installed on.
- Other settings of `android/local.properties`: `euterpes.buildRoot=<folder>` builds each module
  there (`<folder>/app`) instead of in the repository, for a disk with more room;
  `euterpes.x86=true` adds x86_64 for the emulator, and `euterpes.x86=only` builds x86_64 alone,
  an emulator APK of half the size. No release has x86_64.
- LAME 3.100's library source is LGPL version 2 or later; the `lameenc` 1.7.0 wheel declares
  LGPL version 3. Their license files remain in the packaged requirements. The builder uses the
  unmodified [LAME source archive](https://downloads.sourceforge.net/project/lame/lame/3.100/lame-3.100.tar.gz)
  and the [Chaquopy encoder wheel](https://chaquo.com/pypi-13.1/lameenc/), based on
  [lameenc 1.7.0](https://github.com/chrisstaite/lameenc/tree/v1.7.0) with
  [Chaquopy's build patch](https://github.com/chaquo/chaquopy/blob/0438424bfc4cb582e4b214bbabfcd4bdf1152bb5/server/pypi/packages/lameenc/patches/chaquopy.patch).
  The binding wheel includes the LGPLv3 text but not the GPLv3 text that it incorporates.
  Distributors must assess the applicable GPL/LGPL texts, source, notice, replacement and
  installation requirements; retaining the wheel's license files alone does not establish
  compliance.
- The source, input wheel hashes, NDK revision and build flags are pinned. The rebuilt wheel's
  archive timestamps are fixed; identical bytes across different hosts or toolchains are not
  guaranteed.
- After building, run `python android/verify_16k.py android/app/build/outputs/apk/debug/app-debug.apk`
  (under the build root, if one is set) and the same command with
  `android/app/build/outputs/bundle/release/app-release.aab` after
  `bundleRelease`. These check ELF load segments, including Chaquopy's nested archives, not ZIP
  alignment. Check the APK separately with SDK `zipalign -c -P 16 4 <apk>`. A release bundle
  also requires signing, Play's generated APK alignment check, and testing on a 16 KB-page
  Android device or emulator before publication.
- The build copies the repository's `euterpes` package into the app, without `ui/`, the desktop
  adapters and the command line, and the Bravura font and the icon as Android resources.
- `adb install -r android/app/build/outputs/apk/debug/app-debug.apk` puts it on a device or
  emulator. To try a tablet layout on a phone emulator: `adb shell wm size 2560x1600` and
  `adb shell wm density 320` (undo with `wm size reset` and `wm density reset`, which brings
  back the phone's layout while the app runs).
- Debug builds carry a self-check (`app/src/debug`), which never ships in a release. It runs on
  files put in the app's folder with
  `adb exec-in run-as io.github.dutrairs.euterpes sh -c 'cat > files/NAME' < FILE`, and is
  started with `adb shell am start -n io.github.dutrairs.euterpes/.SelfCheckActivity`; the
  report is in `adb logcat -s EuterpesCheck` and in `files/selfcheck.txt`.
  - `cv2_cases.json`, made with `python android/make_cv2_cases.py cv2_cases.json`: the OpenCV
    calls homr and Euterpes' own page readers make, run again with the app's `cv2` (`app/src/main/python/cv2`) and compared
    with the desktop's OpenCV.
  - `scan.png` with the six models in `files/models/`: the page read as the app reads a
    photograph; the result is written to `files/scan-read.json`, and the report gives the app's
    memory before and after the page and any model session still loaded.
  - `bench/<piece>/page<n>.png`, the pages of a piece of the accuracy test set, with the
    models: each folder's pages read in one run; its `read.musicxml` is left beside them, to be
    scored on the computer with `tools/accuracy`, and the report gives the time and the memory
    before, at most and after. Give each page a folder of its own: the app reads one page at a
    time, and two pages in one run outgrew an emulator of 2.5 GB.

## Where the code lives

| Piece | Location |
|---|---|
| The facade Kotlin calls (library, engraving, MIDI, metronome, tuner) | `euterpes/mobile.py` |
| The page layout shared with the desktop's page view | `euterpes/core/engraving/pages.py` |
| Android paths (`IS_ANDROID`, the app's private folder) | `euterpes/paths.py` |
| The window: rail, bottom bar, Options; which layout | `android/app/src/main/java/io/github/dutrairs/euterpes/Shell.kt` |
| A phone's window: top bar, pages along the bottom, controls | `Phone.kt` |
| Pages | `WritePage.kt`, `LibraryPage.kt`, `ToolsPage.kt` |
| The score's windows: Instruments, Titles, Transpose | `ScoreDialogs.kt` |
| Library | `LibraryDialogs.kt`, `LibraryPreview.kt` |
| Practice | `PracticePage.kt`, `Practice.kt`, `Piano.kt`, `MidiKeys.kt`; `euterpes/services/app_practice.py` |
| Rhythm and Sight-reading | `GamesPage.kt`, `Games.kt`; `euterpes/mobile_games.py`, `euterpes/core/exercises/` |
| Dictation | `DictationPage.kt`, `Dictation.kt`; `euterpes/mobile_games.py`, `euterpes/core/exercises/` |
| Record | `Recorder.kt`, `RecordDialog.kt`; `euterpes/mobile_recording.py` |
| Scan: the models, the waiting window; homr in the app's process; its `cv2` and `onnxruntime` | `Scan.kt`; `euterpes/mobile_scan.py`; `android/app/src/main/python/`; the models' pack in `android/models/` |
| Tools | `MetronomePage.kt`, `BeatViews.kt`; `TunerPage.kt`, `TunerDial.kt`, `TunerChart.kt` |
| The score's drawing and the cursor | `ScoreView.kt`, `Engraving.kt` |
| State and calls to Python | `AppState.kt`, `Python.kt` |
| Sound: playback, clicks, the tone | `Player.kt`, `Sound.kt` |
| Soundfonts: the files, downloads, the rendered sound | `SoundFonts.kt`, `euterpes/mobile_sound.py` |
| Listening: the microphone and the YIN pitch tracker | `Listening.kt` (tests in `app/src/test/`) |
| Export: PDF and PNG drawing, glyph outlines for SVG; WAV rendering | `Exports.kt`, `Rendering.kt` |
| The SVG writer (shared core) | `euterpes/core/engraving/svg.py` |
| The adventure: story and rules; its words for touch; its card | `euterpes/core/quest.py`; `mobile.py`; `Quest.kt`, `QuestCard.kt` |
| Colours and widgets copied from the desktop | `Theme.kt`, `Widgets.kt` |
| Facade tests | `tests/test_mobile*.py` |
