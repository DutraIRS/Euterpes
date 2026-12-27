# Playback and metronome

![The bottom bar and the metronome page](../website/assets/screenshots/metronome-light.png)

## Playing a score

Press **Space** on the score, **Ctrl+Space** anywhere, or the green Play button. The cursor follows the music; press again to pause. You can scroll while it plays (the wheel, the scroll bars, the middle button, the page arrows): the view stays where you put it, and follows the cursor again once the cursor is back in sight or after four seconds untouched. **Ctrl+.** stops and returns to the start.

To start elsewhere, right-click the music and choose *Play from here*, or, in Read, click a note and press Play. The **strip over the bottom bar** shows the whole piece and how far it is, with the bars that repeat shaded: rest the mouse on it to read which bar is there, click to go to that bar, or drag to move through the piece, also while it plays.

The sound comes from a built-in synthesizer, which is not a sampled orchestra. To hear something else, add [your own soundfont](#your-own-soundfont).

Written positions are exact fractions of a whole note inside Euterpes; they become seconds only at the sound card, so repeats, tuplets and tempo changes stay in step.

The score plays as a musician reads it: repeats and their endings, and the first *D.C.* (da capo) or *D.S.* (dal segno) written at a note. At the end of that bar the music goes back to the start or to the segno and plays on without its repeats (each once, with its last ending), stopping at the end of the bar marked *Fine* for *al Fine*, or leaving at the first coda sign for the second for *al Coda*. A *D.S.* with no segno in the score is played as written.

The bar along the bottom has:

| Control | What it does |
|---|---|
| Play, Stop | Start, pause and stop. |
| Tempo | The speed as a per cent of the written tempo, 25 to 400. The score is unchanged. |
| Metronome | Starts and stops the metronome. Its arrow opens the Metronome page and sets the count-in. Its icon, a small pendulum, swings while the metronome ticks. |
| Loop | Repeat bars: those of the selected notes, or else the bars chosen with Alt and a drag over the score (or in the Practice panel). They are shaded, and the button names them ("Bars 5 to 8"); a click on it ends the loop. See [Practicing](practice.md#loop). |
| Constant speed | Space the notes by time, so the cursor moves at one speed along every line of the piece. The piece's busiest bar sets the speed, so dense music spreads out over more lines instead of crowding together; only a bar too long for one line is squeezed. |
| Microphone | Keep the microphone closed, whatever asks for it. |
| Sound | Silence the whole program. |

Words that change the tempo are played: *rit.*, *rall.* and *ritardando* slow down, *accel.* and *stringendo* speed up, gradually from their note to *a tempo*, the next tempo mark or such word, a double, final or repeat bar line, or the end. *poco* makes the change smaller and *molto* larger. The metronome and practice follow.

Slurred notes are heard joined: each sounds on briefly into the next, as a player's legato does, and the last note under the slur lets go on time.

**Playback ▸ Solo** plays one staff alone, such as one hand of a piano piece; **All parts** brings the others back, and so does opening another piece. Exported sound always has every staff.

Unsupported score syntax, articulations or dynamics may not sound as you expect. The text is always the authority.

## The metronome

There is one metronome, with one switch: the **Metronome** button in the bottom bar, and **Start** and **Stop** on the **Metronome** page (**Ctrl+4**, or the button's arrow), are the same switch. Turn it off in one place and it is off everywhere. It is off whenever Euterpes starts.

While it is on, it clicks along with the score when the score plays, on every beat with the accent on the first of each bar, following the score's metre, pickups and tempo changes. When the score reaches its end, it ticks on its own at the Metronome page's tempo. **Stop** stops the score and the metronome together, and so does the end of a practice run.

**The Metronome page** has a large swinging pendulum, the tempo with its Italian name, **−** (slower) and **+** (faster), beats per bar and **Tap** (tap the tempo you want, and the metronome follows). You can also take hold of the stick: the height you drag it to sets the tempo (higher is slower, as with the weight of a clockwork metronome), and letting go starts the metronome at that tempo, swinging from the side you let go on. A click on the swinging stick stops it. Tempos go from 30 to 250 a minute. **View** shows the beat another way instead of the pendulum: a **bar of beats** (a mark for each beat, filling up through the bar), a **swinging ball** (it reaches an end on each click), a **circle** (a slice growing to a full circle over the bar, a tick for each beat) or a **polygon** (a figure with a side for each beat: a ball rolls along one side a beat and runs into the next on the click, which lights up; the bar over, it is back where it began). The first beat of a bar lights in the accent colour. The page remembers the view.

**Count-in before the score starts** (on the page, or *Count-in before playing* in the arrow of the bottom bar's button) sets how many bars, up to four, the metronome clicks after you press Play and before the music starts from the top. It is *Off* by default: the music starts at once.

While the metronome ticks, on whatever page, the small pendulum on its button in the bottom bar swings. Turn the small pendulum off in Options.

The metronome can also swing **behind the score**, large and pale, so you see the beat without looking away from the notes. Tick *Show it behind the score* in the arrow of the bottom bar's button and set its **size** there: it shows while the menu is open, so you see the size as you choose it. After that it appears whenever the metronome ticks, in the look chosen as **View** on the Metronome page. Both choices are in Options too.

## Your own soundfont

*Options ▸ Sound* lets you add a SoundFont 2 (`.sf2`) file.

1. Choose **Add a soundfont…** and pick the file.
2. Choose which instrument plays under **Sound of the music**, and which under **Sound of the tuner's tone** (or leave them on *Built-in synthesizer* and *Plain tuning tone*).
3. **Keep a copy in this program's own folder** copies the file into Euterpes' data folder. Otherwise the file stays where it is and is read from there.
4. Under **Your soundfonts**, **Use** beside *Built-in synthesizer* goes back to it, and **Use** beside a file you added before takes that one again. **Delete** (for a copy) or **Remove from list** takes a file off the list; your original file is not touched.

A staff that names its own sound (LilyPond's `midiInstrument`, which [giving a staff an instrument](composition.md) writes) plays that General MIDI sound of your soundfont; every other staff, and a staff whose sound the file lacks, plays the instrument you chose. The built-in synthesizer has one sound for everything.

Exported WAV, FLAC, MP3 and Ogg Vorbis files use the chosen sound. Without a soundfont, everything works with the built-in synthesizer. A file that cannot be used is refused with the reason.

## Export the sound

*Export as WAV*, *Export as FLAC*, *Export as MP3* and *Export as Ogg Vorbis* render the performance in the background, with the bottom bar showing how far it has gone, and write the file only where you chose. See [Import and export](import-export.md#audio).
