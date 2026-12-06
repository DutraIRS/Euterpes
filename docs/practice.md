# Practicing

Open **Practice** (**Ctrl+2**). Euterpes plays the rest of the music while you play your part, and tells you how it went.

![The Practice page](../website/assets/screenshots/practice-light.png)

## Where things are

The choices of a run are in the **Practice** tab of the ribbon (it shows on this page only, beside View): **Part**, **Tempo**, **Input** and **On the score**. The panel at the left, in the place the text has on the Write page, holds the **Loop**, **Start practicing**, **How it went** and **What to practice next**. Its tab on the divide folds it away and brings it back, and dragging the divide sets its width; both are remembered.

## Start a run

1. **Part.** Choose the staff you play: *Right hand*, *Left hand*, or a staff by its instrument's name (*Flute*, *Horn in F*), or by its number and clef when it has none. One voice at a time.
2. **Tempo.** Choose how the music behaves:
   - **Wait for me** stops at each note until you play it. Keys struck before the music gets to a note do not count for it, right or wrong: the music waits at every note, however many keys you strike ahead.
   - **Keep tempo** runs on at the tempo set in the bottom bar. Each note is judged *right*, *early*, *late*, *wrong* or *missed*.
3. **Input.** Choose *On-screen and computer keys*, a MIDI keyboard (listed as *MIDI: name*; **Look for MIDI keyboards again** refreshes the list) or *Microphone (one voice)*.
4. Press **Start practicing**, or Play in the bottom bar (**Ctrl+Space**): on the Practice page it starts a run. Stop (**Ctrl+.**) ends it, and the metronome with it. **Restart** beside Stop (**Ctrl+R**) begins the run again from the start, or the loop's start, with the marks cleared; the unfinished run is not counted in your history.

**You should see** the cursor move to your first note. In Keep tempo each note is marked on the score as you play, and when you stop a summary says how many of the expected notes you found and what share was on time.

Also in the **Input** group:

- **Hear my part too** plays your part along with the rest.
- **Sound the notes I play** makes the notes you play sound (on by default).
- **Any octave counts** accepts the right note in any octave. Useful with the microphone, or for a voice an octave away.

### On-screen keys

