# Classical music synthesis from MIDI

This directory contains tools to synthesize famous classical pieces from free, public-domain
MIDI files. No copyright concerns — only using compositions that are centuries old and in the
public domain.

## Why synthesize classical music?

**Advantages:**
- ✅ Completely royalty-free (compositions are public domain)
- ✅ No YouTube copyright strikes
- ✅ Customizable tempo, instruments, effects
- ✅ Perfect for educational/tutorial content
- ✅ Can adjust length to match video duration
- ✅ Professional, recognizable music (Bach, Chopin, Beethoven, etc.)

**Disadvantages:**
- ⚠️ Synthetic sound (not a real orchestra)
- ⚠️ Requires setup (FluidSynth + SoundFont)
- ⚠️ Rendering takes time for long pieces

## Available pieces

The module `synthesis.py` includes metadata for 8+ classical pieces:

| Piece | Composer | Character | Best for |
|-------|----------|-----------|----------|
| Chopin Nocturne Op. 9 No. 2 | Chopin | Romantic, elegant | Tutorials, calm sections |
| Beethoven Symphony No. 5 | Beethoven | Dramatic, iconic | Dramatic intro, features |
| Flight of the Bumblebee | Rimsky-Korsakov | Virtuosic, rapid | Fast sequences, playback |
| Clair de Lune | Debussy | Impressionistic, dreamy | Closing, calm background |
| Bach Prelude in C Major | Bach | Baroque, meditative | Educational content |
| Turkish March | Mozart | Classical, rhythmic | Feature demos |
| Rachmaninoff Prelude | Rachmaninoff | Romantic, dramatic | Dramatic sections |
| Spring (Four Seasons) | Vivaldi | Baroque, joyful | Opening, energetic |

## Setup

### 1. Install FluidSynth

**macOS:**
```bash
brew install fluidsynth
```

**Linux (Ubuntu/Debian):**
```bash
sudo apt install fluidsynth
```

