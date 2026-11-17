"""Classical music synthesis for Euterpes videos.

This module provides utilities to synthesize and edit classical music pieces
from MIDI files using open-source tools and libraries.

The goal is to create royalty-free versions of famous classical pieces
(Chopin, Beethoven, Bach, etc.) for video background music without
copyright concerns.

Usage:
    from synthesis import synthesize_midi, MidiSynthesizer
    
    synth = MidiSynthesizer(soundfont="path/to/soundfont.sf2")
    synth.render("chopin_impromptu.mid", "output.wav")
"""

import subprocess
import os
from pathlib import Path
from typing import Optional

# Common classical pieces as (title, composer, suggested_use)
CLASSICAL_PIECES = {
    "chopin_impromptu_op28": {
        "title": "Nocturne in E-flat major, Op. 9 No. 2",
        "composer": "Frédéric Chopin",
        "duration_seconds": 300,
        "use_cases": ["intro", "tutorials", "calm_sections"],
        "tempo_bpm": 50,
        "character": "Romantic, contemplative, elegant",
    },
    "beethoven_5": {
        "title": "Symphony No. 5 in C minor, Op. 67 (Excerpt)",
        "composer": "Ludwig van Beethoven",
        "duration_seconds": 180,
        "use_cases": ["dramatic_intro", "feature_showcase"],
        "tempo_bpm": 108,
        "character": "Dramatic, iconic, powerful",
    },
    "flight_of_bumblebee": {
        "title": "Flight of the Bumblebee",
        "composer": "Nikolai Rimsky-Korsakov",
        "duration_seconds": 120,
        "use_cases": ["fast_sequences", "playback_demo"],
        "tempo_bpm": 180,
        "character": "Virtuosic, rapid, energetic",
    },
    "debussy_clair_de_lune": {
        "title": "Clair de lune (Moonlight)",
        "composer": "Claude Debussy",
        "duration_seconds": 480,
        "use_cases": ["tutorials", "closing", "calm_sections"],
        "tempo_bpm": 76,
        "character": "Impressionistic, dreamy, peaceful",
    },
    "bach_prelude_c_major": {
        "title": "Prelude in C Major, BWV 846 (Well-Tempered Clavier)",
        "composer": "Johann Sebastian Bach",
        "duration_seconds": 180,
        "use_cases": ["tutorials", "educational_content"],
        "tempo_bpm": 60,
        "character": "Baroque, structured, meditative",
    },
    "mozarts_turkish_march": {
        "title": "Turkish March, K. 331 (3rd Movement)",
        "composer": "Wolfgang Amadeus Mozart",
        "duration_seconds": 300,
        "use_cases": ["feature_demo", "playback_showcase"],
        "tempo_bpm": 140,
        "character": "Classical, rhythmic, entertaining",
    },
    "rachmaninoff_prelude": {
        "title": "Prelude in C-sharp minor, Op. 3, No. 2",
        "composer": "Sergei Rachmaninoff",
        "duration_seconds": 480,
        "use_cases": ["dramatic_sections", "feature_showcase"],
        "tempo_bpm": 60,
        "character": "Romantic, dramatic, intense",
    },
    "vivaldi_four_seasons_spring": {
        "title": "The Four Seasons - Spring (1st Movement)",
        "composer": "Antonio Vivaldi",
        "duration_seconds": 300,
        "use_cases": ["opening", "energetic_sections"],
        "tempo_bpm": 140,
        "character": "Baroque, vivid, joyful",
    },
}


