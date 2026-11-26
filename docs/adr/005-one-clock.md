# ADR 5: One clock

Status: accepted (2026-11-16). **Amended by [ADR 8](008-render-first-playback.md) (proposed, 2026-11-26):**
the sample clock stays the one clock; the scheduling tick and "the audio thread only renders" give way to
a rendered buffer for score playback.

## Context

The synthesiser, the metronome and the cursor must never drift apart. Wall-clock timers,
thread scheduling and GUI paint events each introduce their own error.

## Decision

The sample clock of the audio stream is the one clock. `AudioOutput.stream_time()` counts
delivered samples over the sample rate; the synthesiser, the metronome and the cursor read
it. A tick on the GUI thread, sixty times a second, schedules every note that starts within
the next 100 ms, each stamped with its exact start sample. The audio thread only renders.

## Consequences

- Playback is exact to the sample although the tick is not.
- The transport (`core/transport.py`) takes the clock as an argument, so tests drive it with
  a fake clock and check every event time.
- When no audio stream is open (silent operation), a plain monotonic clock stands in behind
  the same port.
