# Your own soundfonts

Euterpes plays with a small built-in synthesiser and needs nothing else. If you want a more
natural sound, you can bring your own SoundFont 2 (`.sf2`) file. Euterpes bundles none and
downloads none; free ones exist, and you choose where to get yours.

## Adding one

Open Options and find Sound.

1. Press Add a soundfont and choose an `.sf2` file. Tick "Keep a copy in this program's own
   folder" first if you want the file copied to `Soundfonts` in Euterpes's local data folder;
   otherwise it stays where it is and is read from there.
2. The presets in the file are listed (name, bank, program). The first one plays the music at
   once.
3. Choose "Sound of the music" and "Sound of the tuner's tone" from the lists. The tuner's
   tone is the pure tone unless you choose a preset. A preset with a looped sample holds the
   tone for as long as you like; a one-shot sample (a drum, say) sounds once.
4. Remove stops using the file. A copy Euterpes made is deleted; your original never is.

Changes take effect at once, without restarting the sound. If the file cannot be read (damaged,
not a SoundFont 2 file, moved or deleted), Options says why and the built-in sound plays.

## What is supported

Presets and instruments, key and velocity ranges, root key and tuning, loops, the volume
envelope (delay, attack, hold, decay, sustain, release) and attenuation. Filters, modulators,
effects, pan and SoundFont 3 (compressed) files are not supported. Samples are read from the
file when first played, so a large file costs little memory.

## Exports

WAV and MP3 export, the library's first hearing of a piece and the command line's
`render --soundfont` all use the chosen preset for the music (the command line uses only the
file you name). The metronome click is always the built-in one.

## Privacy

Nothing is sent anywhere. The path to your file is kept in your preferences on this computer.
