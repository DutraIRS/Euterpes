# Your own soundfonts

Euterpes plays with a small built-in synthesizer and needs nothing else. If you want a more
natural sound, download one of the free soundfonts Options offers, or bring any SoundFont 2
(`.sf2`) file you have. The program bundles none and downloads one only when you ask.

## From the installer

The Windows installer has a Sound page that offers one of three free General MIDI soundfonts,
or none. The installer's Sound page is in English only, so its choices are named here as it shows them:

| Choice | Soundfont | Size | Licence |
|---|---|---|---|
| None | the built-in synthesizer | nothing to download | |
| Light | TimGM6mb | about 6 MB | GPL 2 |
| Standard (recommended) | GeneralUser GS 2.0.3 | about 32 MB | GeneralUser GS licence |
| Best | MuseScore General | about 216 MB | MIT |

The file is downloaded while installing, with a progress bar, from a fixed address, and
checked against the SHA-256 checksum of one known version of it; a file that does not
match is refused. It is kept in the `Soundfonts` folder of Euterpes's local data, chosen for the
music and the tuner's tone (its grand piano), and listed under *Your soundfonts* in Options.
If the download fails or is cancelled, Euterpes is installed with its built-in synthesizer.

A silent install downloads nothing unless asked: `/SOUNDFONT=light`, `standard` or `best`.

## Downloading one from Options

Open Options and find Sound. Under *Free soundfonts to download* are the installer's three
(Light, Standard and Best, as in the table above), each with its size and licence. Below them,
under *Just for fun*, are playful ones the installer does not offer:

| Soundfont | Size | Licence | What it is |
|---|---|---|---|
| Chiptune: THV bChipFreak | about 1 MB | CC BY 4.0, Jayvee Enaguas | 8-bit style, every General MIDI instrument as square, saw and noise waves (a work in progress) |
| Toy keyboard: Hi-Fi Toy Keyboard | about 9 MB | CC0 | a toy harp, accordion, flute, celesta and more |
| Cartoon: LibreAnimals | about 1 MB | CC0 | a handful of cartoon-game sounds: piano, marimba, underwater harp, choir |

They are not made for every piece (the cartoon one has four instruments, and the others leave
some General MIDI instruments out, which then play as the piano).

- **Download** fetches it, with a progress bar and **Cancel**, from a fixed address (for the
  installer's three, the installer's own), and keeps it only if its SHA-256 checksum is right. It plays the music at once
  (its grand piano); the button then says *In use*.
- **Use** switches back to one downloaded before, with nothing downloaded again. Switching never
  deletes the others.
- **Delete** removes it from the computer, after asking. If it was playing, the built-in synthesizer
  takes over.

Downloaded soundfonts are kept in the `Soundfonts` folder of Euterpes's local data, beside any
copy you added, and are listed under *Your soundfonts* too. **Open the soundfonts folder**
shows that folder, to see the files or to put others there by hand.

## Adding one

Any SoundFont 2 file you have is welcome, from wherever you found it.


Open Options and find Sound.

1. Press *Add a soundfont…* and choose an `.sf2` file. Tick "Keep a copy in this program's own
   folder" first if you want the file copied to `Soundfonts` in Euterpes's local data folder;
   otherwise it stays where it is and is read from there.
2. The presets in the file are listed (name, bank, program). The first one plays the music at
   once.
3. Choose "Sound of the music" and "Sound of the tuner's tone" from the lists, and press
   **Apply** or **OK**. The tuner's tone takes the same preset as the music when a soundfont is added or used; choose another, or *Plain tuning tone*, from its list. A preset with a looped sample holds the
   tone for as long as you like; a one-shot sample (a drum, say) sounds once.
4. Your soundfonts are listed under "Your soundfonts", each with **Use** or **In use** (the one playing is in bold) and **Delete** or **Remove from list**. **Delete** removes a copy Euterpes made, after asking; **Remove from list** forgets a file used where it lies, and leaves the file there. Your original file is never deleted. "Built-in synthesizer" in the same list stops using a soundfont and keeps the file.

Adding, **Use**, **Delete** and **Remove from list** take effect at once, without waiting for
**Apply** and without restarting the sound. If the file cannot be read (damaged,
not a SoundFont 2 file, moved or deleted), Options says why and the built-in synthesizer plays.

## What is supported

Presets and instruments, key and velocity ranges, root key and tuning, loops, the volume
envelope (delay, attack, hold, decay, sustain, release) and attenuation. Filters, modulators,
effects, pan and SoundFont 3 (compressed) files are not supported. Samples are read from the
file when first played, so a large file costs little memory.

## Exports

WAV, FLAC, MP3 and Ogg Vorbis export, the audio of a piece added to the library and the command line's
`render --soundfont` all use the chosen preset for the music (the command line uses only the
file you name). The metronome click is always the built-in one.

## Privacy

Nothing is sent anywhere. The path to your file is kept in your preferences on this computer.
A download, from the installer or from Options and only when you choose one, only fetches the
file from where it is published
(GitHub for the light and standard ones, the toy keyboard and the cartoon one, the MuseScore
mirror at OSU Open Source Lab for the best one, and the Internet Archive for the chiptune one).

## On Android

The phone's *Options ▸ Sound* adds any SoundFont 2 file and downloads the same list, each
checked against its SHA-256. The score plays in the sound chosen once the phone has rendered
it; the tuner's tone stays the plain one. See [Euterpes on Android](android.md).
