"""Render classical music tracks for Euterpes videos.

This script synthesizes public-domain classical MIDI files into audio tracks
for video background music. All compositions are centuries old (public domain),
so no copyright concerns.

Usage:
    python render_classical_tracks.py

    Or to render specific pieces:
    python render_classical_tracks.py --pieces chopin_nocturne flight_of_bumblebee
"""

import argparse
import sys
from pathlib import Path

try:
    from synthesis import MidiSynthesizer, list_available_pieces
except ImportError:
    print("Error: synthesis.py not found. Make sure you're in the manim_videos/music directory.")
    sys.exit(1)


# Configuration for each piece: (input_midi_path, output_name, effects)
PIECES_CONFIG = {
    "chopin_nocturne": {
        "midi": "midi/chopin_nocturne_op9_2.mid",  # Download from IMSLP
        "pieces": [
            # Full piece for background
            {
                "name": "chopin_nocturne_full",
                "trim_end": None,
                "fade_in": 0.5,
                "fade_out": 2.0,
            },
            # 20-second intro for video opening
            {
                "name": "chopin_nocturne_intro_20s",
                "trim_end": 20,
                "fade_in": 0.5,
                "fade_out": 1.0,
            },
        ],
    },
    "beethoven_5": {
        "midi": "midi/beethoven_symphony5_excerpt.mid",
        "pieces": [
            {
                "name": "beethoven_5_full",
                "trim_end": None,
                "fade_in": 0.0,
                "fade_out": 2.0,
            },
            {
                "name": "beethoven_5_dramatic_30s",
                "trim_end": 30,
                "fade_in": 0.0,
                "fade_out": 1.5,
            },
        ],
    },
    "flight_of_bumblebee": {
        "midi": "midi/rimsky_korsakov_flight_bumblebee.mid",
        "pieces": [
            {
                "name": "bumblebee_full",
                "trim_end": None,
                "fade_in": 0.5,
                "fade_out": 1.0,
            },
            {
                "name": "bumblebee_playback_demo_15s",
                "trim_end": 15,
                "fade_in": 0.5,
                "fade_out": 1.0,
            },
        ],
    },
    "debussy_clair_de_lune": {
        "midi": "midi/debussy_clair_de_lune.mid",
        "pieces": [
            {
                "name": "debussy_clair_de_lune_full",
                "trim_end": None,
                "fade_in": 1.0,
                "fade_out": 2.0,
            },
            {
                "name": "debussy_clair_de_lune_tutorial_bg",
                "trim_end": 300,  # 5 minutes
                "fade_in": 0.5,
                "fade_out": 2.0,
            },
        ],
    },
    "bach_prelude_c_major": {
        "midi": "midi/bach_prelude_c_major_bwv846.mid",
        "pieces": [
            {
                "name": "bach_prelude_full",
                "trim_end": None,
                "fade_in": 0.5,
                "fade_out": 1.0,
            },
        ],
    },
    "mozarts_turkish_march": {
        "midi": "midi/mozart_turkish_march_k331.mid",
        "pieces": [
            {
                "name": "mozart_turkish_march_full",
                "trim_end": None,
                "fade_in": 0.5,
                "fade_out": 1.5,
            },
        ],
    },
    "rachmaninoff_prelude": {
        "midi": "midi/rachmaninoff_prelude_csharp_minor.mid",
        "pieces": [
            {
                "name": "rachmaninoff_prelude_full",
                "trim_end": None,
                "fade_in": 1.0,
                "fade_out": 2.0,
            },
        ],
    },
    "vivaldi_spring": {
        "midi": "midi/vivaldi_four_seasons_spring.mid",
        "pieces": [
            {
                "name": "vivaldi_spring_full",
                "trim_end": None,
                "fade_in": 0.5,
                "fade_out": 1.0,
            },
        ],
    },
}