class MidiSynthesizer:
    """Synthesize MIDI files to audio using FluidSynth or MuseScore."""

    def __init__(
        self,
        soundfont: Optional[str] = None,
        sample_rate: int = 44100,
        bit_depth: int = 16,
    ):
        """Initialize synthesizer.

        Args:
            soundfont: Path to SoundFont file (.sf2). If None, use system default.
            sample_rate: Audio sample rate (44100 or 48000 recommended).
            bit_depth: Bit depth (16 or 24).
        """
        self.soundfont = soundfont or self._find_default_soundfont()
        self.sample_rate = sample_rate
        self.bit_depth = bit_depth
        self._check_fluidsynth()

    def _find_default_soundfont(self) -> str:
        """Find a default SoundFont on the system."""
        common_paths = [
            "/usr/share/sounds/sf2/FluidR3_GM.sf2",  # Linux
            "C:\\Program Files\\MuseScore 4\\sound\\MuseScore_General.sf3",  # Windows
            "/Library/Application Support/MuseScore/MuseScore 4/MuseScore_General.sf3",  # macOS
        ]
        for path in common_paths:
            if os.path.exists(path):
                return path
        raise FileNotFoundError(
            "No SoundFont found. Install FluidSynth or MuseScore to get a default SoundFont."
        )

    def _check_fluidsynth(self):
        """Check if FluidSynth is installed."""
        try:
            subprocess.run(["fluidsynth", "-v"], capture_output=True, check=True)
        except (subprocess.CalledProcessError, FileNotFoundError):
            raise RuntimeError(
                "FluidSynth not found. Install with: "
                "brew install fluidsynth (macOS) or apt install fluidsynth (Linux) "
                "or download from https://www.fluidsynth.org/"
            )

    def render(
        self,
        midi_file: str,
        output_file: str,
        tempo_multiplier: float = 1.0,
        reverb: bool = True,
    ) -> Path:
        """Render MIDI to audio file.

        Args:
            midi_file: Path to input MIDI file.
            output_file: Path to output audio file (.wav, .flac, .ogg).
            tempo_multiplier: Speed adjustment (1.0 = normal, 0.5 = half speed).
            reverb: Add reverb effect.

        Returns:
            Path to output file.
        """
        output_path = Path(output_file)
        output_path.parent.mkdir(parents=True, exist_ok=True)

        cmd = [
            "fluidsynth",
            "-i",  # Interactive mode (non-interactive with -n would need script)
            "-g",
            "0.5",  # Gain (0.5 = -6dB, prevents clipping)
            "-F",
            str(output_path),  # Output file
            "-T",
            "raw" if output_file.endswith(".wav") else "wav",  # Output type
            self.soundfont,
            midi_file,
        ]

        if not reverb:
            cmd.insert(1, "-C")  # Disable reverb
            cmd.insert(2, "off")

        result = subprocess.run(cmd, capture_output=True, text=True)
        if result.returncode != 0:
            raise RuntimeError(f"FluidSynth failed: {result.stderr}")

        return output_path

    def render_with_effects(
        self,
        midi_file: str,
        output_file: str,
        fade_in: float = 0.0,
        fade_out: float = 0.0,
        trim_end: Optional[float] = None,
    ) -> Path:
        """Render MIDI with audio effects (fade, trim).

        Args:
            midi_file: Path to input MIDI file.
            output_file: Path to output audio file.
            fade_in: Fade-in duration in seconds (0 = no fade).
            fade_out: Fade-out duration in seconds (0 = no fade).
            trim_end: Trim to this many seconds (None = keep full length).

        Returns:
            Path to output file.
        """
        # First, render the MIDI
        temp_wav = Path(output_file).with_stem(Path(output_file).stem + "_temp")
        self.render(midi_file, str(temp_wav))

        # Then apply effects with ffmpeg-python or pydub
        try:
            import pydub
            from pydub.utils import mediainfo

            audio = pydub.AudioSegment.from_wav(str(temp_wav))

            # Trim
            if trim_end:
                audio = audio[: int(trim_end * 1000)]

            # Fade in
            if fade_in > 0:
                audio = audio.fade_in(int(fade_in * 1000))

            # Fade out
            if fade_out > 0:
                audio = audio.fade_out(int(fade_out * 1000))

            # Export
            audio.export(output_file, format="wav", bitrate="192k")
            temp_wav.unlink()  # Clean up temp file
            return Path(output_file)

        except ImportError:
            raise ImportError(
                "pydub required for audio effects. Install with: pip install pydub"
            )


def get_classical_piece_info(piece_key: str) -> dict:
    """Get metadata about a classical piece.

    Args:
        piece_key: Key from CLASSICAL_PIECES dict.

    Returns:
        Dictionary with title, composer, duration, suggested uses, etc.
    """
    if piece_key not in CLASSICAL_PIECES:
        raise KeyError(f"Unknown piece: {piece_key}. Available: {list(CLASSICAL_PIECES.keys())}")
    return CLASSICAL_PIECES[piece_key]


def list_available_pieces() -> dict:
    """List all available classical pieces for synthesis.

    Returns:
        Dictionary of piece metadata.
    """
    return CLASSICAL_PIECES


if __name__ == "__main__":
    # Example usage
    print("Available classical pieces for synthesis:")
    for key, info in CLASSICAL_PIECES.items():
        print(f"\n{key}:")
        print(f"  Title: {info['title']}")
        print(f"  Composer: {info['composer']}")
        print(f"  Duration: {info['duration_seconds']}s")
        print(f"  Character: {info['character']}")
        print(f"  Best for: {', '.join(info['use_cases'])}")
