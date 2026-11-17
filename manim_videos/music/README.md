# Music sourcing for Euterpes videos

This directory contains tools and guidance for sourcing music for video content, with two approaches:

1. **Classical music synthesis** (recommended) - Synthesize public-domain classical pieces
2. **Royalty-free licensed music** - Use pre-existing CC0 and CC-BY tracks

## 🎼 Classical Music Synthesis (Recommended)

We can synthesize public-domain classical pieces from MIDI files using **FluidSynth**.
This provides high-quality, recognizable music (Chopin, Beethoven, Bach, etc.) without
any copyright concerns.

**Benefits:**
- ✅ Completely royalty-free (compositions are 100+ years old)
- ✅ No YouTube copyright strikes
- ✅ Customizable tempo, instruments, effects
- ✅ Famous, professional-sounding pieces
- ✅ Can adjust length to match video duration

**Available pieces:**
- Chopin Nocturne Op. 9 No. 2 (romantic, elegant)
- Beethoven Symphony No. 5 (dramatic, iconic)
- Flight of the Bumblebee (fast, energetic)
- Debussy Clair de Lune (dreamy, peaceful)
- Bach Prelude in C Major (baroque, meditative)
- Mozart Turkish March (rhythmic, entertaining)
- Rachmaninoff Prelude (dramatic, intense)
- Vivaldi Spring (joyful, energetic)

**Quick start:**
```bash
# 1. See setup instructions in SYNTHESIS.md
# 2. Download MIDI files from IMSLP
# 3. Run render script:
python render_classical_tracks.py

# Output tracks go to output/ directory
```

See **SYNTHESIS.md** for full setup and usage guide.

---

## Licensing and attribution requirements

All music used (whether synthesized or royalty-free) must be:
1. **Royalty-free** (CC0, CC-BY, public domain, or similar permissive licence)
2. **Properly attributed** in video descriptions and credits
3. **Suitable for YouTube** (no copyright strikes)

## Recommended music sources

### CC0 / Public Domain
- **[Free Music Archive](https://freemusicarchive.org/)** - Curated collection, clear licensing
- **[Incompetech](https://incompetech.com/)** - Kevin MacLeod's extensive library (CC-BY)
- **[YouTube Audio Library](https://www.youtube.com/audiolibrary)** (requires YouTube account)
- **[Freepd](https://freepd.com/)** - Attribution-free music for creators
- **[Zapsplat](https://www.zapsplat.com/)** - Free sound effects and music

### Creative Commons BY
- **[ccMixter](https://ccmixter.org/)** - Community music remix site
- **[Unminus](https://www.unminus.com/)** - Premium-quality royalty-free
- **[Pexels Music](https://www.pexels.com/music/)** - Partner with Freepd

## Music categories needed

For Euterpes videos, we need several types of background music:

### Intro/Title sequences
- Uplifting, modern piano or instrumental
- 10-30 seconds
- Example: Kevin MacLeod - "Carefree"

### Tutorial/Educational sections
- Calm, non-distracting background music
- Minimal percussion to avoid blocking voice
- Example: Kevin MacLeod - "Sunny"

### Feature demonstrations
- Dynamic but not aggressive
- 2-4 minutes
- Varies by feature (playback, practice mode, tuning, etc.)

### Closing/Credits
- Warm, satisfying conclusion
- 5-15 seconds
- Example: Kevin MacLeod - "Scheherazade"

## Music organisation

Place music files in subdirectories by use:

```
music/
├── intro/
│   ├── [title-sequence-1].mp3
│   └── [title-sequence-2].mp3
├── tutorials/
│   ├── [calming-bg-1].mp3
│   └── [calming-bg-2].mp3
├── features/
│   ├── playback/
│   ├── practice/
│   ├── tuning/
│   └── metronome/
└── closing/
    ├── [credits-1].mp3
    └── [credits-2].mp3
```

## Working with audio in Manim videos

### Method 1: Render video, add audio separately
1. Render Manim animation to MP4
2. Use FFmpeg to combine with music:
   ```bash
   ffmpeg -i video.mp4 -i music.mp3 -c:v copy -c:a aac -shortest output.mp4
   ```
3. This is the **recommended method** for precise audio timing

### Method 2: Audio within Manim
Manim supports `add_sound()` for simple audio integration, but it's less precise. Use for
short effects only.

## Attribution format

For YouTube description, use this format:

```
Music credits:
- [Song title] by [Artist name]
  Licence: CC-BY / CC0
  Source: [Website]
  [Link to original]
```

Example:
```
Music credits:
- "Sunny" by Kevin MacLeod (Incompetech)
  Licence: CC-BY 4.0
  Source: https://incompetech.com/
  https://incompetech.com/music/tracks/18850-sunny.html
```

## Tips for creators

1. **Preview before committing** - Always listen to the full track before adding to repo
2. **Test YouTube upload** - Verify no copyright claims on test upload
3. **Vary the selection** - Don't use the same few tracks for every video
4. **Consider pacing** - Match music tempo to animation speed
5. **Leave silence** - 0.5-1 second silence at start/end for transitions
6. **Keep originals** - Store source files alongside MP3s for reference

## Tools for editing music

- **Audacity** (free, open-source) - Trim, mix, fade effects
- **ffmpeg-python** - Automate audio processing
- **SoX (Sound eXchange)** - Command-line audio editing

Example: Fade in/out with Audacity:
1. Import audio
2. Select region at start/end
3. Effect > Fade In / Fade Out
4. Export as MP3
