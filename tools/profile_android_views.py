"""Reproduce Android's Python engraving cost for one score, with and without the view cache.

Run from the repository root:

    python -m tools.profile_android_views path/to/large-score.ly --rounds 5
"""

from __future__ import annotations

import argparse
import cProfile
import io
import json
import pstats
import statistics
import time
from collections.abc import Callable
from pathlib import Path

from euterpes import mobile, mobile_score


def elapsed(function: Callable[[], str], rounds: int) -> tuple[float, int]:
    """Median elapsed time and output size for several calls."""
    times = []
    size = 0
    for _ in range(rounds):
        started = time.perf_counter()
        made = function()
        times.append(time.perf_counter() - started)
        size = len(made)
    return statistics.median(times), size


def main() -> None:
    """Profile the three Android score views."""
    parser = argparse.ArgumentParser()
    parser.add_argument("score", type=Path)
    parser.add_argument("--rounds", type=int, default=5)
    parser.add_argument("--profile", choices=("pages", "scroll", "follow"))
    args = parser.parse_args()

    text = args.score.read_text(encoding="utf-8")
    mobile.open_text(text, str(args.score.parent))
    print(f"score={args.score} bytes={len(text)}")
    profiled = False
    for view, line in (("pages", 0.0), ("scroll", 40.0), ("follow", 0.0)):
        mobile_score._engraving_cache.clear()

        def cold_call(view: str = view, line: float = line) -> str:
            return mobile.engrave(100.0, 400.0, 5.0, view=view, line=line)

        if args.profile == view:
            profiler = cProfile.Profile()
            profiler.enable()
            cold, size = elapsed(cold_call, 1)
            profiler.disable()
            profiled = True
        else:
            cold, size = elapsed(cold_call, 1)
        warm, _ = elapsed(cold_call, args.rounds)
        pages = len(json.loads(mobile.engrave(100.0, 400.0, 5.0, view=view, line=line))["pages"])
        print(
            f"{view:6} cold={cold:7.3f}s warm={warm:9.6f}s "
            f"speedup={cold / warm:8.0f}x json={size / 1_000_000:6.2f}MB pages={pages}"
        )
        if profiled and args.profile == view:
            out = io.StringIO()
            pstats.Stats(profiler, stream=out).sort_stats("cumulative").print_stats(30)
            print(out.getvalue())
            profiled = False


if __name__ == "__main__":
    main()