def render_piece(
    synth: MidiSynthesizer,
    midi_file: str,
    output_name: str,
    output_dir: Path,
    trim_end: int | None = None,
    fade_in: float = 0.5,
    fade_out: float = 1.0,
) -> bool:
    """Render a single piece variant.

    Returns:
        True if successful, False otherwise.
    """
    output_file = output_dir / f"{output_name}.wav"
    midi_path = Path(midi_file)

    if not midi_path.exists():
        print(f"⚠️  MIDI file not found: {midi_file}")
        print(f"   Download from IMSLP and save to: {midi_path.absolute()}")
        return False

    try:
        print(f"🎵 Rendering {output_name}...", end=" ", flush=True)
        synth.render_with_effects(
            str(midi_path),
            str(output_file),
            fade_in=fade_in,
            fade_out=fade_out,
            trim_end=trim_end,
        )
        file_size_mb = output_file.stat().st_size / (1024 * 1024)
        print(f"✓ ({file_size_mb:.1f} MB)")
        return True
    except Exception as e:
        print(f"✗ Error: {e}")
        return False


def main():
    parser = argparse.ArgumentParser(
        description="Render classical music tracks for Euterpes videos from public-domain MIDI."
    )
    parser.add_argument(
        "--pieces",
        nargs="+",
        help="Specific pieces to render (default: all). Options: "
        + ", ".join(PIECES_CONFIG.keys()),
    )
    parser.add_argument(
        "--soundfont",
        help="Path to custom SoundFont file (.sf2 or .sf3)",
    )
    parser.add_argument(
        "--list",
        action="store_true",
        help="List available pieces and exit",
    )
    args = parser.parse_args()

    # List pieces if requested
    if args.list:
        print("Available classical pieces in Euterpes:")
        print()
        pieces = list_available_pieces()
        for key, info in pieces.items():
            print(f"  {key}")
            print(f"    {info['title']} by {info['composer']}")
            print(f"    Duration: {info['duration_seconds']}s | Character: {info['character']}")
            print(f"    Best for: {', '.join(info['use_cases'])}")
            print()
        return

    # Determine which pieces to render
    pieces_to_render = args.pieces or list(PIECES_CONFIG.keys())

    # Validate piece names
    invalid_pieces = [p for p in pieces_to_render if p not in PIECES_CONFIG]
    if invalid_pieces:
        print(f"❌ Unknown pieces: {', '.join(invalid_pieces)}")
        print(f"Available: {', '.join(PIECES_CONFIG.keys())}")
        sys.exit(1)

    # Initialize synthesizer
    print("Initializing FluidSynth synthesizer...")
    try:
        synth = MidiSynthesizer(soundfont=args.soundfont)
        print("✓ Synthesizer ready")
    except Exception as e:
        print(f"❌ Error initializing synthesizer: {e}")
        sys.exit(1)

    # Create output directory
    output_dir = Path(__file__).parent / "output"
    output_dir.mkdir(exist_ok=True)

    print(f"\nOutput directory: {output_dir.absolute()}\n")

    # Render pieces
    successful = 0
    failed = 0

    for piece_key in pieces_to_render:
        config = PIECES_CONFIG[piece_key]
        midi_file = config["midi"]

        print(f"📀 {piece_key}")
        for variant in config["pieces"]:
            if render_piece(
                synth,
                midi_file,
                variant["name"],
                output_dir,
                trim_end=variant.get("trim_end"),
                fade_in=variant.get("fade_in", 0.5),
                fade_out=variant.get("fade_out", 1.0),
            ):
                successful += 1
            else:
                failed += 1
        print()

    # Summary
    print(f"{'='*50}")
    print(f"Rendering complete: {successful} successful, {failed} failed")
    if failed == 0:
        print(f"✓ All tracks ready in: {output_dir.absolute()}")
    else:
        print(f"⚠️  Download missing MIDI files from IMSLP and try again")


if __name__ == "__main__":
    main()
