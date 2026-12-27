# Practicing

Open **Practice** (**Ctrl+2**). Euterpes plays the rest of the music while you play your part, and tells you how it went.

![The Practice page](../website/assets/screenshots/practice-light.png)

## Where things are

The **Practice** tab of the ribbon (it shows on this page only, beside View) begins with what every run needs: **Start practicing** and **Restart**, your **Part** and the **Tempo**. What is set once is behind the **Setup** button, which says what your notes are played on: press it to show or fold away **Input** and **On the score**. Beside this tab are three exercises, each a tab of its own with its own staff: the [rhythm game](#rhythm-game), [sight-reading](#sight-reading) and [dictation](#dictation). None of them touches the open piece, and the choices of each are remembered. In the [Android app](android.md), all three are tabs of the Practice page. The panel at the left, in the place the text has on the Write page, holds **How it went**, the **Loop**, **Recording** and, at its foot, **What to practice next**. Its tab on the divide folds it away and brings it back, and dragging the divide sets its width; both are remembered.

## Start a run

1. **Part.** Choose the staff you play: *Right hand*, *Left hand*, or a staff by its instrument's name (*Flute*, *Horn in F*), or by its number and clef when it has none. Tick several to play them together, such as both hands.
2. **Tempo.** Choose how the music behaves:
   - **Wait for me** stops at each note until you play it. Keys struck before the music gets to a note do not count for it, right or wrong: the music waits at every note, however many keys you strike ahead.
   - **Keep tempo** runs on at the tempo set in the bottom bar. Each note is judged *right*, *early*, *late*, *wrong* or *missed*. A wrong key played where a note was due is one mistake: it counts as wrong, not as missed as well.
3. **Input**, behind **Setup**. Choose *On-screen and computer keys*, a MIDI keyboard (listed as *MIDI: name*; **Look for MIDI keyboards again** refreshes the list) or *Microphone (one voice)*.
4. Press **Start practicing**, or Play in the bottom bar (**Space** on the score, **Ctrl+Space** anywhere): on the Practice page it starts a run. Stop (**Ctrl+.**) ends it, and the metronome with it. **Restart**, beside *Start practicing* (**Ctrl+R**), begins the run again from the start, or the loop's start, with the marks cleared; the unfinished run is not counted in your history.

**You should see** the cursor move to your first note. In Keep tempo each note is marked on the score as you play, and when you stop a summary says how many of the expected notes you found and what share was on time.

Also in the **Input** group:

- **Hear my part too** plays your part along with the rest.
- **Sound the notes I play** makes the notes you play sound (on by default).
- **Any octave counts** accepts the right note in any octave. Useful with the microphone, or for a voice an octave away.

### How long each note is held

In Keep tempo, and in the rhythm game and sight-reading, a note is judged as it ends too: let go well before its end, it is *too short*; held well past it, into the next note or a rest, it is *held too long*. Each of these is a second mark on a note already found, in the colour of early and late notes, and counted under the summary only when there is one. A note held too short or too long counts as half a right note in the large figure, and a run is perfect only with every note held its length.

Keys and a MIDI keyboard always tell when a note is let go, and a MIDI keyboard's sustain pedal counts: a key let go while the pedal is down is held until the pedal lifts. The microphone hears a note end only from an instrument that holds its sound, such as a flute, a violin or a voice. A piano or a guitar fades by itself, so with the microphone their lengths are not judged, and neither are the games' notes, which name no instrument.

### On-screen keys

With *On-screen and computer keys* a piano appears, with all 88 keys, A0 to C8. In a low window it is folded down when the page opens; its tab raises it. Click it, or play from the computer's keys: **A W S E D F T G Y H U J** are one octave from C, **K O L P ; '** continue it, **Z** and **X** move an octave down and up. See [Keyboard shortcuts](keyboard-shortcuts.md#the-on-screen-keyboard).

### Microphone

The microphone follows one voice at a time. It opens only while practice (or the tuner) listens, and what it hears is never stored. The microphone button in the bottom bar mutes it for the whole program. See [Privacy](privacy.md).

## Input delay

Every note you play reaches the program a few milliseconds late, and the delay differs between inputs.

1. Press **Calibrate** beside the input list.
2. Tap any note, or any key, in time with the clicks.
3. The median distance between click and tap is measured and set as the input delay.

**You should see** "Input delay: n ms. It is set for practicing." You can also set it by hand under *Options ▸ Practice ▸ Input delay when practicing* (0 to 400 ms). Raise it when notes played on time count as late.

## Loop

Repeat the bars you find hard.

**The quickest way:** select the notes (click one, Shift-click another), then press the **Loop** button in the bottom bar. The bars those notes are in repeat. The button names them, on every page, and a click on it ends the loop.

**Other ways:** right-click a bar and choose *Loop from here* or *Loop to here*. Or hold **Alt** and click or drag over the bars of the score, or set *From bar* and *to* in the panel at the left; then press **Loop**, or tick **Repeat bars**. With no notes selected, Loop repeats the bars chosen this way (bars 1 to 4 if none ever were).

The repeating bars are shaded on the score, and playback jumps back to their start whenever it reaches their end, in plain playback too.

Tick **Start slower, then speed up** to *Begin at* a per cent of the written tempo and be *Faster by* a step *each time*, up to 100 per cent. The Tempo box applies again when the loop is off.

In **Wait for me**, the music waits at the loop's notes on every pass. In **Keep tempo** each pass is judged on its own, and the marks show the pass in progress. Only notes inside the loop count towards the score.

## What the score shows while you play

Under **On the score**, behind **Setup**, three switches, each on its own and remembered:

- **Show what I played, as a shadow** rings each note you play in blue, at the pitch and moment you played it, with a thin blue bar under it as long as you held the key. A note played right is ringed around the written head, so you see it too; early, late and wrong notes stand apart. Keys pressed during a count-in leave no shadow.
- **Make the note at the cursor throb** makes it swell and shrink once. In Wait for me, the chord the music waits for breathes until you play it.
- **Show note lengths as bars** draws after each note a bar as long as the note lasts, like a piano roll, coloured by how you played it.

## Like a rhythm game

For the feel of a rhythm game, choose **Follow** in the ribbon's View tab (or *View ▸ Follow the cursor on one line*): the piece becomes one endless line across the middle of the view, the clef, key and time stay put at the left, and the bars slide towards a cursor that stays still. With the **Bouncing dot** cursor (*Options ▸ Practice ▸ Cursor style*) a ball lands on each note as it is due. The cursor style (a bar, a dot, the bouncing dot or an emoji) applies the moment it is chosen, when the score plays as well as when you practice.

*Options ▸ Practice* also chooses the **effects**. On the note you hit, **Throb the head of each note you hit** makes its head swell once, and **Grow and shake the whole note you hit** shakes the whole note; the throb of the note at the cursor, while it waits, is a switch of its own, **Make the note at the cursor throb**, also on the Practice page. The others burst from every note you hit: an expanding halo, a glowing aura, flying sparks, twinkling stars, floating hearts or **fireworks** (sparks that shoot up, arc over and fall), alone or together. The halo and the aura say how the note went: green when it was right and in time, amber when right but early or late (or the colours chosen under *Options ▸ Accessibility ▸ Verdict colours*). **Calm motion**, on the same Accessibility page, stops every one of these movements at once. The sparks, stars, hearts and fireworks take the palette chosen under *Effect colours*: every colour, unless you choose another. A wrong or missed note does not burst, and its colour on the score says what happened.

## Rhythm game

The **Rhythm** tab shows a few bars of rhythm to play in time. The music is made like a phrase: a bar comes back, another answers it, and the last bar closes on a held note.

1. Choose a **level**: *1* has quarter notes and half notes (in 3/4 the last bar closes on a dotted half); *2* adds rests, dotted half notes and whole notes; *3* adds eighth notes; *4* adds dotted notes, eighth rests and 6/8; *5* adds sixteenth notes, syncopation and 5/4; *6* adds notes tied over the bar line, 9/8 and 12/8. Choose how many **Bars** (1 to 8) and the **Tempo**, in beats a minute.
2. **Listen**, or Play in the bottom bar, plays the rhythm after a bar of clicks, so you hear how it goes.
3. Press **Start**, or Space. After a bar of clicks, play the rhythm: press any key of the computer or the **Tap** button, or play any note on the input chosen in the Practice tab, a MIDI keyboard or the microphone. Hold each note its length: a half note is held for two beats (see [How long each note is held](#how-long-each-note-is-held)). The pitch never counts. **Click the beat** keeps the clicks going while you play. **Stop**, or Esc, ends the run.

**You should see** each note coloured on the staff as it is judged, as in Keep tempo: in time, early, late or missed, with the same tolerance and the same [input delay](#input-delay). At the end a large figure gives the share in time, and a line under it counts each kind. Press **Start** to try the same bars again, or **New rhythm** for others.

## Sight-reading

The **Sight-reading** tab shows a few bars you have never seen, to play once, at sight, in time and at the written pitch.

1. Choose a **level** (the same as dictation's, below), how many **Bars**, a clef and the **Tempo**. Each level starts at a slow tempo of its own.
2. Read the bars. **Listen**, or Play in the bottom bar, plays them, if you want to hear them first; **New bars** makes others.
3. Press **Start**, or Space. After a bar of clicks, play the bars once on the input chosen in the Practice tab: a MIDI keyboard, the microphone or the on-screen piano. **Stop**, or Esc, ends the run.

**You should see** each note coloured as it is judged, the pitch and the timing together, as in a practice run, and at the end the share right and a line counting each kind.

## Dictation

The **Dictation** tab plays a short melody for you to write down, on a staff of its own in the tab. The writing tools are in the tab's ribbon, and the open piece is never touched.

1. Choose a **level**: *1* moves by step in C, G or F major, in quarter and half notes; *2* adds thirds, rests, D and B-flat major; *3* adds leaps to a fifth and eighth notes; *4* adds dotted notes, 6/8 and keys of three sharps or flats; *5* adds minor keys, ties, articulation and dynamics; *6* adds wide leaps, sixteenth notes and keys of four sharps or flats. Choose how many **Bars** and a clef. The key and the time signature are shown above the staff. As in the rhythm game, a bar comes back, another answers it, and the melody comes home to the tonic.
2. **Play** plays the melody after a bar of clicks. Play it as often as you like.
3. Write what you hear on the staff, which already has the melody's clef, key and time: choose a value under **Note** and click the staff, as on the Write page, though here a note makes no sound as it is placed, with the **Rests**, **Accidentals**, **Articulations** and **Dynamics** beside it. The tie (‿) under **Note** ties the note you click to the next one, for a note held over the bar line (level 5). With **Give the first note**, the staff begins with the melody's first note. **Undo** (or Ctrl+Z) takes back the last change, and **Clear** starts again.
4. Press **Check**.

**You should see** the sum out of 100 and, under it, six marks, each judged on its own:

- **Intervals** (20): the steps from each note to the next. A melody written a tone too high has every interval right.
- **Pitch** (20): the notes themselves, in the right octave.
- **Rhythm** (20): where each note begins and how long it lasts (a tie joins its notes).
- **Articulation** (15): staccato, accents and the other marks.
- **Dynamics** (10): the dynamic on each note.
- **Rests and ties** (15): the rests, where they are and how long, and the notes tied.

Where the melody has no marks of a kind, that kind follows the notes you have at the right moment, so an empty staff scores nothing. The melody then appears under your answer as it was written, each note green when your answer has it at the right pitch and moment and red when it does not. **Play** still plays the melody, and **Play yours** plays your answer as written, so you can hear where the two part. **New melody** makes another one.

## Record a run and watch it again

Tick **Record this run** in the panel at the left, then practice as usual. When the run ends it is saved, if you played anything. Restarting a run throws the unfinished recording away. A recording stops growing after 30 minutes.

**Recordings…** opens the saved runs:

- Choose one at the left. **Rename…** gives it a name; **Delete** removes it from the computer.
- **Play** runs the score as it ran: the cursor, the colour of each note as it was judged, the notes you played as shadows, and the effects you have chosen. Drag the slider to any moment, or click the score to go to when the run was there.
- The list under the score holds every note that was early, late, wrong or missed, with its time and bar. Click one to go to a second before it.
- You hear the other staves and the metronome as they sounded. With the microphone you hear your own recording; with a keyboard, the notes you played, in the program's sound.
- **Export audio…** writes that mix as WAV or MP3. **Export video…** writes an MP4 of the running score with the sound. It needs [ffmpeg](https://ffmpeg.org/) installed and on your PATH; Euterpes never downloads it, and the button stays grey without it.

Each recording is a folder in `Documents\Euterpes\Recordings\<piece>`, holding `take.json` (the score's text as it was, the notes, the marks) and, with the microphone, `microphone.wav`.

## What to practice next

Each finished run adds to a small history of where notes went wrong. The panel turns it into up to three suggestions: a hand and bars that keep going wrong (with a **Loop these bars** button), a part that goes wrong far more often than the others (practice it alone first), a habit of playing early or late (practice with the metronome), or a kind of note that goes wrong more than the rest: leaps of a sixth or more, notes with accidentals, dotted or syncopated rhythms, fast passages, notes on ledger lines, chords, or a key signature.

Early and late notes are not counted as mistakes, only wrong and missed ones; they are counted apart, to tell if you tend to rush or to drag (at least 5 early or late notes, a quarter of those played). A single slip is not a pattern: a kind of note needs at least 8 tries and 3 mistakes, and a bar must have gone wrong in two runs. Until there is enough, the panel says "Keep practicing and suggestions will appear here."

Only counts are kept: never the notes you played or the name of the piece (a piece is told apart by a hash of its notes). Old counts fade, and no more than 200 pieces are remembered. The counts are in `practice-progress.json` in the local data folder. **Forget my history** deletes the file.