**Windows:**
Download from [fluidsynth.org](https://www.fluidsynth.org/download/) and add to PATH.

### 2. Get a SoundFont

A SoundFont (.sf2 or .sf3) contains the instrument samples FluidSynth uses to synthesize MIDI.

**Free high-quality options:**

1. **FluidR3 GM** (classic, 11MB)
   - Download: [FluidR3_GM.sf2](https://github.com/FluidSynth/fluidsynth/blob/master/sf2/FluidR3_GM.sf2)
   - Good for all instruments

2. **MuseScore General** (modern, 65MB)
   - Included with MuseScore 4 (free download at [musescore.com](https://musescore.com/))
   - Better piano and strings
   - Path: `C:\Program Files\MuseScore 4\sound\MuseScore_General.sf3` (Windows)

3. **Timbral Piano** (specialized, 37MB)
   - Download: [Timbral Piano SoundFont](https://freepats.zenvoid.org/Piano/Timbral-Piano/)
   - Excellent piano sound (Chopin, Rachmaninoff pieces)

### 3. Install Python audio libraries

```bash
pip install pydub
```

(Optional but recommended for audio effects: fade-in/out, trimming)

## Usage

### Quick start

```python
from synthesis import MidiSynthesizer

# Create synthesizer (uses MuseScore SoundFont if available)
synth = MidiSynthesizer()

# Render MIDI file to WAV
synth.render("chopin_nocturne.mid", "output/chopin.wav")
```

### With effects (fade, trim)

```python
synth.render_with_effects(
    "flight_of_bumblebee.mid",
    "output/bumblebee.wav",
    fade_in=1.0,      # 1 second fade-in
    fade_out=2.0,     # 2 second fade-out
    trim_end=90,      # Trim to 90 seconds
)
```

### List available pieces

```python
from synthesis import list_available_pieces

for key, info in list_available_pieces().items():
    print(f"{info['title']} by {info['composer']}")
    print(f"  Duration: {info['duration_seconds']}s")
    print(f"  Best for: {', '.join(info['use_cases'])}")
```

### Custom SoundFont

```python
synth = MidiSynthesizer(
    soundfont="/path/to/Timbral-Piano.sf2",
    sample_rate=48000,
    bit_depth=24
)
```

## Obtaining MIDI files

Public-domain MIDI files are freely available from several sources:

### Recommended sources

| Source | URL | Quality | License |
|--------|-----|---------|---------|
| **IMSLP** (Petrucci Music Library) | [imslp.org](https://imslp.org/) | Excellent | PD or CC |
| **MusicXML.com** | [musicxml.com](https://www.musicxml.com/) | Good | PD |
| **Piano Midi** | [piano-midi.de](http://www.piano-midi.de/) | Good | PD |
| **Free Midi Database** | [freemidi.org](https://freemidi.org/) | Variable | PD or CC |
| **Classical MIDI** | [classicalmidi.co.uk](http://www.classicalmidi.co.uk/) | Good | PD |

### Verification

Before using a MIDI file, verify:
1. **Composition is public domain** - Published before ~1928 in most countries
2. **MIDI transcription is public domain** - Some transcriptions are copyrighted
3. **Source is reputable** - IMSLP and official archives are safest

**Public domain regions:**
- **USA**: Published before 1928
- **EU**: Published before 1944
- **Most countries**: Generally pre-1900 is safe

### Workflow

1. Find composition on IMSLP (search by composer/title)
2. Download a MIDI transcription (often multiple versions available)
3. Place in `music/midi/` directory
4. Add entry to `synthesis.py` CLASSICAL_PIECES dict if needed
5. Synthesize with `synthesis.py`

## Workflow example

```bash
# 1. Download Chopin Nocturne from IMSLP
# Save as: music/midi/chopin_nocturne_op9_2.mid

# 2. Create synthesis script: music/render_all.py
python -c "
from synthesis import MidiSynthesizer

synth = MidiSynthesizer()

# Render full piece
synth.render('music/midi/chopin_nocturne_op9_2.mid', 'output/chopin_full.wav')

# Render excerpt with fade (for intro)
synth.render_with_effects(
    'music/midi/chopin_nocturne_op9_2.mid',
    'output/chopin_intro.wav',
    fade_in=0.5,
    fade_out=1.0,
    trim_end=20  # 20 seconds for intro
)
"

# 3. Use in video
# video_script.py includes: add_music_track('output/chopin_intro.wav')
```

## Common issues

### FluidSynth not found
```
Error: FluidSynth not found. Install with: brew install fluidsynth
```
→ Make sure FluidSynth is installed and in PATH.

### No SoundFont found
```
Error: FileNotFoundError - No SoundFont found
```
→ Install MuseScore 4 or download FluidR3_GM.sf2 manually.

### Poor audio quality
→ Try different SoundFont (Timbral Piano is excellent for piano pieces).
→ Increase sample rate to 48000 Hz.
→ Check MIDI file quality (some transcriptions are better than others).

### Audio is too quiet
→ Use FluidSynth's `-g` (gain) option in render.
→ Post-process with ffmpeg to normalize.

## Tips for best results

1. **Piano pieces** (Chopin, Rachmaninoff, Debussy)
   - Use Timbral Piano SoundFont
   - Render at 48000 Hz, 24-bit

2. **Orchestral pieces** (Beethoven, Vivaldi, Mozart)
   - Use MuseScore General SoundFont
   - May need to adjust MIDI channel mapping

3. **Fast/technical pieces** (Flight of the Bumblebee, Rimsky-Korsakov)
   - Ensure MIDI transcription is accurate
   - Test playback in MuseScore before synthesizing

4. **Matching video pace**
   - Use `trim_end` to shorten pieces
   - Use `fade_out` for smooth endings
   - Render at desired video frame rate (60fps = 44100 Hz sample rate)

5. **Post-processing**
   - Use Audacity to add gentle EQ or compression
   - Normalize to -3dB to avoid clipping
   - Add vinyl/tape warmth for character (optional)

## Legal notes

✅ **Safe to use:**
- Compositions by deceased composers (100+ years old typically)
- Public domain in USA, EU, etc.
- Synthesized from public domain MIDI files

❓ **Verify:**
- Some MIDI transcriptions may have copyright
- When in doubt, cite the source
- Check IMSLP license tag on each file

## Contributing

To add a new classical piece:

1. Find public domain MIDI file
2. Download and test synthesis
3. Add to `synthesis.py` CLASSICAL_PIECES dict
4. Create GitHub PR or issue with metadata

Example:
```python
"bach_toccata_fugue": {
    "title": "Toccata and Fugue in D minor, BWV 565",
    "composer": "Johann Sebastian Bach",
    "duration_seconds": 600,
    "use_cases": ["dramatic_intro", "feature_showcase"],
    "tempo_bpm": 80,
    "character": "Baroque, dramatic, organ",
},
```

## Resources

- **FluidSynth docs**: https://www.fluidsynth.org/
- **SoundFont format**: https://en.wikipedia.org/wiki/SoundFont
- **MIDI specification**: https://en.wikipedia.org/wiki/MIDI
- **Public domain music**: https://en.wikipedia.org/wiki/Public_domain_music
