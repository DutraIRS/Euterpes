# The tuner

Open **Tuner** (**Ctrl+3**).

![The Tuner page](../website/assets/screenshots/tuner-light.png)

## Tune by needle

The tuner is one dial. Its outer ring is a wheel of notes: the note in the visor at the top is the one to tune to, and the notes a semitone either side sit at 45°, so the next one is in sight. Turn it by dragging the ring, by clicking a note beside the visor, with the arrow keys (left and right a semitone, up and down an octave), or with the round buttons at the sides: *‹‹* down an octave, *‹* down a semitone, *›* up a semitone, *››* up an octave. Each note shows its name and octave with its other spelling: *C4 / B♯3*, *C♯4 / D♭4*. The names follow *Options ▸ General ▸ Note names*: in solfège they are in solfège, and in German letters B natural is H (and B is B♭). Inside the wheel, the needle shows the cents, and the round **Listen** button sits in the middle.

Press **Listen** and play one note at a time. The tuner shows:

- the **name of the note** in the middle,
- a **needle** on an arc from minus 50 to plus 50 cents: it leans to the left when you are flat and to the right when you are sharp,
- the **cents** off, as a number.

Within 5 cents of the note, the needle is in the green zone and you are in tune. Press **Stop listening** when you are done.

The tuner listens to the microphone. It opens it only while Listen is on; what it hears is analyzed at once and never stored. If the microphone is muted, the bottom bar says so; click the microphone there to allow listening.

## Tune by ear: the tone

**Long tone** sounds the note on the wheel, held at the A4 you set; press **Stop tone** to end it. **Strike** sounds it once and lets it die away. The two buttons are the same width.

**Tuning for.** The list chooses what you tune: *Any note* tunes whatever you play, with the wheel. *Guitar*, *Bass guitar*, *Ukulele*, *Violin*, *Viola* and *Cello* list their open strings in standard tuning; pick a string and its note is chosen for you, and the wheel turns to it.

**Strike** sounds the note once and lets it die away, as a plucked or struck string does: in the sound chosen under *Instrument (soundfont)* when there is one, otherwise the instrument's own sound when your soundfont has it, otherwise as a plain tone.

**Instrument.** The list under **Instrument (soundfont)** gives the held tone its sound: the plain tuning tone, or an instrument of your soundfont that holds its sound (organs, bowed strings, winds, pads). A piano, a guitar or a bell dies away, so it is offered only through **Strike**. Choosing the violin, viola or cello also chooses its sound for the tone. A held tone carries on in the new sound. Without a soundfont the box only offers the plain tuning tone; add one under *Options ▸ Sound* ([Your own soundfonts](soundfonts.md)), or choose one in the installer.

## Goal note

Tick **Set as goal note** and the wheel locks on the note it shows: dragging it and the arrow keys no longer turn it, while the round buttons move the goal note itself, and the needle measures how far you are from that note or string, rather than from the nearest note. The green band is 5 cents either side of the goal. Untick it and the wheel turns to the note you play, and the needle shows the cents from that note. It is the way to tune a string that is very far out: you see how much to turn the peg, instead of a different note's name.

## The reference pitch

**A4 =** sets the frequency of the A above middle C, from 400 to 480 Hz. It names the note as *Note names* does (*La4 =* in solfège). The default is 440 Hz. Use 415 Hz for many Baroque ensembles. The tone and the needle both follow it.

## While you tune

**Tuning evolution** charts the cents off over the whole session, from its start at the left to now at the right, with the time under it, so a slow drift (a flute going sharp as it warms, say) shows as a slope however long you play. Under the chart, the session in words: how long, the share in tune, and whether it is going flat or sharp, and by how many cents a minute. The summary counts every reading of the session, not only its last minutes. Readings more than 50 cents off, as when a string is still far from its note in fixed mode, are not counted as tuning.

When you stop listening, the summary stays as *Last session* until you listen again. Nothing about your tuning is kept: no history, not even the numbers.
