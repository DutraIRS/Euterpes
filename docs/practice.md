# Practising

Open **Practise** (**Ctrl+2**). Euterpes plays the rest of the music while you play your part, and tells you how it went.

![The Practise page](../website/assets/screenshots/practise-light.png)

## Start a run

1. **Your part.** Choose the staff you play: *Right hand*, *Left hand*, or a staff by its number and clef. One voice at a time.
2. **The music.** Choose how the music behaves:
   - **Wait for me** stops at each note until you play it.
   - **Keep tempo** runs on at the tempo set in the bottom bar. Each note is judged *right*, *early*, *late*, *wrong* or *missed*.
3. **You play on.** Choose *On-screen and computer keys*, a MIDI keyboard (listed as *MIDI: name*; **Look for MIDI keyboards again** refreshes the list) or *Microphone (one voice)*.
4. Press **Start practising**.

**You should see** the cursor move to your first note. In Keep tempo each note is marked on the score as you play, and when you stop a summary says how many of the expected notes you found and what share was on time.

Also in the panel:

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

**You should see** "Input delay: n ms. It is set for practising." You can also set it by hand under *Options ▸ Input delay when practising* (0 to 400 ms). Raise it when notes played on time count as late.

## Loop

Repeat the bars you find hard.

1. Hold **Alt** and click or drag over the bars of the score; or set *From bar* and *to* in the panel.
2. Press the **Loop** button in the bottom bar, or tick **Repeat bars**.

The bars are shaded, and playback jumps back to their start whenever it reaches their end, in plain playback too.

Tick **Start slower, then speed up** to *Begin at* a per cent of the written tempo and be *Faster by* a step *each time*, up to 100 per cent. The Tempo box applies again when the loop is off.

In **Wait for me**, the music waits at the loop's notes on every pass. In **Keep tempo** each pass is judged on its own, and the marks show the pass in progress. Only notes inside the loop count towards the score.

## What the score shows while you play

Under **On the score**, three switches, each on its own and remembered:

- **Show what I played, as a shadow** draws your notes faintly on the staff, at the pitch and moment you played them, so early, late and wrong notes are easy to see.
- **Make the current note pulse** makes the note at the cursor swell and shrink once. In Wait for me, the chord the music waits for breathes until you play it.
- **Show note lengths as bars** draws after each note a bar as long as the note lasts, like a piano roll, coloured by how you played it.

## What to practise next

Each finished run adds to a small history of where notes went wrong. The panel turns it into up to three suggestions: a hand and bars that keep going wrong (with a **Loop these bars** button), or a kind of note that goes wrong more than the rest: leaps of a sixth or more, notes with accidentals, dotted or syncopated rhythms, fast passages, notes on ledger lines, chords, or a key signature.

Early and late notes are not counted, only wrong and missed ones. A single slip is not a pattern: a kind of note needs at least 8 tries and 3 mistakes, and a bar must have gone wrong in two runs. Until there is enough, the panel says "Keep practising and suggestions will appear here."

Only counts are kept: never the notes you played or the name of the piece (a piece is told apart by a hash of its notes). Old counts fade, and no more than 200 pieces are remembered. The counts are in `practice-progress.json` in the local data folder. **Forget my history** deletes the file.
