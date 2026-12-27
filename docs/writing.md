# Writing music

A score in Euterpes is a LilyPond `.ly` text file. You write it in two ways, side by side on the **Write** page: in the text, and on the staff. Both change the same text, so you can switch whenever you like.

![The Write page](../website/assets/screenshots/write-light.png)

## The text is the truth

Euterpes never keeps a separate copy of the music that it writes back to the file. When you click or drag on the staff, the program works out a small change to the text and applies it, as if you had typed it. Everything else in the file stays exactly as you wrote it: comments, spacing, commands Euterpes does not know. Freehand and text annotations are an exception: they are kept in a separate sidecar.

This also means **Ctrl+Z** undoes a staff edit like any typing, one step for each action. The **Undo** and **Redo** arrows sit at the far left of the ribbon, before its tabs, beside New, Open and Save, so they are there whichever tab is open; they are greyed out while there is nothing to undo or redo. Rest the mouse on one to read which step it takes, and the bottom bar says what was undone or redone. What you type right after an edit on the staff is a step of its own.

## A new score

*File ▸ New* (**Ctrl+N**) offers an empty score, or one **like the one open**: the same staves, instruments, clefs, key and time, with a rest in each of as many bars as you ask for.

## Writing in the text

Type LilyPond. A minimal score:

```lilypond
\version "2.24.0"
\score {
  \new Staff {
    \time 4/4
    \tempo 4 = 80
    c'4 d' e' f'
  }
  \layout { }
}
```

Stop typing for a moment and the staff follows. The bottom bar plays the music you see.

**Problems.** What Euterpes cannot read is underlined in the text. Rest the mouse on the underline to read why. A sign in the bottom bar counts the problems; click it to go to the next, or hold **Shift** and click to go to the one before. A window says what is wrong there and has *Previous problem* and *Next problem* too. A problem does not stop the rest of the score from showing and playing. Things the reader keeps but does not draw are not problems. [Score text](score-text.md) lists what is understood.

**Text and staff together.** Click a note on the staff and its text is selected. Move the text cursor and its note is highlighted. What an edit on the staff changed in the text is tinted until you do something else.

**Finding words and bars.** **Ctrl+F** opens a bar under the text that finds words in it, and the score shows each place; **F3** goes to the next and **Shift+F3** to the one before. **Ctrl+H** also replaces them, one or all; all of them are one step for Undo. **Ctrl+G** asks for the number of a bar and goes there, in the text and on the score. All three are in the *Edit* menu.

**Hiding the text.** **Ctrl+T**, the tab on the divide beside the text, or **Text** in the View tab slides the text away to the left and back, at the width you left it. *View ▸ Show the text* does the same. Drag the divide to make the text wider or narrower. The text size is set in *Options ▸ Appearance ▸ Text size of the editor*.

## Writing on the staff

### Read and Edit

A piece opens in **Read**: nothing you do on the staff changes it — not a click, not a drag, not a
key. A click on a note moves where Play starts, so you can listen from there. Press **E**, or
*Edit* in the **Mouse** group at the left of the ribbon, to switch to **Edit**, where clicks select
and the palette, the keys and drags change the score, and **E** again (or *View*) to return to Read.
That group stands there on every tab. In Edit a click never moves the playback cursor, so it is
never in the way. In Read a change you attempt says "Press E to change
the score", in a small tag at the click and in the bottom bar; clicking a tool that arms — a mark, an
accidental, a duration, Move or a Bar mode — passes into Edit and arms there instead.

The bottom bar always says what a click on the score does now: Read or Edit, the tool in hand, or
which note a slur still waits for.

In Edit, rest the mouse on a note to read its name, its bar and its beat ("D5 · bar 14, beat 2").
*Options ▸ Accessibility ▸ Under the mouse* switches this off.

**Right-click** the score, or press the **Menu** key, for what can be done there: play from here,
loop from or to this bar; in Read also practice the piece, and in Edit transpose, write words, make a
rest or duplicate. While a tool is in hand, a right-click puts it down instead.

### Select

- Click a note or rest to select it. A click on a note also sounds it.
- Drag a rectangle over the staff to select everything it touches.
- **Shift** or **Ctrl** and click adds a note to the selection or takes it out.
- **Ctrl+A** selects every note and rest (*Edit ▸ Select all notes*).
- Click on bare staff, with no note value chosen in the palette, to deselect.

