# Roadmap

What is planned for Euterpes. An item is ticked in the change that finishes it; the
[changelog](CHANGELOG.md) records what each release contains.

## 1.0.0

- [x] Fixes for what beta testers report.
  - [x] Practice offers each staff under its instrument (Flute, Horn in F), not as "Staff 4
    (bass clef)".
  - [x] Every tool of the palette is tested: armed on a note, on a run, and on two notes side by
    side. Only Text, Emoji, Tempo (a box or a picker) and the unfinished Scribble are left out.
- [x] **Practice mode: notes played ahead of time.** In "Wait for me", keys struck before the music
  gets to a note (even a smash of wrong ones, found on the bassoons of Beethoven's Fifth) no longer
  play the notes after it for the player nor mark them failed: the music waits at each note.
- [x] **Large scores.**
  - [x] An edit to a seventeen-staff score (the Rachmaninoff concerto) takes 1 s to appear, not 2 s
    or more: laying it out takes 0.5 s, not 5 s.
  - [x] Twenty staves use under 600 MB while rendering with a large soundfont (it was about
    730 MB): the decoded samples kept in memory are capped at 64 MB, and notes share them in
    place of copying. Rendering the concerto's first three and a half minutes peaks 207 MB lower.
    The program alone, without a soundfont, holds 146 MB for the concerto.
- [x] **Engraving, compared with LilyPond.**
  - [x] Review the remaining pages of the large library pieces against LilyPond: the Chopin
    nocturne, the Debussy, and the two Beethoven orchestral pieces. Late and middle pages of each
    were compared with LilyPond's; what they showed is fixed: an octave sign drawn once for each
    voice, a line of twelve staves running off the page and under its number, and instrument
    names touching the brace.
  - [x] Beam eighth notes in 3/4 as LilyPond does.
  - [x] Space staves from the shapes drawn, in place of the present estimate: a line is drawn,
    the ink of each staff is compared with the staff under it, and a line whose ink met is drawn
    again with exactly that much more room (5 of 29 lines of the Debussy, 5 of 23 of the Chopin).
    It adds room where the estimate fell short; it does not take any away.
  - [x] Text spanners such as "poco ritard."; `check --left-out` reports whatever is left out.
  - [x] Turns with their accidentals.
  - [x] Copyright line, footer and instrument name.
  - [x] Cadenzas (`\cadenzaOn`) kept on one line.
  - [x] Dynamics inside words.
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
- [x] **PDF import accuracy.**
  - [x] Measure against eight Mutopia scores with PDF and LilyPond sources. The earlier
    written-note-value measurement was 80%; two keyboard minuets, a waltz and a song
    reached 98–100%. The current [accuracy tool](tools/accuracy/omr_accuracy.py) measures
    exact lengths, including dots and tuplets, with five training pieces and three held out.
  - [x] A PDF whose page crashes Audiveris, or holds a page it cannot use, is read a page at a
    time, a failing page drawn again at another size, and the pages joined.
  - [x] Guitar parts read an octave too high (the small 8 under the treble clef).
  - [x] Part names split over two lines (`3 Tromboni` and `e Tuba`) are joined.
  - [x] Grace notes: all eight of the Schumann Op. 15 No. 7 are read, in the right bar and at the
    right pitch; how long a grace note is written is not counted.
  - [x] Staccato dots read where the page has slur ends (14 to 31 in the Schumann pieces), and
    fermatas and tenutos Audiveris reads wrongly: a staccato standing alone is dropped (14 and 30
    become 2 and 4), and a fermata read as a caesura is a fermata again. Real staccatos that
    stand alone are lost with them (8 of 84 in the gavotte).
  - [x] Opening LilyPond files that put `\chordmode` and notes in one variable.
- [x] **Practice.** Better suggestions for what to practice next: a part that lags, rushing and
  dragging.
- [x] **Orchestral test pieces** for layout, transposition and playback, in the library, from
  hand-typeset LilyPond sources: Beethoven, Symphony No. 5 and Piano Concerto No. 3 (first
  movements). Both replace readings of scans, which were full of errors.
- [x] **Annotations:**
  - [x] Freehand marks placed above, below or between staves.
  - [x] Text blocks placed above, below or between staves.
  - [x] LaTeX text blocks (requires a local `pdflatex` installation to create or edit).
  - [x] Select, move, edit and delete annotations.
  - [x] Save annotations beside the score.
  - [x] Include annotations in the app's PDF, PNG, JPEG and SVG exports.

- [x] **Android**, catching up with 0.9.0:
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
  - [x] The scroll view and the follow view, with spacing by time for a steady speed.
  - [x] Import on the Write page.
  - [x] Practice with the on-screen piano: parts, both modes, loops, results and suggestions.
  - [x] Practice with the microphone and MIDI keyboards, and the delay calibration.
  - [x] Practice's shadow, pulse, bars, effects and cursor styles.
  - [x] Recording practice runs, replaying them and exporting their sound.
  - [x] Translations.
  - [x] Freehand annotations, placed above, below or between staves.
  - [x] Text-block annotations, placed above, below or between staves.
  - [x] Select, move, edit and delete annotations.
  - [x] Save annotations with scores and include them in rendered exports.
  - [x] JPEG score export.

## 1.1.0

- [ ] **Microsoft Store.**
- [ ] **Google Play:** a signed Android App Bundle, Android 16 as target and 16 KB pages.
  AGP 8.10.1, Chaquopy 17.2, Python 3.13 and SDK 36 build successfully; Android unit
  tests pass and an unsigned release bundle is produced. LAME is rebuilt with 16 KB
  alignment; the debug APK, release bundle and a bundle-generated APK pass alignment checks
  for both architectures. Left: signing, licensing compliance, testing on a 16 KB device,
  and publishing.
- [x] Fixes from the 1.0.0 test: half-screen snapping on Windows, the language change offering a
  restart, solfège in the ribbon's Key group, softer dynamics, an instrument's sound kept through
  MusicXML and MIDI, Mutopia copyright blocks, unmarked triplets and tempo text in scanned PDFs.
- [x] **The stable release on the Snap Store:** the snap is of stable grade and goes to the
  stable channel; the README, the site, the FAQ and the package metadata no longer call Euterpes
  beta.
- [x] **Android, big pieces open fast.** Layout is already 4x quicker on the desktop (the
  concerto's pages 36 s to 8 s); the follow view still takes 66 to 171 s. Rebuild the app, time it
  on the emulator and bring every view of the large library pieces to a few seconds.
  Done: views are cached (switching back takes under 0.1 ms), engraving and sound are prepared
  together, and only the visible part of a follow or scroll view is drawn; tried on the emulator.
- [x] **Android: use the app as a player would**, on the emulator, and fix what turns up
  (including the copyright footers): the footer is kept in the follow view, and the player no
  longer stops responding when a score is replaced while it loads.
- [x] **A code review as a grumpy senior's:** SOLID, DRY and KISS violations and other bad
  practice, written up and the worst of it fixed. Known so far: strict mypy is set up but not run
  in CI, the LilyPond parser is left out of it, and `mobile.py` is 2158 lines with global
  state. Also look for possible performance optimizations (important!). Done so far: strict
  mypy runs in CI and covers the parser (its errors fixed); a hit-test index and bisected lookups
  made layout and the follow view several times faster. The review found that opening new text
  on mobile could leave a previous library piece's Save target and engraved layout alive.
  Working changes clear both for new scores, keep the Save target for edits of an owned piece,
  and put mobile session data under one owner. Findings and remaining risks are recorded
  in [the review](docs/code-review.md).
- [x] **Mobile module boundaries.** The Qt-free JSON facade is split by domain (library, score,
  editing, practice, tools, quest), `mobile.py` keeping the same functions for Kotlin; note-edit
  indexes and the score view's geometry and annotation handling are their own modules.
- [x] **Faster large-score edits.** Reuse document-level event and start-position indexes. One
  Beethoven concerto pitch edit took 1.30 s rather than 1.37 s on the desktop (median of three);
  this includes parsing and repair but not drawing.
- [x] **Two-page and horizontal page views.** Under *Page x of y* in the View tab's Pages group,
  options to show two pages side by side (a book's spread) and to turn the pages sideways, to
  landscape; on the desktop and on Android.
- [x] **A few simple typesetting options**, in Options: page numbers (shown or not, where, and the
  first number), a running header, a footer text; in the screen's pages and in the PDF. On
  Android too, in Options and on the Write page's Score tab, with the printed score size and the
  abbreviated names; its PDF takes the size of the chosen paper.
- [x] **Printed score size:** a percentage of the automatic staff size in Options (Score view),
  for the page view and the PDF, apart from the screen's zoom; a system too tall for the sheet is
  made smaller to fit, and a page that cannot hold the score says so in place of failing. On
  the desktop; Android with the next item.
- [x] **Instrument-name abbreviations:** an option to use a staff's short name
  (`shortInstrumentName`, quoted) on the pages after the first, in the page view and the PDF.
  LilyPond markup names are not yet supported.
- [x] **Instrument names** always fit their column, measured at the size they are drawn, and a
  name of several words goes on two lines when that makes the column narrower.
- [x] **Braced staff names:** separately named staves keep their own vertical alignment;
  a single shared piano name stays centred between the staves.
- [x] **Engraving, from the page review.** The Beethoven pieces take about as many pages as
  LilyPond's, not twice as many: a score of twelve staves or more gets smaller staves (the
  symphony 52 A4 pages to the source's 49, the concerto 103 to 102), and a system too tall for
  the sheet is reduced to fit. Slurs and ties bend round accidentals and turns; tempo words and
  their dashed lines move clear of slurs (the four in the Debussy); lines of music stand closer
  (6 staff spaces apart, not 8). Notes under `\hideNotes` are not drawn, nor slurs and beams to
  them (the Debussy's thin slur to "a Tempo"). Brackets have hooks, and braces inside a bracket
  stand left of it. No empty bar follows a final fermata.
- [x] **LaTeX annotations on the desktop: optional, on request.** A block looks for its program in
  Options, then `pdflatex`/`xelatex` on the PATH, then a Tectonic kept in the program's data
  folder; with none, Windows offers to download Tectonic 0.17.0 (pinned address, SHA-256 checked),
  as soundfonts are. Android: no LaTeX blocks for now.
- [x] **More soundfonts to download, for fun:** a chiptune, a toy keyboard and a cartoon set,
  freely licensed, under *Just for fun* in Options (not offered by the installer). Still wanted: a
  second chiptune with drums and a Mario Paint-like set with a clear free licence (LibrePlumber
  is GPL 3 but one of its sample sets has an unclear redistribution licence: check first).

## 1.2.0

- [ ] **Translations to 99 % and over.** A sample of 734 units found 98.8 % correct (95 %
  interval 97.7–99.4 %), about 280 wrong of some 23,600. Review again in smaller batches, each
  string beside the code that shows it and the app's own labels, starting with the guide
  paragraphs and the longer app strings, where every error sampled was; then sample until a 95 %
  interval lies within 99–100 % (367 units with none wrong).
  - [x] Found while bringing Record to Android: "Recorded and rounded to …" lowercased the
    rounding's note value in German, where a noun keeps its capital. `RecordingDialog.grid_name()`
    now makes only the first letter small, and in German none.
  - [x] Found while trying Android on the emulator: what the staff's tools say on the phone
    (`ArmedTools`) was never translated, and "{count} selected" and "Copied {count}" were
    built in English. They now go through the app's catalogue, counted with `n_()`, and the
    desktop's *click* messages are worded for touch: twelve new strings, in all ten languages.
  - [x] Left in English on both: why a file cannot be imported (the f-strings of
    `ImportFailedError`) and the phone's own refusals in `mobile_library` ("Android reads
    LilyPond, MusicXML, MIDI and LaTeX files for now."). The importers' and engines' errors are
    now a `MarkedError` that carries its marked message and arguments, translated where it is
    shown (`i18n.explained`); the phone's refusals and Import's file filters are in the
    catalogue, in all ten languages.
  - [x] Arabic, Japanese, Korean, Russian and Chinese: the guides and the desktop catalogues
    are reviewed, and a seeded sample of 184 of their units found 2 wrong, both fixed. Their
    Android `strings.xml` are reviewed too, each label beside the screen that shows it and the
    desktop's word for the same thing: 185 strings put right (94 Arabic, 43 Russian, 18
    Japanese, 17 Chinese, 13 Korean). Their `android.md` and `import-export.md`, the last
    pages, had fallen behind the English: they gained Scan, the MEI and ABC imports, the FLAC
    and Ogg Vorbis exports and the building steps, and lost a garbled Japanese paragraph on
    recordings and the wrong verbs for arming a tool in Korean and Japanese. Left as they are:
    on Android and the desktop, Arabic and Japanese word a few options slightly differently
    ("Keep a copy of the score", "Do not tell me again"), and Arabic and Korean call the Words
    group and the Lyrics tool by one name.
  - [ ] The final sample of 367 units, for the 99–100 % interval. A first draw of 369 found 3
    wrong, all guide paragraphs left behind by the English rather than mistranslated; every
    translated guide was then brought up to the English, in all ten languages, so a fresh
    sample (a new seed) is to be drawn once the guides settle for 1.2.0. They have now: the
    1.2.0 review's English (the guides, eight new app strings, the landing page) is in all ten
    languages, with the check at 0 missing and 0 stale.
  - [x] Not yet translated, in every language: about fifty new English strings of the code and
    the two changed tremolo strings (the catalogues now hold every string and none stale); the
    sentence on a run tremolo in `docs/writing.md`, now in all ten guides.
  - [x] Left in the English source: one practice switch is called two ways, "Make the current
    note pulse" in the panel (`practice_panel.py`, `docs/practice.md` line 65) and "Make the note
    at the cursor throb" in Options (`option_pages.py`, `docs/practice.md` line 72); the
    recording status says "press Stop" where the button is *Stop and make the score*;
    `docs/getting-started.md` words the uninstaller's question unlike the box `privacy.md`
    quotes; *Just for fun* and the soundfont names Light, Standard and Best are not in the
    catalogue. All now say one thing, on the desktop, on Android and in the ten guides; the
    guides name the three soundfonts as Options does, beside the installer's English names.
  - [x] Android names differently: Russian «Инструменты» for Instruments, the name of the
    Tools page too. The phone's Tools page is now «Утилиты», in its strings, its guide and the
    quest that sends the player to it. The Chinese
    `android.md` now says 导航栏 and 批注, as the desktop does; the Korean one keeps 레일 where
    the English still tells of a tablet's rail.
  - [x] Also found: the Arabic, Japanese and Russian `tuner.html` and the Arabic `privacy.html`
    were behind their guides (now built again with `tools/build_site.py`: the warming flute
    rises, the uninstaller's single box; the other pages a build would change, such as every
    `writing.html`, are left to the build that publishes the site); Arabic messages that count
    without `n_()` ("{errors} of {notes} notes …") could not agree in number (the practice
    suggestions are now counted by their notes); a test now keeps the file filters' brackets
    ASCII, as Qt needs (the Chinese MP3 and MP4 export dialogs had lost theirs, now fixed).
- [x] **What the translation review left in the English source.** Counted messages are built
  with `n_()` (the notes that fall outside a range, the pieces of a file, the pages saved or
  previewed, "Copied {count}", "{count} selected", the sharps and flats of a practice
  suggestion), so every language chooses its plural; the practice panel's *Record* heading is
  *Recording*; the " ms" unit is in the catalogue; Ctrl+Plus is written one way; `android.md`
  and `composition.md` say what the app says; the ▸ of menu paths points left in Arabic. In the
  catalogues, Japanese says hit and throb one way each, and Brazilian Portuguese names the
  alto and tenor clefs as it does in a sentence. *Key* needed no split: every use on the
  desktop is the key signature.
- [x] **An Accessibility page in Options.** What there is today is scattered: the High contrast
  and Black themes, the editor's text size, the cursor's size, the reading colours of the notes,
  a switch for each practice effect, about fifty accessible names. Missing, and wanted on one
  page: the size of the whole program (100 to 200 %, through `QT_SCALE_FACTOR` before the
  application is made, from the next start, offered like a new language; a scale the person set
  in the environment wins); *Calm motion*, one switch that stops the throb, the awaited chord's
  breathing, the shake, the bursts, the fireworks, the bouncing cursors (they stand as dot and
  emoji) and the tutorial spotlight's pulse; verdict colours that do not set red against green
  (blue in time, yellow or ochre early and late, orange wrong, a light and a dark set, over the
  program's theme and the score's); a ring on the control the keys act on (only the text fields
  show focus now), in the stylesheet; and a caption pointing at the themes and the reading aids.
  Then a test that every focusable button of the main window has an accessible name.
- [x] **Words of a scanned picture.** homr reads no words, so a picture's title and the
  instruction over its music were lost (a PDF's text still gave them). RapidOCR, which homr
  already depends on, now reads the lines above the first staff of the first page with three
  PP-OCR models (32 MB) shipped in `engines/homr`, pinned and checked by
  `tools/fetch_engines.py`, so it downloads nothing. `euterpes.omr_words` sorts what it read:
  the tallest, most central line is the title, a line right of the middle under it the
  composer, a catalogue number the opus, an *arr.* line the arranger, a centred one the
  subtitle, and the line nearest above the staff on the left the instruction, written as
  `<words>` before the first note. Lines the reader doubts (under 80 %), numbers and single
  marks are left out. On the 15 test pieces' first pages it found every title and composer
  but the one whose staff it saw too early; the packaged self-test checks the models are
  there. Where they are missing the words are left unread, as before.
  - [x] The words between the staves (*dolce*, *cresc.*, *poco rit.*, *a tempo*), on every
    page. Only the boxes wide enough for words are read (a page in about 4 s, not 10);
    numbers, dynamics, the pedal and octave signs, lyrics, footers and instruments' names are
    dropped; each line left is written as `<words>` before the note homr saw nearest its
    start, on the nearest staff, above or below as printed. On the training pieces it finds
    15 of the 27 words written at notes, where it found 2.
    `tools/accuracy/omr_accuracy.py` counts the marks too now, by kind.
- [x] **Marks from scans.** homr found fewer articulations and dynamics than Audiveris did
  (40 % against 59 % of the test pieces' marks). On the training pieces it now finds 84 % of
  the 356 articulations (298: staccato 206 of 234, accent 63 of 81, tenuto 18 of 24), 98 % of
  the 45 dynamics, 74 % of the 31 hairpins, 78 % of the 27 words and 65 % of the 48 pedal
  steps. The LilyPond reader takes a file's own short names as it defines them: the
  Mazurka's `sf = \sustainOff` was read as a sforzando, 23 of what had been 68 dynamics.
  What is still missed is homr's own reading, not the importer's: half of it in the two
  pieces whose notes it misreads (Sa_Taille, 15 % of its notes; the Scriabin's lengths), the
  rest dots it does not see, and *espressivo*, which it does not know.
  - [x] Staccato kept: the importer dropped every staccato with no other beside it, a rule made
    for Audiveris, which found dots in the ends of slurs and in specks. With homr it threw away
    most of the real ones, a melody's single dots above all. Now a lone dot is dropped only
    where a slur begins or ends. Measured on homr's own readings: the training pieces keep 206
    of their 234 staccatos, not 185, one more of them wrong (7); the Chopin nocturne, held out,
    146 of 191, not 41, none wrong.
  - [x] Pedal marks, which homr does not read: `euterpes.omr_pedal` picks *Ped.* out of what
    the reader of words read (it reads ``Sed.``, ``Eed.``, ``Seo.``) and the release star from
    the boxes level with it (read as a sign, ``*``, ``崇``), each written at the note under it;
    a *Ped.* while the pedal is down is a change. The boxes read now start at 1.3 times wider
    than tall, not 1.6, since *Ped.* is 1.4 to 1.6. On the training pieces it finds 31 of the
    48 pedal steps, where it found none, and the words went from 19 to 21 of 27.
  - [x] Hairpins, which homr does not read: `euterpes.omr_wedges` finds two thin lines clear
    of the staves that meet at one end and open half a space to two and a half at the other,
    measured against the staff lines (a photograph is seldom square), a line a barline cuts
    joined again; each is written as a `<wedge>` from the note it begins at to the note it
    ends at, one a line break cuts carried on into the next line. homr's piano staves, which
    it reads as one of ten lines, are taken apart first, for the words too. On the training
    pieces it finds 23 of the 31 hairpins, where it found none (the other 8 the Scriabin
    prints as *cresc.*, words), and nothing that is not one; the words found went from 15 to
    19 of 27.
- [x] **A tremolo over a run of notes,** as against two. The *a~b* tool, clicked on the first
  note of a run and then on its last, takes the run two by two, a tremolo for each two (each
  two of one length), as string parts write a tremolo that moves; chosen again over the same
  tremolos, it takes them all away. One tremolo over three or more notes in turn was not made:
  LilyPond itself draws such a `\repeat tremolo` wrongly.
- [x] **More formats:** MEI, ABC, SVG import, FLAC and Ogg export.
  - [x] ABC and MEI import. Both are written as MusicXML and read by the MusicXML reader;
    every tune of a tunebook and every `mdiv` is a piece. Chord symbols and voice overlays in
    ABC are left out.
  - [x] SVG import. It already worked in the window; the command line's `convert` now takes
    it too.
  - [x] FLAC export: *Export ▸ Export as FLAC*, and `render` and `export` to a `.flac` file.
    The program's own encoder (`euterpes/dsp/flac.py`, numpy only, lossless, checked against
    miniaudio's decoder) writes the WAV's samples in about half the room, with the copy of
    the score in a comment block (`core/carrier.py`); it loses what WAV loses.
  - [x] Ogg Vorbis export: *Export ▸ Export as Ogg Vorbis*, and `render` and `export` to an
    `.ogg` file, encoded by libsndfile through `soundfile`, a new dependency (LGPL, bundled by
    its PyInstaller hook; not on Android, where the entry says so). The copy of the score is a
    field of the Vorbis comment header: the header packets are paged anew and the pages after
    them numbered again with their checksums (`core/carrier.py`).
- [x] **A rhythm mini-game,** a tab of the Practice page: a few random bars in a random time
  signature, to be played correctly (`euterpes.core.exercises.rhythm`, `ui/exercises.py`).
  - [x] One page shared with the dictation and the sight-reading game: one clean staff, one
    large action, one line saying what to do next, the choices in the ribbon; Space starts a
    run and Esc stops it.
  - [x] Rhythms made like a phrase (`core/exercises/phrase.py`): a bar that comes back, an
    answering bar, a half close in longer ones, a held close; graded by level.
  - [x] Feedback on the staff, each note coloured in time, early, late or missed, and the
    share in time at the end. *Listen* plays the rhythm on a woodblock of its own.
- [x] **An ear-training dictation mode:** hear a short excerpt and write it on the staff. The
  score judges each of these independently and adds them up: the intervals, the absolute
  pitch, the rhythm, the articulation, the dynamics, and the rests and ties
  (`euterpes.core.exercises.dictation` and `.marking`).
  - [x] The answer is written on an empty staff in the Dictation tab itself, with the writing
    tools in the tab's ribbon and its own undo; never on the Write page, and the open piece is
    never touched. The ribbon's Note group has a tie (‿) for level 3's notes held over the bar.
  - [x] Melodies shaped like the rhythms' phrases, moving mostly by step, a sequence a step
    away now and then, a half close on the dominant, home to the tonic by step.
  - [x] *Check* shows the melody under the answer, each note green or red. A kind of mark the
    melody lacks follows the notes found, so an empty answer scores nothing.
- [x] **A sight-reading game:** a few bars never seen before, at a level (clef, key, note
  values), shown; after a bar of clicks they are played once, in tempo, on the chosen input,
  and pitch and timing are judged together, as a practice run judges them, with a score.
- [x] **Android: scan a page with the camera.** homr's models through `onnxruntime-android`,
  shipped in an install-time asset pack (Play allows 1 GB of those; the base APK stays small),
  and a camera capture handed to the same worker and the MusicXML import.
  - [x] homr in the app's own process: `euterpes.mobile_scan.PhoneHomr`, an engine like the
    desktop's that runs `euterpes.omr_worker` in place of starting it, behind the facade's
    `scan_picture` (a PNG or JPEG, the same JSON as `read_import`). Read twice on the desktop it
    gives the same score; the words reader kept its last call's choices and lost the second
    page's header, so the header is asked for in full each time.
  - [x] homr's `cv2` and `onnxruntime` on the phone: Chaquopy has numpy and Pillow for Python
    3.13 (`android/fetch_wheels.py`, pinned and 16 KB aligned) but no OpenCV, so a `cv2` and an
    `onnxruntime` of the app's own hand homr's calls to OpenCV 4.14 and ONNX Runtime 1.32 for
    Android, the versions the desktop runs. A debug-only self-check (`docs/android.md`) runs on
    the emulator: 47 of 47 OpenCV calls give the desktop's results, and a printed page (Brahms'
    lullaby, 200 dpi) is read in 56 s with the desktop's notes, bar for bar. The words and
    the pedal came later (*Android, the words and the pedal of a scanned page*). Found on the way: homr's title reader's stand-in must be a
    class (Python 3.13 evaluates `RapidOCR | None`), Android may empty the temporary folder, and
    homr imports `requests` and `pypdfium2`, which the phone gets as stand-ins that refuse.
    Builds can go to another drive (`euterpes.buildRoot`), and an emulator-only build skips arm64.
  - [x] The models in an install-time asset pack, the camera's picture handed to `scan_picture`,
    and the reading tried on the emulator. `android/models` links them from `engines/homr`
    into the pack, which only a bundle carries; the first scan copies them out (homr opens
    files). *Scan* beside Import (the ⋮ menu on a phone) asks the camera app for a picture
    through a file provider, so the app needs no camera permission; Import, *Add a piece…* and
    a photo shared from the gallery read pictures too. A waiting window with Cancel; the reading
    runs on a thread of its own. On the emulator a photo with no music says so, and the
    lullaby opens with the desktop's notes. Found: after a page the app kept about 1.1 GB, and
    Android stopped it in the background. homr's models are now let go of after each page, and
    the `onnxruntime` stand-in closes its sessions and the decoder's last outputs, which held
    most of it: the self-check reads the page in 33 s, at 211 MB before and 237 MB after.
- [ ] **Android, polished and level with the desktop.** The desktop's features were listed
  against the app's; what a player or a writer would miss is brought over, and the app made
  lighter on the phone.
  - [ ] Measured on a phone: opening, scrolling and playing a large score stay smooth.
  - [ ] Tried on a device: Record (with the screen's keys, a MIDI keyboard and the microphone),
    the Instruments, Titles and Transpose windows, Loop (its shading and its jump back at the
    end of the bars), Solo, a tap to start from, the Selection keys, Help, and Open with and
    Share from a file manager. They are built and their core is tested, but no one has used
    them on a screen yet. Left to try: Record with a MIDI keyboard and with the microphone, which
    the emulator has neither of. Tried on the emulator so far: Record on the screen's keys (a
    take becomes a score); the Titles and Transpose windows (a key's ♭ and ♯, Undo); the
    Instruments window (*Played by*, the range check, a note outside the range tapped and
    chosen, *Add staff*, *Move up*, *Remove*, Undo); Open with, from the Files app, and Share
    (sent from the shell, with the read grant a share sheet gives), each opening the `.ly` file
    as the current score; a tap to start from, Play and pause; Loop (its shading on
    every staff, and playback going back from the end of the bars again and again); Solo (the
    staves offered, the choice kept while playing: that the others fall silent needs ears); a
    practice run on the screen's keys, with *Wait for me* and the Practice page's own loop; the
    Selection keys (*Select all notes*, a step up, Undo); Help's *Documentation*, which opens
    the guide in the browser. Found there and fixed: the range check said *Click*, the staff's
    tools spoke English in every language, a loop from the first bar of a line shaded a strip
    past the end of the line before, a ribbon section with more buttons than the phone is wide
    squeezed the last one into a column a letter wide (now it goes on a second row), and the
    windows were laid out as on a tablet, so the Record window's keyboard showed five octaves of
    keys too narrow for a finger. Seen, not yet fixed: in a practice run, the shadow of a note
    played on the first note of a line can land at the end of the line before.
  - [x] Opening and saving a `.ly` file in place, as the desktop does: a LilyPond file opened
    from a file manager or with Import is itself, its text unchanged, and Save writes back to
    it wherever Android lets the app write (elsewhere Save puts it in the library). A file
    outside the library keeps its text, not its annotations. (The link colour, the last of the
    comparison with the desktop, is not needed: Android shows links as buttons.)
  - [x] The text and the score following each other's cursor, as the desktop's: a note
    tapped on the score is selected in the text, and the text's cursor on a note chooses it
    on the score and brings it into view.
  - [x] A choice among the pieces of a file with several, as the desktop asks: a LaTeX
    document's fragments, each named by its number and its own title, on Import, Open with
    and *Add a piece…*.
  - [x] The emoji and tempo pickers, as the desktop's: the grid of symbols and emoji beside
    *Text*'s box and behind the palette's ☺, and the Tempo window's word (chosen or written)
    and crotchets a minute, a word offering its usual speed.
  - [x] A text pane that can be resized: on a tablet the slide tab, dragged sideways, makes
    the text wider or narrower, the width kept; the score keeps at least a third.
  - [x] The list of problems, as the desktop's: errors and warnings marked in the text panel,
    and a warning button with their count in the bottom bar that selects the next in the text
    and tells it in a window (which of how many, its line, the message), *Next problem* going on.
  - [x] Undo and Redo take back annotations too: a stroke, a text block, a move or a removal
    is a step of the text's own history, taken back in the order things were done.
  - [x] Record, as the desktop's: the screen's keys, a MIDI keyboard or the microphone,
    written down by the desktop's recorder and notation (`euterpes/mobile_recording.py`) as a
    new score, not saved yet, with the tempo, time signature, rounding, metronome and count-in
    chosen. The clicks and the keys keep one clock, so a note is placed against the clicks as
    the speaker played them, less the input delay *Calibrate* measures.
  - [x] The Transpose window's keys take ♭ and ♯ and the chosen names, as the desktop's.
  - [x] Open with Euterpes and Share to it: a score from a file manager, a mail or another
    app is imported, as a file dropped on the desktop's window.
  - [x] The app sleeps between frames when nothing moves, in place of waking at every one of
    the screen's; the pictures of scores and annotations are kept within 32 MB each; the text
    panel colours a large score again only when its text changes.
  - [x] The score's windows, Instruments, Titles and Transpose, as the desktop's: staves
    moved, renamed, removed and extracted, ranges checked, the header edited, the music
    transposed by an interval or to a key.
  - [x] Playing as on the desktop: Loop over the chosen bars, Solo, a tap on the music to
    start from, the tempo from 25 to 400 % in steps of 5.
  - [x] The Selection keys and Help: select all, up or down a step or an octave; the
    documentation and a problem report from Options.
  - [x] German note names and the tuner's A4, as on the desktop: three ways of naming in
    Options, the tuner and the piano; `a4`, `a4_lower`, `a4_higher` and `pitch_of_a4` take the
    note's name in every `strings.xml`.
  - [x] The strings the ribbon no longer uses left the eleven `strings.xml` files.
  - [x] Android lint passes: the light navigation bar is kept for Android 8.1 and later (black
    on 8.0, where a light bar may hide its buttons). CI does not run lint yet; it could.
  - [x] The translated guides' Android page tells of the new windows, Loop, Solo and Help, as
    the English one does.
- [x] **Android, the words and the pedal of a scanned page:** RapidOCR needs shapely, pyclipper
  and omegaconf, which have no Android builds for Chaquopy's Python. omegaconf is plain Python;
  shapely and pyclipper serve a few polygon steps, which stand-ins over OpenCV can take, as
  `onnxruntime`'s did for homr.
  - [x] RapidOCR 3.10 runs on the phone: its pure Python, omegaconf and PyYAML's pure part are
    copied from the build's environment without the engines it does not run; its three models
    join homr's in the asset pack (about 190 MB in all). A `pyclipper` (the rounded offset of a
    convex box, the same rectangles as the real one on 3,000 random boxes), a `shapely`
    (`Polygon`'s area and length) and a `colorlog` of the app's own stand in, and
    `mobile_scan` stands in for `requests` and `tqdm` as for homr's, refusing any download.
    The app's `cv2` gained the five calls RapidOCR makes; 54 of 54 OpenCV cases match the
    desktop on the emulator.
  - [x] Measured on the accuracy test set (5 Mutopia pieces, 8 pages drawn at 300 dpi, read as
    pictures, without a PDF's text): the phone's readings are the desktop's, page for page,
    identical once finished as scores. So the phone scores what the desktop does: 80.6 % of
    pitches and 73.2 % of pitches with their lengths (2,138 notes); marks 73 % of articulations,
    85 % of dynamics, 79 % of hairpins, 80 % of words. A page takes 40 to 180 s on the x86
    emulator (37 to 90 s on the desktop).
  - [x] Found by the measuring: the reader of words was kept loaded after a page and held
    some 550 MB, so a second page outgrew the emulator's 2.5 GB and the app was killed. It is
    now built for each page and let go of with homr's models: memory goes back to about 190 MB
    after each page, and three pages in a row read in one process. A page still needs about
    1.5 GB at its peak (homr's segmentation of a full page): phones with 3 GB or less may stop
    the app while it reads; reading a smaller picture would be the remedy, if one is reported.
- [x] **Android, import of recordings** (the desktop's transcription, on the phone). It needed
  no model: the desktop listens with YIN in numpy (`adapters/sound_files.py`), which the app
  now carries, and transcribes with the core. Only the decoding was missing (miniaudio has no
  Android build), so Android's own MediaCodec decodes WAV, MP3, FLAC, Ogg, Opus, M4A, AAC and
  AMR to a mono 16-bit WAV (`AudioDecode.kt`, the first twenty minutes, as the desktop keeps),
  which the core reads with the standard library, on the scan's thread, under the scan's
  waiting window worded for listening. Import, *Add a piece…* and Share (from a recorder app)
  take a recording; not *Open with*, so Euterpes is not offered as a player for every sound.
  MEI and ABC, plain Python, are read on the phone too. Tried on the emulator: an MP3 shared
  to the app opens as its score, the notes the desktop hears.
- [x] **Android, the desktop's sound engine and soundfonts:** the Python SF2 synthesiser through
  Chaquopy, with a soundfont read from the app's storage. Android's MediaPlayer cannot load a
  soundfont, so the score is rendered to a WAV (`euterpes/mobile_sound.py`, 32 kHz) on a thread
  of its own, at the lowest priority; the built-in MIDI plays meanwhile and gives way to the
  render at the same moment. The last three renders are kept, so a replay is instant. Options
  adds a file or downloads the desktop's list (SHA-256 checked); WAV and MP3 exports use it.
  Each block is written to the file as soon as it is rendered, so memory stays flat: the whole
  sound held at once took the 30-minute Beethoven concerto to 750 MB. The phone's sound is the
  desktop's offline render, sample for sample (tested). On the emulator (x86, near a desktop's
  speed): Chopin's nocturne, 3½ minutes, renders in 17 s; the concerto in 160 s.
  - [ ] Measure the render on a real phone (a page of piano, a full score) and play with it.
- [x] **Translations, reviewed by hand.** Many were machine-made without context, on the desktop
  and on Android alike, and some are wrong or comic: in Italian "Metro TOP" (metronome), "Vista
  di terrore" (score view), "Memorie per bar" (beats per bar), a score as "punteggio"; in
  Japanese "ログイン" (log in) for Write and "ニュース" (news) for View; Portuguese words in the
  Spanish catalogue; Russian "Варианты" for Options. Review every catalogue
  (`euterpes/resources/locales`) and every Android `strings.xml` in context, the same word for
  the same control on both, and translate the 130 to 180 Android strings per language still in
  English ("Names", "Starting up", "Tools", "Strike", "a minute", "Accent the first beat").
  Then the translated guides (`docs/locales`), several still partly English. Done in two passes:
  the catalogues and Android strings first, then every locale's guides, website and Android
  strings again with the app's labels side by side.
- [x] **Russian: the Write page no longer reads as "Recording".** Both were "Запись"; the page
  is «Ноты» now, on the desktop and on Android.
- [x] **German note names, and the tuner's A4 named as chosen.** Options offers German letters
  beside Letters and Solfège: H for B, B for B♭ (the keys of Transpose, the ribbon's key tips,
  the tuner's wheel, the piano). The tuner's "A4 =", its Long tone tip and Options' *Pitch of A4
  for the tuner* said A4 in every system; they name the note as chosen (La4, and so on), and
  Transpose writes its keys with ♭ and ♯, not "flat" and "sharp".
- [x] **Options take effect on Apply.** Each change in Options was applied the moment it was
  made, so stepping the *Printed score size* 5 % at a time laid a large score out again at
  every step. Options has the usual OK, Cancel and Apply: nothing changes until Apply or OK,
  Cancel throws the changes away, and Apply is greyed out until something has changed.
- [x] **The repeat tools armed like the others.** *Repeat the selected bars* and *Repeat with
  two endings* acted at once on the bars already selected. Like the span tools (slurs,
  hairpins), they arm on a click, then take the note the repeat starts on and the one it ends
  on.
- [x] **Slurs are heard, and the tools stand where they belong.** Staccato, staccatissimo and
  portato already shortened their notes; a slur changed nothing. Its notes now sound on into the
  next, as legato does, and its last note lets go on time. Legato stands with the Articulations
  under Marks. Every one of the 120 palette tools was armed in the real window, carried its
  icon at the pointer and changed the score where it was clicked.
- [x] **Ledger lines at the pointer.** With a note value armed, the ledger lines the note would
  stand on where the pointer is are drawn faintly under its icon.
- [x] **Files dropped on the window, and recordings that show they are being heard.** Dragging
  a file from Explorer onto the window did nothing at all, whatever the file: it now opens a
  LilyPond score and imports anything else (a recording, a scan, MusicXML, MIDI). A recording
  being listened to shows how far it has got, and Stop stops it.
- [x] **homr reads scans, Audiveris is gone.** Tested first (homr 0.7.1 beside Audiveris 5.7.1,
  the 15 Mutopia pieces, outside the program). Test split (5 pieces, 2,138 notes, 555 marks):

  | Engine | Pitch | Pitch and length | Marks found | Marks read right | Time |
  |---|---|---|---|---|---|
  | Audiveris (as the importer runs it) | 77.9 % | 64.1 % | 58.9 % | 80.7 % | 222 s |
  | homr | 80.6 % | 73.2 % | 39.6 % | 82.7 % | 144 s |
  | Both, keeping the page whose bars add up | 80.5 % | 72.9 % | 40.9 % | 81.4 % | 406 s (262 s side by side) |

  Train split (10 pieces): pitch and length 68.8 % Audiveris, 71.6 % homr, 71.4 % both; marks
  found 68.1 %, 71.3 %, 69.5 %. So homr reads notes better and a third faster, but on the test
  pieces it finds far fewer marks (the Chopin nocturne: 161 of 473 against 258). Picking one
  whole page from either engine is not worth its doubled time: it never beat homr alone, and
  its bar-sum test chose the wrong engine on brahms-vals3. Both engines can also collapse on one
  piece (homr read 15 of 153 notes of brahms-vals3; Audiveris 138). Decided: homr alone. It
  runs as `euterpes.omr_worker`, a process of its own (the packaged `euterpes-cli
  --read-music`), with its fp32 models in `engines/homr` (157 MB, where Audiveris and its data
  took 229 MB); its title reader (rapidocr) runs on models shipped beside homr's (see *Words of
  a scanned picture*), so it downloads nothing. The packaged self-test reads the Seikilos PDF with it.
  Int8-quantised models read the same but ten times slower on x86 (126 s against 13 s on
  BWV 510), so fp32 ships; phones may differ.
- [x] **Screenshots and small cut-outs import.** A picture whose staff lines stand under 10
  pixels apart is drawn again with Lanczos resampling at two sizes and read at both, the reading
  whose bars add up more often kept: the Chopin prelude of the 1.2.0 report reads 37 of its 48
  notes right, not 15, the Elgar 57 of 65, not 44, in 15 s, not 40 s; pages of six Mutopia
  pieces drawn at 96 and 120 DPI, of which none read before, read. The notes before a key
  signature Audiveris missed take its sharps, and an instruction printed over the music comes
  in as a text block, not as a title running off the page.
- [x] **Android: the whole piano.** The on-screen piano of Practice stopped at the desktop's
  five octaves (C2 to C7), but a phone already moves along it with its arrows, so it has the
  full 88 keys, A0 to C8; a tablet gets the same arrows. The desktop keeps its keyboard.
- [x] **Android: LaTeX blocks, made on the phone.** A TeX installation is too large to bundle,
  so the phone draws a block itself: its formulas as MathML (latex2mathml) through the web view,
  its words with the common text commands, and the picture kept as the desktop keeps its own,
  black on clear at the same size, so a block shows alike on both. What it cannot draw is refused
  by name in the block's window, to be put right. Tried on the emulator: words with an inline and
  a displayed formula, a refusal put right, Undo.

## Later

- **PDF import accuracy, 95 % of notes right in pitch and length** (now 64% over fifteen
  Mutopia pieces: 66.8% on the ten training pieces and 59.0% on the five held out; 98-100% only
  on the simple two-staff ones). Two ways, both wanted:
  - The benchmark measures what the importer can fix: a whole-piece tuplet hidden in a true file
    (the Scriabin prelude) is normalised or the piece replaced, and a piece with no time
    signature (Sa_Taille) is reported on its own.
  - Bars that do not add up are repaired from what homr read of each staff (beam groups, stems,
    tuplet signs) in place of cutting them at the bar line; dense piano in several voices and
    unmarked tuplets are where it matters.
- Common method books and exercises (Hanon, Wohlfahrt, Taffanel & Gaubert…) offered by the
  installer.
- Tutorial videos for the main workflows.
- **Refactors found by the 1.2.0 review** (none changes what the user sees):
  - Android's `AppState` (about 2,900 lines) split by page, its small helpers shared across files;
    the soundfont download, check and note naming the Kotlin repeats taken from the Python core.
  - The phone's `_render` reusing the desktop's `stem_render` loop; the scan worker's "run, then
    explain the failure" and model paths shared by desktop and phone, and homr's patches applied
    and undone in one place; each new reading pass no longer widening signatures.
  - `pcm16()` used in the six places that still convert floats by hand; notation tables shared by
    the importers and the exporter; the exercises' tempos and saved choices kept one way, in the
    core; `DictationPage` no longer setting the staff editor's state from outside.
  - Smaller: `playback.py`'s next-note scan (quadratic), `can_read_words` loading the three OCR
    models to answer yes or no, `draw_pages`' unused parameter, the ABC reader's `_signs`
    rebuilt per character, `mobile.py` re-exporting about 40 private names, `LatexPageError`
    re-implementing `MarkedError`, the cv2 stand-in's missing calls and dropped arguments, the
    PDF pages drawn up front with no limit, Options holding every `settings.put` while open, and
    the soundfont cache keeping up to 64 MB of samples.
