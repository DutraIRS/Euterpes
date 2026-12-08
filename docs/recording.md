# Recording into notation

Play a piece and Euterpes writes it down. Open **File ▸ Record from keyboard or
microphone…** or press **Record** at the right of the ribbon.

1. **Play with**: the on-screen and computer keys (A S D F… for the white keys, Z and X to
   move the octave), a MIDI keyboard (press *Look for keyboards* if yours is not listed), or
   the microphone, which hears one note at a time.
2. Choose the **tempo**, the **time signature**, whether the **metronome** clicks and how many
   bars of **count-in** come first, and in **Round rhythm to** the shortest note value the
   score will use.
3. Press **Start**, play after the count-in, and press **Stop and make the score**.

The result opens as a new score that is not saved yet: save it to keep it. It is notated the
way a MIDI file is when you import one. Positions are rounded to the grid you chose, notes
that start together become chords, a piece played with both hands goes on two staves, long
notes are tied over bar lines, a note let go a little early (less than an eighth note before
the next, after three quarters of its time) lasts until the next, longer gaps become rests, and the key signature is guessed from the
notes. The score is plain LilyPond text, so you can tidy anything by hand, or record again.

Without the metronome there is no count-in: your first note starts the first bar, and the
tempo you chose is still what the rhythm is measured against.

The Android app has *Record* too, with the same choices and the same notation; see [Android](android.md).

## Privacy and limits

The microphone is analyzed as you play and never recorded. The notes you play are kept in
memory only until you save the score. A take stops by itself after twenty minutes, and the
score says so.

## Not yet

Triplets are not offered: they would be rounded to the nearest sixteenth note.
