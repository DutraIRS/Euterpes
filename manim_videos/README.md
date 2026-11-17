# Euterpes Manim Video Demonstrations

Animated video tutorials and guided demonstrations of Euterpes features using Manim (Mathematical Animation Engine) with royalty-free music and professional voiceovers.

## Folder Structure

```
manim_videos/
├── config.py                 # Manim global configuration
├── requirements.txt          # Python dependencies for video generation
├── README.md                 # This file
├── music/                    # Royalty-free background music (CC0 / CC-BY)
│   ├── README.md            # Music sources and licensing
│   ├── intro_theme.mp3      # Bright, welcoming intro music
│   ├── editing_flow.mp3     # Calm, focused editing background
│   └── playback_demo.mp3    # Musical accompaniment for playback demo
├── voiceovers/              # Optional: voiceover recordings
│   ├── README.md            # Recording guidelines and tools
│   └── [speaker]_[language]/
├── scripts/                 # Manim animation scripts
│   ├── __init__.py
│   ├── intro.py            # 60-90 sec introduction to Euterpes
│   ├── editing.py          # Text editing and live score preview
│   ├── playback.py         # Playback and metronome features
│   ├── tutorial.py         # Interactive tutorial system
│   ├── architecture.py     # Technical deep-dive for developers
│   └── common.py           # Shared utilities and scene templates
├── output/                 # Generated video files (gitignored)
│   ├── 480p/
│   ├── 720p/
│   └── 1080p/
├── storyboards/            # Visual planning documents
│   ├── intro_storyboard.md
│   ├── editing_storyboard.md
│   └── playback_storyboard.md
└── docs/
    ├── RENDERING.md        # How to render videos
    ├── MUSIC.md            # Royalty-free music sourcing guide
    └── CONTRIBUTION.md     # How to contribute videos
```

## Getting Started

### 1. Install Dependencies

```bash
# Install Manim and LaTeX (required for rendering)
pip install -r requirements.txt

# On Windows, you may also need:
# - FFmpeg: https://ffmpeg.org/download.html
# - LaTeX: https://miktex.org/download
```

### 2. Configure Your System

Edit `config.py` to set:
- Video quality (480p, 720p, 1080p)
- Frame rate
- Output paths
- Language/voiceover preferences

### 3. Add Royalty-Free Music

Place CC0 or CC-BY licensed music files in `music/` folder:
- Recommended sources:
  - [Freepd.com](https://www.freepd.com/)
  - [YouTube Audio Library](https://www.youtube.com/audiolibrary)
  - [Incompetech](https://incompetech.com/)
  - [Open Music Archive](https://www.openmusicarchive.org/)
  - [ccMixter](http://ccmixter.org/)

### 4. Create a Video Script

```python
from manim import *
from scripts.common import EuterpesManimScene

class MyDemo(EuterpesManimScene):
    def construct(self):
        # Create your animation here
        pass
```

### 5. Render

```bash
manim -pql scripts/my_script.py MyDemo
```

## Video Ideas (Priority Order)

### High Priority (Core Features)
1. **Intro** (90s) - What is Euterpes, why text-first?
2. **Getting Started** (2-3 min) - Download, install, run
3. **Editing Basics** (3-4 min) - Text editing, live preview synchronization
4. **Playback & Timing** (2-3 min) - Play, pause, metronome, tempo

### Medium Priority (Workflow)
5. **Score Text Format** (5 min) - Supported LilyPond syntax with examples
6. **Tutorial Mode** (3-4 min) - Interactive adventure system
7. **Tips & Tricks** (3-4 min) - Keyboard shortcuts, common workflows

### Lower Priority (Advanced)
8. **Architecture Deep-Dive** (8-10 min) - For developers
9. **Contributing** (5 min) - How to contribute to the project
10. **Community & Roadmap** (3 min) - What's coming next

## Music and Voiceover Guidelines

### Music Selection
- Keep background music at -20dB to -25dB to avoid drowning dialogue
- Use uplifting, energetic music for feature introductions
- Use calm, focused music during detailed explanations
- Fade music at section transitions

### Voiceover Best Practices
- Record at 48kHz, 24-bit
- Use clear, natural-sounding English (or translated equivalent)
- Pace: ~150 words/minute for tech tutorials
- Leave 0.5s silence at start and end for audio processing
- Normalize to -3dB peak

### Attribution
- Always include music artist/license in video description
- Link to sources in video credits (final 10s)
- Example format:
  ```
  Music: "[Song Name]" by [Artist]
  License: CC-BY / CC0 / [License]
  Source: [URL]
  ```

## Rendering Videos

### Quick Render (Preview)
```bash
manim -pql scripts/intro.py IntroScene
```

### Production Render (1080p, 60fps)
```bash
manim -pqh scripts/intro.py IntroScene
```

### Batch Render All Videos
```bash
python scripts/render_all.py
```

## Video Platform Guidelines

### YouTube
- **Thumbnail**: 1280×720px, include Euterpes icon and bold text
- **Title format**: "Euterpes - [Feature]: [Brief description]"
- **Description**: Link to docs, GitHub, donation page
- **Tags**: euterpes, lilypond, music-notation, music-editor
- **Playlist**: "Euterpes Tutorial Series"

### PeerTube (Decentralized Alternative)
- Same as YouTube but uploaded to compatible instances

## Tools & Resources

- **Manim**: Mathematical animation engine (Python-based)
- **FFmpeg**: Video composition and encoding
- **Audacity**: Audio editing and mixing
- **OBS Studio**: Screen recording (for live walkthroughs)

## Contributing Videos

1. Create a new branch: `git checkout -b video/feature-name`
2. Add your script to `scripts/`
3. Add royalty-free music to `music/`
4. Create a storyboard in `storyboards/`
5. Submit a pull request with:
   - Video file (or instructions to render)
   - Music attribution
   - Suggested YouTube/description text

## License

All video content and scripts are under the same license as Euterpes (Unlicense - public domain). Music must be royalty-free and properly attributed.

## Questions?

- Create an issue on GitHub
- Discuss in community forums
- Email: [contact info]

---

**Last updated**: 2026-11-17