**Where Play starts.** In **Read**, while the music is stopped or paused, a click on a note or on the bare staff moves the playback cursor there, and Play starts from it. In **Edit** clicks select and leave the cursor where it is; *Play from here*, in the menu of a right-click, and the [strip over the bottom bar](playback.md#playing-a-score) move it. The pointer shows what a click will do: a cross where it writes a note, the plain arrow everywhere else (over a note it selects; on the bare staff it moves the playback cursor in Read). The text cursor is for text you type, never the staff.

### Move

- With the **Move** tool armed (the hand in the **Mouse** group), press on a note and drag it up or down. It steps along the staff; letting go changes the pitch in the text. With several notes selected, press on one of them to move them all.
- **Up** and **Down** move the selection a step. **Ctrl+Up** and **Ctrl+Down** move it an octave.
- Drag a note **across** to another beat of its voice, and up or down in the same movement to change its pitch. When it is one of several selected notes that follow each other, they move together: it takes the place of the note or rest of the same length there, and its old place becomes a rest, so the bar still adds up. One Undo takes it back. A move in time needs a drag of more than a note's width across; one that goes mostly up or down changes only the pitch.

### The palette

The palette sits above the staff, in the tabs of the ribbon:

- **Write**: the mouse mode, bars, annotations, the clipboard and words (lyrics).
- **Notes**: note values, rests and accidentals (on Android, these remain on Write).
- **Marks**: everything written onto notes to be played and read: articulations, ornaments, dynamics, strings and winds, fingering, octave signs, expression, tempo, repeats and the pedals.
- **Score**: how the piece is set up: clef, key, time and titles.
- **Instruments**: add an instrument's staff, check ranges, extract a part, and transpose.
- **View**: zoom, how the score is shown, the pages and the text.

New, Open, Save, Undo and Redo stand at the far left, before the tabs, and Import, Record and Export at the far right, on every tab. **Cut**, **Copy**, **Paste**, **Duplicate**, **Delete** and **Transpose** stand after Undo and Redo, grey while no note is selected. In a narrow window Import, Record and Export show only their icons, and these six give way to the tabs; the *Edit* menu has them too.

### Annotations

On the **Write** tab, choose **Freehand** in **Annotations** and drag to draw,
or choose **Text block** and click to enter multiple lines. Text blocks wrap at the page's right
edge. **LaTeX block** accepts a LaTeX text fragment, including math such as
`$x^2$`; creating or editing one needs a LaTeX program: the one named in Options (General ▸
LaTeX), else `pdflatex` or `xelatex` if installed. With none, Euterpes on Windows offers to download
a small one (Tectonic), only if you say yes; it fetches the TeX packages a block needs from the internet
the first time. Arming a tool here leaves Read for Edit, and Undo takes a mark back. Select **Move annot.**
to drag a mark, double-click a text or LaTeX block to edit it, or select and
press Delete to remove it. Right-click or press Escape to stop the tool.

Choose **Freehand** to enable the pen colour, width (in staff spaces) and opacity controls in
**Write ▸ Annotations**. The default width is 0.2; the arrows change width by 0.1 and opacity by 10%. Each stroke keeps its own
settings, including in rendered exports.

**Ink to text**, shown under the pen's colour while **Freehand** is chosen, reads everything you wrote since you chose the pen, and the words are shown for you to correct; **OK** puts them as a text block where the writing was, **Cancel** leaves the writing, and one Undo brings the strokes back. The reading is done on your computer, by the word reader that comes with Euterpes. It reads Latin and Greek letters, Chinese and Japanese, not Cyrillic, Arabic or Korean writing.

**Text on note** and **Emoji on note** in the same group add marks above a note, rather than
placing annotation blocks freely on the page.

On Android, use **Write ▸ Annotations** to draw or place a text or LaTeX block. Choose **Move
annotations** to select and drag a mark; use the edit and delete controls for the selected mark.
The **Pen** dialog sets the colour, width and opacity. A phone has no LaTeX program, so it draws a
LaTeX block itself: its formulas (`$…$`, `$$…$$`, `\[…\]`, `equation`, `align`, `gather`) through
the phone's web view as MathML, and its words with the common text commands (`\textbf`, `\emph`,
sizes, accents, `\\`, lists). Anything else is refused with what it was, to be put right. The block
is kept as a picture of the same size as the desktop's, so it shows the same on both; formulas can
look a little different from TeX's.

