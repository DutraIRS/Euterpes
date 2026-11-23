# Composition

Open **Composition** (**Ctrl+5**) to add instruments to a score, see whether each staff fits what its instrument can play, and save one staff as a part of its own. Every change is made in the text, so **Ctrl+Z** takes it back.

![The Composition page](../website/assets/screenshots/composition-light.png)

## Add an instrument

Choose an instrument under **Add an instrument** and press **Add staff**. The staff is added under the others, named after the instrument (the name is drawn at the left of the first line, as in a printed score), with its clef, the score's key and rests, and Euterpes takes you to the Write page to fill it.

A transposing instrument is written as its player reads it and played at concert pitch: a clarinet in B flat's staff is written a tone higher than it sounds, in its own key, and Euterpes knows it (LilyPond's `\transposition`).

The instruments are piccolo, flute, oboe, clarinet in B flat, bassoon, French horn in F, trumpet in B flat, trombone, tuba, violin, viola, cello, double bass and piano.

## Check a staff's range

Under **A staff of the score**, choose a **Staff**. Euterpes guesses the instrument from the staff's name and checks its range at once; change **Played by** and press **Check range** to check it against another. The result is either "Every note fits" or the notes outside the range, listed with their bars. Click one to see it selected on the Write page.

Ranges are written ranges, from the lowest to the highest practical note.

## Extract a part

Choose a staff and press **Extract this part…**. Euterpes saves that staff as a score of its own, to the file you choose: the score's text with the other staves cut out, so the part keeps its slurs, dynamics, words and lyrics. The original is not changed.
