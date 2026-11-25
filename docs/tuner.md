# The tuner

Open **Tuner** (**Ctrl+3**).

![The Tuner page](../website/assets/screenshots/tuner-light.png)

## Tune by needle

Press **Listen** and play one note at a time. The tuner shows:

- the **name of the note** in the middle,
- a **needle** on an arc from minus 50 to plus 50 cents: it leans to the left when you are flat and to the right when you are sharp,
- the **cents** off, as a number.

Within 5 cents of the note, the needle is in the green zone and you are in tune. Press **Stop listening** when you are done.

The tuner listens to the microphone. It opens it only while Listen is on; what it hears is analysed at once and never stored. If the microphone is muted in the bottom bar, the button says so; click it to allow listening.

## Tune by ear: the tone

Press **Play tone** to sound the note to tune to, and **Stop tone** to end it. Choose the note with the note and octave boxes (octaves 0 to 8) or, for an instrument, a string.

**Tune.** The list after **Tune** chooses what you tune: *Any note* tunes whatever you play. *Guitar*, *Bass guitar*, *Ukulele*, *Violin*, *Viola* and *Cello* list their open strings in standard tuning; pick a string and its note is chosen for you.

**Strike.** **Strike** sounds the note once and lets it die away, as a plucked or struck string does: in the instrument's own sound when your soundfont has it (a guitar for the guitar's strings), otherwise as a pure tone.

**Played as.** The list after **Played as** gives the held tone its sound: the pure sine wave, or an instrument of your soundfont that holds its sound (organs, bowed strings, winds, pads). A piano, a guitar or a bell dies away, so it is offered only through **Strike**. Choosing the violin, viola or cello also chooses its sound for the tone. A held tone carries on in the new sound. Without a soundfont the box only offers the pure tone; add one under *Options ▸ Sound* ([Your own soundfonts](soundfonts.md)), or choose one in the installer.

## Fixed mode

Tick **Compare with the chosen note** and the needle measures how far you are from the chosen note or string, rather than from the nearest note. It is the way to tune a string that is very far out: you see how much to turn the peg, instead of a different note's name.

## The reference pitch

**A4 =** sets the frequency of the A above middle C, from 400 to 480 Hz. The default is 440 Hz. Use 415 Hz for many Baroque ensembles. The tone and the needle both follow it.

## While you tune

**This session** charts the cents off over the whole session, from its start at the left to now at the right, with the time under it, so a slow drift (a flute going flat as it warms, say) shows as a slope however long you play. Under the chart, the session in words: how long, the share in tune, and whether it is going flat or sharp, and by how many cents a minute. The summary counts every reading of the session, not only its last minutes. Readings more than 50 cents off, as when a string is still far from its note in fixed mode, are not counted as tuning.

When you stop listening, the summary stays as *Last session* until you listen again. Nothing about your tuning is kept: no history, not even the numbers.
