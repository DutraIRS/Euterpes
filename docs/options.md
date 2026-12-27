# Options

**Options** (the gear at the bottom of the rail, *Help ▸ Options…* or **Ctrl+,**) holds every preference of Euterpes. As in Windows' own settings windows, a change waits until you press **Apply** (greyed out until something has changed) or **OK**, which applies and closes; **Cancel**, Esc or the window's close button forget what was not applied. So stepping a number, such as the printed score size, lays a large score out again only once. Buttons that act on files there and then, such as adding, downloading or deleting a soundfont or choosing the library's folder, still take effect at once. Choices you also find elsewhere, such as the practice switches on the practice panel or the page mode on the View tab, are the same setting: change it in either place and the other follows.

## General

- **Language** of the interface. It is used from the next start.
- **Note names**: **Letters** (C D E F G A B), **German letters** (C D E F G A H, with B for B♭) or **Solfège** (Do Re Mi Fa Sol La Si, with Do always C). It changes the names the program shows, such as the note you drag, the keys in the Transpose window, the tuner (its A4 as well) and the lists of out-of-range notes. The score's own text keeps LilyPond's note names.
- **Library**: where your pieces are kept. **Change…** moves it to another folder (see [The library](library.md)).
- **Start on the piece that was open last time**, off at first; otherwise the program opens on the *Epitaph of Seikilos*.
- **Check for updates at startup**: the one request Euterpes makes of its own (see [Privacy](privacy.md)).
- **Keep a copy of the score inside exported files**, on at first: a PDF, picture, MIDI, MusicXML or audio file then opens here again with nothing lost ([Import and export](import-export.md#a-copy-of-the-score-in-every-file)). Anyone you send the file to receives the copy too.
- **Say what a format cannot hold before exporting to it**, on at first ([What each format holds](import-export.md#what-each-format-holds)).
- **LaTeX program (optional)**: the program that sets LaTeX text blocks (pdflatex, xelatex or tectonic), when Euterpes does not find it by itself.

## Appearance

- **Theme** of the program: follow Windows (on Linux, follow the system), light, dark, sepia, midnight, black or high contrast. **Black** is the dark theme on true black: on an OLED screen black pixels are switched off, which saves power and looks deepest in a dark room.
- **Accent colour**, **Text colour**, **Link colour** and **Selection colour**: your own colours over whichever theme is chosen. The link colour is for links, such as those on the tutorial's cards; the selection colour is for selected text and for selected notes on the score. Unless you choose them, links and the selection take the accent colour. Click the swatch to pick a colour; the program takes it on Apply and keeps it, also when you switch themes. **Use the theme's colour** puts the theme's own back. Text on the accent, and on the selection, turns black or white, whichever reads better.
- **Theme of the score**: the paper and ink colours of the score, apart from the program's theme.
- **Text size of the editor**, and whether long lines **break at the window's edge**.

## Accessibility

- **Size of the program**, from 100 % to 200 % in steps of 10 %: the whole program, its windows and its words, drawn larger or smaller. It is used from the next start, like the language, and the program offers to start again when you choose one. A size set with `QT_SCALE_FACTOR` in the environment wins over this choice, so it asks nothing while one is set.
- **Calm motion**, one switch that stops every movement the program makes of its own: the note at the cursor stops throbbing, the chord the music waits for in practice holds its size instead of breathing, the notes you hit neither shake nor burst (no halo, glow, sparks, stars, hearts or fireworks), a bouncing cursor stands as a dot or an emoji, and the tutorial spotlight's outline holds still instead of pulsing. Nothing the music itself does is touched: the cursor still follows the music, and the metronome's pendulum keeps its own switch.
- **Verdict colours**: how practice tells how a note went, on the score and in the panel's counts. The theme's own colours say green for in time, amber for early or late, red for wrong and purple for missed. The other set, for eyes that do not tell red from green, says **blue** for in time, **yellow or ochre** for early or late and **orange** for wrong — a set for light themes and one for dark ones. A missed note keeps its colour in both.
- **Under the mouse: name the note the mouse rests on**, on at first: in Edit, a small label gives the note's name, its bar and its beat.

The themes are on the Appearance page, and the colours of the notes, to read them, are on the Score view page. The control the keyboard acts on is always shown: buttons, check boxes, list rows and tabs carry a ring when they have the focus, and the text fields keep their underline.

## Score view

- **Paper**, sideways or not, or a **custom** size; **page margins**; the **space between lines of music**, **between staves**, **between title and subtitle** and **above the composer**. The page view and a PDF export follow them. Where a file sets its own spacing between lines or staves, or its own sheet and margins in `\paper`, the file's are used, on screen as in a PDF.
- **Printed score size** changes the physical size of the music on paper and in PDF, independently of screen zoom. 100% uses the size the file sets with `set-global-staff-size`, or else the automatic size; a larger percentage can require more pages. A system too tall for the chosen sheet is reduced to fit.
- **Page numbers, header and footer**: where the page number stands (top right, top or bottom centre, bottom right, or none), the number of the first page and whether that page has one, a **header** for the pages after the first and a **footer** for every page. In the header and footer, `{title}`, `{composer}` and `{page}` stand for the score's title, composer and the page's number. A file that sets these itself wins: `first-page-number` and `print-first-page-number`, the place its header or footer markup puts the page number (none, if it redefines the headers without one), and its `oddFooterMarkup` lines, which replace your footer.
- Instrument names follow the file, as LilyPond prints them: a staff's `instrumentName` stands before the first line, its `shortInstrumentName` (from its `\with` block or an initial `\set Staff.shortInstrumentName`) before the later ones, and nothing stands there when it has none. The first line starts the file's `\paper` `indent` in from the margin and the others `short-indent`, where the file sets them; otherwise each line is set in as far as its own names need. **Repeat full instrument names when there is no short name**, off initially, sets the full name before every line of a staff without a short name.
- **Show the score as** one long scroll, pages one at a time, or one line with the music moving past the cursor.
- **Space the notes by time**, so the cursor moves at one speed.
- **Colour the notes to read them**: *Colour sharps and flats* paints every altered note — its head, sign, stem, flag, dots and its own stretch of a beam — in the sharps' or flats' colour; *Colour every note by its name* paints every C, D and so on in a colour of its own. A note in a chord keeps its colour to its own head unless every note of the chord shares it. Each colour can be changed with a swatch.

## Practice

- **Practice mode**: *Wait for me* (the score waits for each right note) or *Keep tempo*.
- **Play with**: the on-screen and computer keys, the microphone, or a MIDI keyboard chosen on the practice panel.
- **Hear my part played too**, **sound the notes I play**, **accept a right note in any octave**, **record each practice run, to watch it again**.
- What the score shows while you play: the notes you played as **shadows**, the note at the cursor **throbbing**, **how long each note was held**.
- **A loop starts slower, then speeds up**: where a slow loop begins and how much faster each pass is. The bars of the loop belong to the piece and are chosen on the practice panel.
- **Timing**: the **input delay** and the **pendulum** that swings with the clicks, and the **metronome behind the score** with its size.
- **The note you hit**: its head **throbs**; or the **whole note grows and shakes**, then returns to normal.
- **Bursts from each note you hit**: an expanding halo, a glowing aura, flying sparks, twinkling stars, floating hearts. **Fireworks** have a group of their own.
- **Effect colours**: the halo and the glow always take the colour of how the note went; the sparks, stars, hearts and fireworks take the **palette** you choose: rainbow (every colour, turning from note to note), warm, cool, pastel, gold, or **my own three colours**, which you pick with swatches.
- **The cursor**: its style (a bar, a dot, a bouncing dot, an emoji or a bouncing emoji), its emoji and its size.

## Sound

- **Silence the whole program**, and **keep the microphone closed** whatever asks for it. The two buttons at the right of the bottom bar do the same.
- **Microphone**: the one that listens, or *The same as the system*. A microphone plugged in later is listed after the program starts again.
- **Count-in before playing**, in bars: 0 starts the music at once.
- **Pitch of A4 for the tuner**, from 400 to 480 Hz.
- **Delay the cursor to match the sound**: how long the cursor, the pendulums and the other views of the
  beat wait for the sound to be heard. A sound card plays sound a little after it is handed
  over, so without it the cursor passes a note, or the pendulum reaches its side, just before
  you hear it. **Automatic** waits as long as the sound card says it takes; if the sound still
  seems late, raise it (up to 500 ms) while the music or the metronome plays until they meet.
  It changes nothing in when notes sound or how your playing is judged in practice.
- **Soundfonts** for the music and the tuner's tone (see [Your own soundfonts](soundfonts.md)), and where LilyPond is (see [LilyPond engraving](lilypond.md)).

## Kept where you use them

Some choices are remembered by the page that uses them and are not repeated in Options: the window's size and place, the recent files, the zoom, the text beside the score and its width, the folded ribbon, the choices behind Setup on the Practice tab shown or folded, the bars of a loop, the choices of each exercise on the Practice page, the Metronome page's tempo and beats, the Tuner page's instrument, note and comparison, and the adventure's progress.