With *On-screen and computer keys* a piano appears. Click it, or play from the computer's keys: **A W S E D F T G Y H U J** are one octave from C, **K O L P ; '** continue it, **Z** and **X** move an octave down and up. See [Keyboard shortcuts](keyboard-shortcuts.md#the-on-screen-keyboard).

### Microphone

The microphone follows one voice at a time. It opens only while practice (or the tuner) listens, and what it hears is never stored. The microphone button in the bottom bar mutes it for the whole program. See [Privacy](privacy.md).

## Input delay

Every note you play reaches the program a few milliseconds late, and the delay differs between inputs.

1. Press the metronome button beside the input list.
2. Tap any note, or any key, in time with the clicks.
3. The median distance between click and tap is measured and set as the input delay.

**You should see** "Input delay: n ms. It is set for practicing." You can also set it by hand under *Options ▸ Input delay when practicing* (0 to 400 ms). Raise it when notes played on time count as late.

## Loop

Repeat the bars you find hard.

**The quickest way:** select the notes (click one, Shift-click another), then press the **Loop** button in the bottom bar. The bars those notes are in repeat.

**Other ways:** hold **Alt** and click or drag over the bars of the score, or set *From bar* and *to* in the panel at the left; then press **Loop**, or tick **Repeat bars**. With no notes selected, Loop repeats the bars chosen this way (bars 1 to 4 if none ever were).

The repeating bars are shaded on the score, and playback jumps back to their start whenever it reaches their end, in plain playback too.

Tick **Start slower, then speed up** to *Begin at* a per cent of the written tempo and be *Faster by* a step *each time*, up to 100 per cent. The Tempo box applies again when the loop is off.

In **Wait for me**, the music waits at the loop's notes on every pass. In **Keep tempo** each pass is judged on its own, and the marks show the pass in progress. Only notes inside the loop count towards the score.

## What the score shows while you play

Under **On the score**, three switches, each on its own and remembered:

- **Show what I played, as a shadow** rings each note you play in blue, at the pitch and moment you played it, with a thin blue bar under it as long as you held the key. A note played right is ringed around the written head, so you see it too; early, late and wrong notes stand apart. Keys pressed during a count-in leave no shadow.
- **Make the current note pulse** makes the note at the cursor swell and shrink once. In Wait for me, the chord the music waits for breathes until you play it.
- **Show note lengths as bars** draws after each note a bar as long as the note lasts, like a piano roll, coloured by how you played it.

## Like a rhythm game

For the feel of a rhythm game, choose **Follow** in the ribbon's View tab (or *View ▸ Follow the cursor on one line*): the piece becomes one endless line across the middle of the view, the clef, key and time stay put at the left, and the bars slide towards a cursor that stays still. With the **Bouncing dot** cursor (*Options ▸ Practice ▸ Cursor style*) a ball lands on each note as it is due. The cursor style (a bar, a dot, the bouncing dot or an emoji) applies the moment it is chosen, when the score plays as well as when you practice.

*Options ▸ Practice* also chooses the **effects**. On the note you hit, **Throb the head of each note you hit** makes its head swell once, and **Grow and shake the whole note you hit** shakes the whole note; the throb of the note at the cursor, while it waits, is a switch of its own above, **Make the note at the cursor throb**. The others burst from every note you hit: an expanding halo, a glowing aura, flying sparks, twinkling stars, floating hearts or **fireworks** (sparks that shoot up, arc over and fall), alone or together. The halo and the aura say how the note went: green when it was right and in time, amber when right but early or late. The sparks, stars, hearts and fireworks shine in every colour. A wrong or missed note does not burst, and its colour on the score says what happened.

## Record a run and watch it again

Tick **Record this run** above *Start practicing*, then practice as usual. When the run ends it is saved, if you played anything. Restarting a run throws the unfinished recording away. A recording stops growing after 30 minutes.

**Recordings…** opens the saved runs:

- Choose one at the left. **Rename…** gives it a name; **Delete** removes it from the computer.
- **Play** runs the score as it ran: the cursor, the colour of each note as it was judged, the notes you played as shadows, and the effects you have chosen. Drag the slider to any moment.
- The list under the score holds every note that was early, late, wrong or missed, with its time and bar. Click one to go to a second before it.
- You hear the other staves and the metronome as they sounded. With the microphone you hear your own recording; with a keyboard, the notes you played, in the program's sound.
- **Export audio…** writes that mix as WAV or MP3. **Export video…** writes an MP4 of the running score with the sound. It needs [ffmpeg](https://ffmpeg.org/) installed and on your PATH; Euterpes never downloads it, and the button stays grey without it.

Each recording is a folder in `Documents\Euterpes\Recordings\<piece>`, holding `take.json` (the score's text as it was, the notes, the marks) and, with the microphone, `microphone.wav`.

## What to practice next

Each finished run adds to a small history of where notes went wrong. The panel turns it into up to three suggestions: a hand and bars that keep going wrong (with a **Loop these bars** button), a part that goes wrong far more often than the others (practice it alone first), a habit of playing early or late (practice with the metronome), or a kind of note that goes wrong more than the rest: leaps of a sixth or more, notes with accidentals, dotted or syncopated rhythms, fast passages, notes on ledger lines, chords, or a key signature.

Early and late notes are not counted as mistakes, only wrong and missed ones; they are counted apart, to tell if you tend to rush or to drag (at least 5 early or late notes, a quarter of those played). A single slip is not a pattern: a kind of note needs at least 8 tries and 3 mistakes, and a bar must have gone wrong in two runs. Until there is enough, the panel says "Keep practicing and suggestions will appear here."

Only counts are kept: never the notes you played or the name of the piece (a piece is told apart by a hash of its notes). Old counts fade, and no more than 200 pieces are remembered. The counts are in `practice-progress.json` in the local data folder. **Forget my history** deletes the file.
