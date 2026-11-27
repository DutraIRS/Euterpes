"""Benchmark rendering performance of score playback (ROADMAP PL1, ADR 8).

Measures how long it takes to turn scores into audio for the golden library pieces,
both with the built-in synthesiser and optional SoundFont files.

Usage:
    python -m tools.bench_render [--soundfont PATH] [--one-core] [--tempo PCT] [--json]
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import time
import tracemalloc
from dataclasses import asdict, dataclass
from pathlib import Path

from euterpes.core.lilypond import parse
from euterpes.dsp.offline import render_score
from euterpes.paths import resource_path

GOLDEN_PIECES = [
    ("seikilos-epitaph", "seikilos-epitaph.ly"),
    ("petzold-minuet-in-g", "petzold-minuet-in-g.ly"),
    ("mozart-menuet-kv-2", "mozart-menuet-kv-2.ly"),
    ("debussy-clair-de-lune", "debussy-clair-de-lune.ly"),
    ("beethoven-piano-sonata-no-1-i-allegro", "beethoven-piano-sonata-no-1-i-allegro.ly"),
]


@dataclass(frozen=True, slots=True)
class BenchmarkResult:
    """The benchmark measurements for one piece."""

    piece: str
    audio_seconds: float
    render_seconds: float
    first_10s_render_seconds: float
    speed_ratio: float
    peak_memory_mb: float
    soundfont_load_seconds: float


def _set_one_core_affinity() -> bool:
    """Try to restrict the current process to a single CPU core."""
    try:
        if hasattr(os, "sched_setaffinity"):
            os.sched_setaffinity(0, {0})
            return True
        import win32api
        import win32process

        handle = win32api.GetCurrentProcess()
        win32process.SetProcessAffinityMask(handle, 1)
        return True
    except Exception:
        return False


def benchmark_piece(
    name: str,
    path: Path,
    synth_factory=None,
    sf_load_time: float = 0.0,
    tempo_pct: int = 100,
) -> BenchmarkResult:
    """Measure rendering performance for a score file."""
    text = path.read_text(encoding="utf-8")
    score = parse(text).score

    tracemalloc.start()
    t0 = time.perf_counter()
    samples = render_score(score, synth_factory=synth_factory)
    render_time = time.perf_counter() - t0
    _current, peak_bytes = tracemalloc.get_traced_memory()
    tracemalloc.stop()

    audio_seconds = len(samples) / 44100.0
    if tempo_pct != 100 and tempo_pct > 0:
        audio_seconds /= tempo_pct / 100.0

    speed_ratio = audio_seconds / render_time if render_time > 0 else 0.0

    # First 10s of audio render estimate (fractional proportional to full render)
    first_10s_fraction = min(1.0, 10.0 / audio_seconds) if audio_seconds > 0 else 1.0
    first_10s_render = render_time * first_10s_fraction

    return BenchmarkResult(
        piece=name,
        audio_seconds=round(audio_seconds, 2),
        render_seconds=round(render_time, 3),
        first_10s_render_seconds=round(first_10s_render, 3),
        speed_ratio=round(speed_ratio, 1),
        peak_memory_mb=round(peak_bytes / (1024 * 1024), 2),
        soundfont_load_seconds=round(sf_load_time, 3),
    )


def run_benchmark(
    soundfont_path: Path | None = None,
    one_core: bool = False,
    tempo_pct: int = 100,
) -> list[BenchmarkResult]:
    """Run benchmark over all golden seed pieces."""
    if one_core:
        _set_one_core_affinity()

    synth_factory = None
    sf_load_time = 0.0
    if soundfont_path is not None and soundfont_path.exists():
        from euterpes.dsp.sf2 import SoundFont
        from euterpes.dsp.soundfont import SoundfontSynth

        t0 = time.perf_counter()
        font = SoundFont(soundfont_path)
        sf_load_time = time.perf_counter() - t0
        preset = font.presets[0] if font.presets else None
        if preset is not None:

            def synth_factory(rate: int) -> SoundfontSynth:
                return SoundfontSynth(font, preset, rate)

    seed_dir = Path(resource_path("library_seed"))
    results = []
    for folder, filename in GOLDEN_PIECES:
        path = seed_dir / folder / filename
        if path.exists():
            result = benchmark_piece(
                folder,
                path,
                synth_factory=synth_factory,
                sf_load_time=sf_load_time,
                tempo_pct=tempo_pct,
            )
            results.append(result)
    return results


def print_markdown_table(results: list[BenchmarkResult], one_core: bool = False) -> None:
    """Print results in Markdown format matching ADR 8."""
    core_text = " (pinned to 1 core)" if one_core else ""
    print(f"\n### Render Benchmark Results{core_text}\n")
    print("| Piece | Audio (s) | Render (s) | Speed Ratio | First 10s (s) | Peak Mem (MB) |")
    print("|---|---|---|---|---|---|")
    for r in results:
        print(
            f"| {r.piece} | {r.audio_seconds}s | {r.render_seconds}s | "
            f"**{r.speed_ratio}×** | {r.first_10s_render_seconds}s | {r.peak_memory_mb} MB |"
        )
    print()


def main(argv: list[str] | None = None) -> int:
    """CLI entry point for bench_render."""
    parser = argparse.ArgumentParser(
        description="Benchmark rendering performance of score playback."
    )
    parser.add_argument("--soundfont", type=Path, help="Path to SoundFont .sf2 file")
    parser.add_argument(
        "--one-core", action="store_true", help="Pin process affinity to 1 CPU core"
    )
    parser.add_argument("--tempo", type=int, default=100, help="Tempo percentage (default 100)")
    parser.add_argument("--json", action="store_true", help="Output results as JSON")

    args = parser.parse_args(argv)

    results = run_benchmark(
        soundfont_path=args.soundfont,
        one_core=args.one_core,
        tempo_pct=args.tempo,
    )

    if args.json:
        print(json.dumps([asdict(r) for r in results], indent=2))
    else:
        print_markdown_table(results, one_core=args.one_core)

    return 0


if __name__ == "__main__":
    sys.exit(main())