Annotations are saved separately beside the score as `<score filename>.annotations.json`;
keep both files together. They are not LilyPond text and do not participate in score-text
Undo. See [exports](import-export.md#export) for which formats include them. On the desktop, a
mark stays with the note nearest to it as music is added or removed before that note.

Click a symbol to arm it, then click the notes it goes on, or drag it onto a note. The same mark, words, emoji or rehearsal letter a second time takes it away. An accidental changes the one note of a chord you click. **Lyrics** and **Chord** work the same way: click the button, then a note, and type. A key, clef or metre may be dropped anywhere in a bar.

| Group | Symbols |
|---|---|
| Note values | whole, half, quarter, eighth, sixteenth, thirty-second (keys 1 to 6) |
| Dot | dot (.), in the *Note* group after the values: it makes the note half as long again |
| Rests | a rest of the same length (Delete); whole, half, quarter, eighth, sixteenth and thirty-second rests, which turn the selection into a rest of that value |
| Accidentals | sharp (+), flat (-), natural (=), double sharp, double flat; the accidental printed anyway (!), or in brackets as a courtesy (?). Natural on a note that has none prints a reminder natural. |
| Articulations | legato: a slur from the first note you click to the last (over notes that have a slur already, a phrasing slur, `\(` … `\)`); staccato, staccatissimo, accent, tenuto, marcato, portato; fermata, short and long |
| Ornaments | trill, mordent, prall trill, turn, arpeggio and caesura. Playback plays the ornaments' notes. A turn written with accidentals is drawn with them. |
| Trill line | **tr~** takes a first note and a last one (click the first, then the last): *tr* over the first and a wavy line to the last. |
| Strings and winds | down bow, up bow, harmonic, snap pizzicato, stopped, open and breath mark |
| Octave | 8va and 8vb: click the first note, then the last. The notes sound as before and are printed an octave away; the same again over the same notes takes the sign off. |
| Dynamics | ppp to fff, sfz and fp; crescendo and decrescendo, as hairpins or as *cresc.* and *dim.* with a dashed line. Playback follows them. With several notes selected, one hairpin runs from the first to the last. For *p* < *f*: select the notes, choose crescendo, then click the first note and choose *p*, and the last and choose *f*. |
| Expression | *dolce*, *espressivo*, *cantabile*, *con fuoco*, *maestoso*, *agitato*, in italics at the selected note; **Text on note**, the *T* in *Write ▸ Annotations*, writes any other words; its box, like the Titles box, has a **☺** button that opens a grid of symbols and emoji (music signs, arrows, maths and Greek, accented letters, emoji) to click into the text |
| Tempo | a tempo mark at the selected note: a word (Allegro, Andante… or your own), quarter notes a minute, or both, written `\tempo "Allegro" 4 = 132`; choosing a word offers its usual speed. *rit.*, *accel.* and *a tempo* in italics. |
| Repeats | repeat bars, and repeat with two endings: armed like a slur, click the note the repeat starts on, then the one it ends on (with two endings, the bar of that last note is the first ending and the bar after it the second); segno; coda; *D.C. al Fine*, *D.S. al Coda* and *Fine* on the selected note |
| Pedal | press the sustain pedal (*Ped.*), lift it (✱), change it (lift and press again) at the selected note; the same again takes it away. Notes sound on until the pedal lifts, and a piano's pedal holds both hands. The **sostenuto** pedal (*Sost. Ped.*, and its lift) holds only the notes already sounding when it goes down. **Una corda** and **tre corde** put on and lift the soft pedal: notes struck under it play quieter. Each pedal is separate: setting one leaves the others. The pedal line tool draws the pedal as a line from the first note you click to the last. |
| Two-note tremolo | **a~b** takes two notes of one length that follow each other (click the first, then the second) and writes them as a tremolo between them, `\repeat tremolo`; the same two notes again take it away. It is drawn as one, and sounds as the two notes in turn. Click the last note of a longer run instead and the run is taken two by two, a tremolo for each two, as string parts write a tremolo that moves. |
| Second voice | **2nd** puts the bar of the note you click into two voices: the bar stays as it was, and a second voice, with stems down, holds a rest that you click to write notes into it. |
| Triplets and grace notes | **Triplet** splits a note into a triplet of the same length. The two grace note tools write one before a note, a step above it. |
| Fingering | numbers 0 to 5 above a note, set from the Marks tab's Fingering group on the clicked note; exchanged through MusicXML |
| Glissando | a line from a note to the next, played as a slide through the semitones between; set from the Marks tab |
| Tremolo | strokes across the stem, played as the note repeated; set from the Marks tab in eighths, sixteenths or thirty-seconds. A tremolo between two notes is the two-note tremolo above. |
| Caesura and breath | a caesura is drawn through the top line and heard as a beat of silence; a breath mark is heard as a short lift before the next note. Both are on the Marks tab. |
| Bar lines | double and final bar lines, written at the end of the clicked note's bar |
| Clefs | treble, tenor, bass, alto |
| Metres | 2/4, 3/4, 4/4, 6/8, 5/4, 7/8, and *Another metre…* for any other, such as 3+2/8 |

Choosing a note value changes the selected notes to it, and **new notes get that value**.

### Write new notes

- With a note value chosen, click an empty place on the staff: a note is written there, into a rest or after the last note. Above or below the staff, the ledger lines the note would need are drawn faintly under the pointer, so you see where it lands before you click.
- Press **A** to **G** to add that note after the selection, at the value chosen.
- Drop a note value from the palette onto the staff to write one where you drop it.

### Edit several notes

Select, then:

| To | Do |
|---|---|
| Copy, cut, paste | **Ctrl+C**, **Ctrl+X**, **Ctrl+V**. Notes paste after the note you have selected. |
| Duplicate | **Ctrl+D** pastes a copy right after the selection. |
| Delete | **Delete** or **Backspace** turns the notes into rests. |
| Transpose | *Edit ▸ Transpose…* (**Ctrl+Shift+T**), by an interval, up or down, or *To a key*, for the selected notes or the whole score. |
| Titles | *Score ▸ Titles*, or double-click the titles at the head of the page: the dedication, title, subtitle, composer and catalogue number (*Op.*, *BWV*), written into the `\header`. A picture over the composer's name stays. One Undo takes the change back. |

Each is one step for Undo, and no note outside the selection changes.

All these are also in the *Edit* menu.

## Whole bars

Arm a **Bar** tool (*Write ▸ Bars*): **All staves**, or **This staff** to move one staff's music alone. A **⊕** shows above every bar line (above each staff with *This staff*): click it to write an empty bar there. **Drag** a bar onto another to move it to that place. Click a bar to choose it; **Shift** and a click on another bar chooses every bar between, and dragging one of them moves them all. Then use *Bar actions* under the two tools, or the keys:

| To | Do |
|---|---|
| Insert an empty bar before it | **Insert** |
| Add an empty bar at the end | *Bar actions ▸ Add an empty bar at the end* |
| Duplicate it | **Ctrl+D** |
| Delete it | **Delete** |
| Empty it, leaving rests | *Bar actions ▸ Empty it: rests* |
| Move it earlier or later | **Alt+Left**, **Alt+Right** |

On one staff, a bar inserted, duplicated or deleted moves that staff's later music, and rests fill the end of whichever staff comes up short. Signs written between bars, such as a change of key or a repeat sign, stay where they are when bars move. Each is one Undo.

Every change is checked: unless each bar of each staff then holds exactly its notes, nothing is changed and the bottom bar says so. This happens with some music written in unusual ways, such as voices running across bar lines or `\parallelMusic`, and when a move would put a bar into one of another length. Change such bars in the text.

## Keys, metres and clefs

Drag a clef or metre from the palette onto a note to put `\clef` or `\time` before it. For a new key, choose one in the Score tab's **Key** group and click a note (seven common keys, or *Another key…* for all thirty); it is written as `\key d \major` at the start of that bar. A key or time change goes to every staff of the score, and a transposing instrument's staff gets the key it reads (concert D major is E major for a clarinet in B flat); a clef changes only its own staff. Add whole instrument staves with the Instruments tab's **Add instrument** ([Composition](composition.md)).

## Playing as you write

Play at any time: **Space** while you work on the score, **Ctrl+Space** anywhere, also in the text. Staves with no note in a line are left out of that line, as the prelude by Rachmaninoff asks, and clicks still find the right staff.

The score's lines are spaced from what is drawn: where the notes, marks or words of one staff touch those of the staff under it, that line is drawn again with room between them. An instrument's name stands at the left of the first line, and its short name, where the file gives one, at the left of the later lines, kept clear of the braces; a name of several words goes on two lines when that makes its column narrower. A word that a slur would cross is moved clear of it, and an octave sign over several voices of one staff is drawn once.

## The pages of the score

The score can show one page at a time (**View ▸ Show one page at a time**, Ctrl+Shift+P), turning pages with **Ctrl+Left** and **Ctrl+Right** beside the page arrows above the score, or follow the cursor along one line of music. A page is a sheet of paper: *Options ▸ Score view ▸ Paper* chooses it — A3, A4, A5, Letter, Legal or Tabloid, a sheet measured yourself in millimetres, laid upright or sideways — and the pages break at bar lines so a line of music is never cut in two. The paper is A4 with 2 cm margins until you choose another; *Fit the window* gives the pages the size of the window instead.

*View ▸ Fit the width* (**Ctrl+0**) zooms so that the lines of a page fill the window from side to side, with the page's margins out of sight. **Ctrl** and the wheel zoom too, and the note under the pointer stays where it is.

The screen page is a preview of the print: *Export as PDF* lays its pages out on the same paper, at the same size a printer would print it.

## Print-quality engraving

The staff you edit is Euterpes' own quick engraving. If [LilyPond](https://lilypond.org/) is installed, *Export* also offers PDF, PNG and SVG engraved by LilyPond, and a print preview. LilyPond is found in the usual places; if not, say where it is in Options. When LilyPond cannot engrave a score, a window shows what it said, with a **Go to line** button. See [LilyPond engraving](lilypond.md).

## Safety

LilyPond files can contain programs (Scheme). Euterpes' own reader does not run them, but LilyPond does when it engraves. Do not engrave a score from someone you do not trust unless you have read it.
