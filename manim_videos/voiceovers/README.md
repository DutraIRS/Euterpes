# Voiceover recording guidelines

This directory is for scripts and guidance on recording voiceovers for Euterpes tutorial videos.

## Recording requirements

### Equipment
- **Microphone**: Any USB microphone (Condenser preferred for clarity)
  - Recommended: Audio-Technica AT2020USB+, Blue Yeti
  - Budget: Samson Q2U, Audio-Technica AT2005USB
- **Pop filter**: Essential to reduce plosives (p, b, t, d sounds)
- **Quiet room**: Minimise background noise, echo
- **Noise suppression software** (optional): Use Audacity's noise removal

### Audio settings
- **Sample rate**: 44100 Hz or 48000 Hz
- **Bit depth**: 16-bit minimum, 24-bit ideal
- **Format**: WAV (lossless) for editing, MP3 for final video
- **Mono or stereo**: Mono is fine for voiceovers

## Recording process

### Before recording
1. Test microphone levels (aim for peak around -6dB to -3dB)
2. Record a 10-second test clip to check room noise
3. Use Audacity's noise profile feature to identify background hum

### During recording
1. **Speak clearly** - Slight over-enunciation helps clarity
2. **Moderate pace** - Slower than normal conversation (120-140 words/minute)
3. **Warm up voice** - Read some practice text before recording
4. **Multiple takes** - Record each section 2-3 times
5. **Leave silence** - 1-2 seconds of silence at start/end for editing
6. **Avoid mouth sounds** - Sip water, avoid dry mouth clicks

### Recording checklist
- [ ] Microphone levels tested
- [ ] Room noise identified
- [ ] Multiple takes recorded
- [ ] Audio backed up
- [ ] Notes on best take marked (take 2, good; take 3, slightly fast, etc.)

## Post-processing

### Audacity workflow

1. **Import**: File > Import > Audio
2. **Noise reduction**:
   - Select 1-2 seconds of silence (room tone)
   - Effect > Noise Reduction > Get Noise Profile
   - Select all (Ctrl+A)
   - Effect > Noise Reduction > OK (default settings)
3. **Normalize**: Effect > Normalize (peak = -3dB)
4. **Fade in/out**: Select start/end, Effect > Fade In / Fade Out
5. **Equalization** (optional):
   - Effect > Equalization > Voice Enhancement (preset)
6. **Export**: File > Export > Export as MP3 (128 kbps, constant bitrate)

### Common issues

| Problem | Solution |
|---------|----------|
| Too quiet | Normalize to -3dB; check mic placement |
| Background hum | Noise reduction > Get profile from hum section |
| Plosives (p, b sounds) | Re-record or use EQ to reduce bass (< 100Hz) |
| Mouth clicks | Edit out or use noise reduction |
| Echo | Re-record in quieter room or add soft furnishings |

## Voiceover script format

Scripts should be:
- **Timed to animation**: Mark (0:05-0:12) for corresponding animation section
- **Natural phrasing**: Write as if speaking, not reading
- **Short sentences**: 10-20 words per line
- **Clear pronunciation guide**: For musical terms, e.g., "LilyPond [LILY-pond]"

Example script:
```
[0:00-0:05]
Welcome to Euterpes, a free and open source music score editor built around LilyPond.

[0:05-0:15]
In this tutorial, we'll write a simple melody, hear it played back, and explore 
the editor's key features.

[0:15-0:25]
Euterpes keeps your score source editable. Everything you see is based on 
the LilyPond text you write.
```

## Languages

### English (priority 1)
- Native/professional voiceover recommended
- American or British English acceptable
- Clear, friendly tone

### Other languages
- Translations from English script
- Native speaker for each language
- Review by community volunteer (if outsourced)

## Managing voiceovers

### Directory structure
```
voiceovers/
├── scripts/
│   ├── intro_en.txt
│   ├── tutorial_en.txt
│   ├── tutorial_de.txt
│   └── ...
├── recordings/
│   ├── intro_en_v1.wav
│   ├── intro_en_v2.wav
│   ├── intro_en_final.mp3
│   └── ...
└── SPEAKERS.md  # Credit speakers here
```

### Storage and sharing
- **In-repo**: Only final MP3 files
- **Backups**: Keep WAV originals on shared storage
- **Credits**: SPEAKERS.md lists all contributors with links

## Tips for creators

1. **Plan pacing** - Record with animation timing in mind (slight pauses between sections)
2. **Enthusiasm** - Educational content is better with energy and warmth
3. **Mistakes are OK** - Easier to re-record one sentence than the whole section
4. **Brand voice** - Consistent narrator across series builds familiarity
5. **A/B test** - If two takes feel different, ask community feedback on shorter clips

## Accessibility

Ensure videos have:
- **Captions/subtitles** - For hearing-impaired users
- **Transcript** - In video description or separate document
- **Audio descriptions** (optional) - For blind/low-vision users

Use YouTube's auto-caption feature as a starting point, then manually review and correct.

## Legal and attribution

- **Creative Commons BY voiceover license** (optional)
- **Speaker credits** in video description: "Voiceover by [Name]"
- **Compensation** (if applicable): Document in SPEAKERS.md
