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

**Instrument.** *Any note* tunes whatever you play. *Guitar*, *Bass guitar*, *Ukulele*, *Violin*, *Viola* and *Cello* list their open strings in standard tuning; pick a string and its note is chosen for you.

The tone is a pure sine wave by default. If you added a soundfont, you can give the tone an instrument sound under *Options ▸ Sound* ([Playback](playback.md#your-own-soundfont)).

## Fixed mode

Tick **Compare with the chosen note** and the needle measures how far you are from the chosen note or string, rather than from the nearest note. It is the way to tune a string that is very far out: you see how much to turn the peg, instead of a different note's name.

## The reference pitch

**A4 =** sets the frequency of the A above middle C, from 400 to 480 Hz. The default is 440 Hz. Use 415 Hz for many Baroque ensembles. The tone and the needle both follow it.

## History

The tuner draws a chart of the current session, and a bar chart of past sessions, in tune session by session. Hover to read the values. **Clear history** removes it. Up to 100 sessions are kept, as small summaries, in Euterpes' settings on this computer.
