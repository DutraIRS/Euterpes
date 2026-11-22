# Playback and metronome

![The bottom bar and the metronome page](../website/assets/screenshots/metronome-light.png)

## Playing a score

Press **Ctrl+Space** or the green Play button. The cursor follows the music; press again to pause. **Ctrl+.** stops and returns to the start.
The sound comes from a built-in synthesiser, which is not a sampled orchestra. To hear something else, add [your own soundfont](#your-own-soundfont).

Written positions are exact fractions of a whole note inside Euterpes; they become seconds only at the sound card, so repeats, tuplets and tempo changes stay in step.

The bar along the bottom has:

| Control | What it does |
|---|---|
| Play, Stop | Start, pause and stop. |
| Tempo | The speed as a per cent of the written tempo, 25 to 200. The score is unchanged. |
| Metronome | Opens the Metronome page, where every metronome setting is. It lights up while the score clicks along with the music, and a small pendulum swings beside it whenever a metronome ticks. |
| Loop | Repeat the chosen bars. See [Practicing](practice.md#loop). |
| Constant speed | Space the notes by time, so the cursor moves at one speed. |
| Microphone | Keep the microphone closed, whatever asks for it. |
| Sound | Silence the whole program. |

Unsupported score syntax, articulations or dynamics may not sound as you expect. The text is always the authority.

## The metronome

There is one metronome, on the **Metronome** page (**Ctrl+4**, or the **Metronome** button in the bottom bar).

**On its own** it has a large swinging pendulum, the tempo with its Italian name, **−** (slower) and **+** (faster), beats per bar, **Tap** (tap the tempo you want, and the metronome follows) and **Start**. You can also take hold of the stick: pressing it starts the metronome, the height you drag it to sets the tempo (higher is slower, as with the weight of a clockwork metronome), and letting go keeps that tempo. Tempos go from 30 to 250 a minute. Playing the score stops it.

**With the score**, tick **Click along with the music** and the score clicks on every beat while it plays, with the accent on the first beat of each bar. The clicks follow the score's metre, pickups and tempo changes. **Count-in** sets the bars of clicks, up to four, before the music starts from the top.

While any metronome ticks, on whatever page, a small pendulum swings beside the Metronome button in the bottom bar, so one left running is never out of sight. Turn the small pendulum off in Options.

## Your own soundfont

*Options ▸ Sound* lets you add a SoundFont 2 (`.sf2`) file.

1. Choose **Add a soundfont…** and pick the file.
2. Choose which instrument plays **the music**, and which sounds **the tuner's tone** (or leave it on *Built-in sound* and *Pure tone*).
3. **Keep a copy in this program's own folder** copies the file into Euterpes' data folder. Otherwise the file stays where it is and is read from there.
4. **Remove** goes back to the built-in sound.

Exported WAV and MP3 files use the chosen sound. Without a soundfont, everything works with the built-in synthesiser. A file that cannot be used is refused with the reason.

## Export the sound

*Export as WAV* and *Export as MP3* render the performance in the background and write the file only where you chose. See [Import and export](import-export.md#audio).
