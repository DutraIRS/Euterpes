# Composition: instruments, ranges and parts

The **Score** tab's **Instruments** group adds instruments to a score, checks whether each staff fits what its instrument can play, and saves one staff as a part of its own. Every change is made in the text, so **Ctrl+Z** takes it back. (These tools had a page of their own before; they now sit with the other writing tools.)

## Add an instrument

Press **Add instrument** and choose one from its menu. The staff is added under the others, named after the instrument (the name is drawn at the left of the first line, as in a printed score), with its clef, the score's key and rests, and Euterpes takes you to the Write page to fill it.

A transposing instrument is written as its player reads it and played at concert pitch: a clarinet in B flat's staff is written a tone higher than it sounds, in its own key, and Euterpes knows it (LilyPond's `\transposition`).

The instruments are piccolo, flute, oboe, clarinet in B flat, bassoon, French horn in F, trumpet in B flat, trombone, tuba, violin, viola, cello, double bass and piano.

## Change a staff's instrument

Press **Change instrument**, choose the staff and then the instrument (a score with one staff lists the instruments at once). Euterpes writes on that staff the instrument's name, its sound (`midiInstrument`), its transposition and its clef; the notes stay as written, and the rest of the staff's settings stay too. A piano changes no clef, since its two staves have one each. Music written outside any `\new Staff` gets one. If a staff cannot be changed without changing another, such as two staves sharing the music that holds their clef, Euterpes says so and leaves the text alone.

With a [soundfont](playback.md#your-own-soundfont), the staff then plays the instrument's sound.

## Check a staff's range

Press **Instruments…**. The **Instruments** window opens beside the score, without blocking it. Under **A staff of the score**, choose a **Staff**. Euterpes guesses the instrument from the staff's name and checks its range at once; change **Played by** to check it against another. The result is either "Every note fits" or the notes outside the range, listed with their bars. Click one to see it selected on the score, while the window stays open for the next. **Use for this staff** gives the staff that instrument. The window can also add, name, order and remove staves, and extract a part.

Ranges are written ranges, from the lowest to the highest practical note. On a staff that has an instrument, notes outside its range are drawn in red on the screen; exports and prints stay as they are.

## Extract a part

Press **Extract part** and choose the staff from its menu (or press **Extract this part…** in the Instruments window). Euterpes saves that staff as a score of its own, to the file you choose: the score's text with the other staves cut out, so the part keeps its slurs, dynamics, words and lyrics. The original is not changed.
