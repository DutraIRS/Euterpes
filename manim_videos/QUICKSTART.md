"""Quick start guide for Euterpes video content creation.

This guide walks through the entire workflow for creating videos with
synthesized classical music backgrounds and professional voiceovers.
"""

# QUICK START: Euterpes Manim Videos
# =================================

"""
Step 1: Set up the environment
==============================

Install dependencies:
  - Manim (for animations)
  - FluidSynth (for classical music synthesis)
  - FFmpeg (for video/audio processing)
  - Audacity (optional, for voiceover editing)

macOS:
  brew install manim fluidsynth ffmpeg audacity

Linux (Ubuntu/Debian):
  sudo apt install manim fluidsynth ffmpeg audacity

Windows:
  1. Install Python 3.9+ from python.org
  2. pip install manim
  3. Download FluidSynth from https://www.fluidsynth.org/
  4. Download FFmpeg from https://ffmpeg.org/
  5. Download Audacity from https://www.audacityteam.org/


Step 2: Get SoundFonts for music synthesis
===========================================

Classical music synthesis requires a SoundFont (instrument samples).

Option A (Recommended): Install MuseScore 4
  - Download from: https://musescore.com/download
  - Includes MuseScore_General.sf3 (65MB, excellent quality)
  - Windows path: C:\\Program Files\\MuseScore 4\\sound\\MuseScore_General.sf3
  - Linux path: ~/.config/MuseScore/MuseScore4/MuseScore_General.sf3

Option B: Use FluidR3 GM (smaller, 11MB)
  - Download: https://github.com/FluidSynth/fluidsynth/blob/master/sf2/FluidR3_GM.sf2
  - Place in: manim_videos/soundfonts/

Option C: Specialized piano sounds (Timbral Piano)
  - Download: https://freepats.zenvoid.org/Piano/Timbral-Piano/
  - Best for Chopin, Rachmaninoff pieces


Step 3: Get public-domain MIDI files
=====================================

Classical piece MIDI files are free to download from:

IMSLP (International Music Score Library Project):
  https://imslp.org/
  
  1. Search for composer name or piece title
  2. Look for MIDI files (usually at bottom of page)
  3. Download and save to: manim_videos/music/midi/
  4. Example: chopin_nocturne_op9_2.mid

Piano-midi.de and other sources:
  - http://www.piano-midi.de/
  - https://www.classicalmidi.co.uk/
  - https://freemidi.org/

Pieces to start with:
  - Chopin Nocturne Op. 9 No. 2 (easy, beautiful piano)
  - Flight of the Bumblebee (fun, recognizable)
  - Bach Prelude in C Major (educational, simple)


Step 4: Synthesize classical music
==================================

Option A: Use the render script
  cd manim_videos/music
  python render_classical_tracks.py --list    # See available pieces
  python render_classical_tracks.py           # Render all configured pieces

Option B: Synthesize individual piece
  python -c "
  from synthesis import MidiSynthesizer
  synth = MidiSynthesizer()  # Uses MuseScore or FluidR3 automatically
  synth.render('midi/chopin.mid', 'output/chopin.wav')
  "

Output tracks go to: manim_videos/music/output/


Step 5: Plan your video with storyboards
=========================================

Before coding animations:

1. Create a storyboard markdown file:
   manim_videos/storyboards/my_video.md

2. Use the template from manim_videos/storyboards/README.md

3. Describe each scene:
   - What appears on screen
   - Narration text (if any)
   - Music cues
   - Timing

4. Review and iterate before animation coding


Step 6: Record or find voiceovers
==================================

Option A: Find royalty-free voiceovers
  - Check services like Fiverr, Upwork for affordable rates
  - Or use text-to-speech (but less engaging)

Option B: Record yourself
  - Follow guide: manim_videos/voiceovers/README.md
  - You need: USB microphone, pop filter, quiet room
  - Use Audacity for recording and basic editing

Output voiceovers to: manim_videos/voiceovers/recordings/


Step 7: Code your animation
===========================

Create a new script in manim_videos/scripts/:

  manim_videos/scripts/my_intro_video.py

Template:
  from common import EuterpesManimScene, EUTERPES_PURPLE
  
  class MyIntroScene(EuterpesManimScene):
      def construct(self):
          # Add title
          title = self.add_title("Welcome to Euterpes")
          self.wait(2)
          
          # Add more content
          text = self.add_centered_text("Write, hear and practice music")
          self.wait(2)

For complex scenes, see examples in scripts/ or Manim documentation.


Step 8: Render your animation
=============================

Render the Manim scene:
  manim -pql scripts/my_intro_video.py MyIntroScene

Options:
  -p : Play video when done
  -q : Quality (l=720p, m=1080p, h=4K)
  -l : Low quality (fast rendering for testing)
  -s : Save last frame

Output: media/videos/[resolution]/MyIntroScene.mp4


Step 9: Mix audio and video
===========================

Combine video with music using FFmpeg:
  ffmpeg -i media/videos/1080p60/MyIntroScene.mp4 \
         -i music/output/chopin_intro.wav \
         -c:v copy -c:a aac -shortest \
         final_video.mp4

If you have voiceover:
  ffmpeg -i video.mp4 \
         -i voiceover.wav \
         -i music_background.wav \
         -filter_complex "[1:a]adelay=2000|2000[vo];[2:a]volume=0.3[music];[vo][music]amix=inputs=2" \
         -c:v copy -c:a aac \
         final_with_audio.mp4


Step 10: Upload to YouTube
==========================

1. Add proper attribution in description:
   
   Music:
   - "[Title]" by [Composer]
   - Synthesized from public-domain MIDI
   - SoundFont: MuseScore General / FluidR3 GM
   
   Voiceover: [Name/credit]
   
   Created with: Manim, FluidSynth, FFmpeg

2. Set captions/subtitles:
   - Use YouTube auto-caption (review and correct)
   - Upload transcript file

3. Use tags: music, education, tutorial, manim, classical

4. Link to Euterpes: https://github.com/DutraIRS/Euterpes


WORKFLOW SUMMARY
================

PLAN → STORYBOARD → MUSIC → VOICEOVER → ANIMATE → MIX → UPLOAD
  ↓         ↓         ↓         ↓         ↓       ↓      ↓
 1-2h      2-3h      0.5-1h    0.5-2h    1-3h    0.5h   0.5h


TIPS & TRICKS
=============

Music synthesis:
  - Chopin/Rachmaninoff → Use Timbral Piano SoundFont
  - Beethoven/Mozart → Use MuseScore General
  - Remix pieces: trim_end=20 for intro, fade_out=1.0 for smooth ending
  - Test on YouTube before final release (check for copyright claims)

Voiceover:
  - Speak 10-15% slower than normal conversation
  - Record multiple takes (1-2 of each section)
  - Add silence (0.5-1s) at start/end for editing

Animation:
  - Start simple (text, shapes) before complex scenes
  - Preview at low quality (manim -ql) for quick feedback
  - Use `self.wait()` to sync narration/music timing
  - Test rendering with actual audio timing before full render

Audio mixing:
  - Normalize all files to -3dB to prevent clipping
  - Music should be 30-50% volume when mixed with voiceover
  - Use fade-in/out (0.5-1s) for smooth transitions


TROUBLESHOOTING
===============

Problem: "FluidSynth not found"
Solution: Install via brew/apt/download from https://www.fluidsynth.org/

Problem: "No SoundFont found"
Solution: Install MuseScore 4 or download FluidR3_GM.sf2 manually

Problem: Manim renders too slowly
Solution: Use -ql flag for testing, increase resolution only for final render

Problem: Audio/video out of sync
Solution: Use FFmpeg with -shortest flag, verify frame rates match

Problem: YouTube claims copyright on classical piece
Solution: This shouldn't happen (compositions are public domain)
         But verify MIDI was transcribed by you or is public domain
         If needed, attribute and dispute the claim


RESOURCES
=========

Manim:
  - Docs: https://docs.manim.community/
  - Examples: https://github.com/3b1b/manim/tree/main/example_scenes
  - Community: https://www.reddit.com/r/manim/

Classical Music:
  - IMSLP: https://imslp.org/
  - FluidSynth: https://www.fluidsynth.org/
  - MIDI spec: https://en.wikipedia.org/wiki/MIDI

Audio/Video:
  - FFmpeg: https://ffmpeg.org/documentation.html
  - Audacity: https://www.audacityteam.org/

Euterpes:
  - GitHub: https://github.com/DutraIRS/Euterpes
  - Docs: https://github.com/DutraIRS/Euterpes/tree/main/docs
"""

# Example: Rendering a single Chopin piece
if __name__ == "__main__":
    from pathlib import Path
    
    # This is a manual example; use render_classical_tracks.py for automation
    example_code = """
    from synthesis import MidiSynthesizer
    
    # Initialize (automatically finds MuseScore or FluidR3)
    synth = MidiSynthesizer()
    
    # Render full piece
    synth.render(
        'midi/chopin_nocturne_op9_2.mid',
        'output/chopin_full.wav'
    )
    
    # Render 20-second intro for video
    synth.render_with_effects(
        'midi/chopin_nocturne_op9_2.mid',
        'output/chopin_intro_20s.wav',
        fade_in=0.5,
        fade_out=1.0,
        trim_end=20
    )
    
    print("Done! Tracks are in output/")
    """
    
    print("Example classical music synthesis:")
    print(example_code)
