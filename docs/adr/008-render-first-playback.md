# ADR 8: Playback is rendered first, from a content-addressed cache

Status: **accepted** (2026-11-26, the user), on the desktop numbers below. The weak-laptop and phone numbers of
ROADMAP PL1 may amend the budgets and the soundfont lists, not the design.
Amends [ADR 5](005-one-clock.md); the sample clock stays the one clock.

## Context

Playing Prelude in C♯ at 140 % with the best soundfont lags and drops out mid-piece (the user's report). The
real-time design of ADR 5 (a tick every 1/60 s schedules notes, the audio thread synthesises them) needs
the synthesiser to keep up *at every instant*, on every machine, with every soundfont. Android already
chose render-first (ROADMAP C19) because its system synthesiser loads no soundfonts. Two engines would
mean two cursor-sync designs and two places to fix every timing bug.

## Decision

1. **Score playback is rendered to audio, then played.** One engine on every platform, also used by the
   WAV and MP3 export. Live sound (the on-screen keyboard, the tuner's tone, a practice note you play)
   keeps a small real-time voice.
2. **The clock does not change.** The cursor reads `AudioOutput.stream_time()` against the timeline, as
   before; only the audio source changes (a rendered buffer instead of scheduled voices). The 1/60 s tick
   stays for the cursor, the metronome and live notes; it no longer schedules score notes.
3. **Render ahead of the playhead, in a worker process** (not a thread: the GIL), starting at the cursor, so
   playing begins as soon as the first seconds exist. Rendering must run at least **2× faster than playback**
   (2.8× at 140 %) or the design fails its gate.
4. **A content-addressed cache decides what to render again.**
   - The score text is parsed to events per staff. The hash is taken over the *events*, never the text, so
     whitespace, comments, markup, titles and layout edits re-render nothing.
   - A staff's events are cut into chunks at bar lines (about 4 bars or 10 s). A chunk's key is the hash
     of: its events, **the sounding state entering it** (held notes, pedals), its instrument and soundfont
     id, its slice of the tempo map, the sample rate and the engine version.
   - A chunk is a file named by its key, under the user's cache folder; unchanged chunks are never
     rendered again. A change re-renders its own chunk, and later chunks only if their entering state
     changed. Ringing tails overlap into the next chunk and are summed when mixed.
   - The cache is bounded (default 500 MB, least recently used first) and streamed from disk, not held in
     memory. About 10.6 MB per minute per stereo stem at 44.1 kHz and 16 bits.
   - Version 1 caches per staff (simpler, less saving); chunks follow once version 1 is proven.
5. **Stems are mixed live.** Each staff and the metronome are separate stems, so mute, solo, volume and
   *hear my part* are instant. A change of tempo, instrument or soundfont re-renders from the cursor; the
   tempo is rendered, not time-stretched, so the quality does not change.
6. **The same store can keep a history of the score text** (snapshots by hash, with a time), for "restore an
   earlier version" across sessions. Optional, separate from rendering.

**Changed on 2026-11-30**, from measurements: a segment file holds 2 s, not 10 (the first sound
came after 1.2 to 2.5 s with 10 s segments, 0.6 to 1.4 s with 2 s), and is mono, as the engine is
(half the size).

## Measured on 2026-11-26 (ROADMAP PL1, desktop part)

This PC: i5-11300H, 4 cores / 8 threads, 16 GB. The existing `euterpes-cli render`, one process per piece
(wall time includes about 0.5 s of Python start-up), the library's golden pieces, no tempo change. "× real time" is
audio length divided by wall time.

| Piece (audio) | Built-in sound | Standard soundfont (GeneralUser GS, 32 MB) | Same, pinned to **one** core |
|---|---|---|---|
| Seikilos (21 s) | 0.5 s, 46× | 0.7 s, 29× | not run |
| Petzold minuet (15 s) | 0.5 s, 31× | 0.9 s, 17× | not run |
| Mozart menuet (98 s) | 1.0 s, 94× | 2.1 s, 46× | 2.2 s, 44× |
| Clair de lune (5.4 min) | 7.2 s, 45× | **25.8 s, 12.6×** | 17.8 s, 18× |
| Beethoven sonata (4.2 min) | 3.3 s, 77× | **26.2 s, 9.7×** | 17.0 s, 15× |

What it says: **the slowest case renders 9.7× faster than it plays.** Playing at 140 % needs 1.4×, at 400 % 4×,
so even a 2× margin at 400 % (8×) holds on this PC. A five-minute piece is fully rendered in 18 to 26 s, but the
first ten seconds of audio take about a second, and a replay costs nothing from the cache. Pinning to one core was
*not* slower, so **the renderer is single-threaded: rendering staves or chunks in parallel is a free speed-up.**

**Not measured:** the 216 MB "Best" soundfont (not installed here), 400 % itself, a weak laptop, any phone,
memory use, and the soundfont's load time at 216 MB. These are what PL1 still owes.

## The gate (spike PL1), by hardware tier

| Tier | Machine | Status |
|---|---|---|
| A | this PC (i5-11300H, 16 GB) | measured above |
| B | weak laptop: 2 cores, about 2 GHz, 4 to 8 GB | one-core pinning as a proxy (×2.5 safety until a real one is found) |
| C | mid-range phone | to measure on a real device (an emulator is not evidence) |
| D | low-end phone: 3 to 4 GB of RAM, slow cores | to measure on a real device |

**Budgets (accept the design if met on every tier):** the render runs at least **2× faster than playback** at any
tempo up to 200 %, and at 400 % may show "preparing" for at most 5 s; the first 10 s of audio exist within **1 s**
on tier A, 2.5 s on B and C, 4 s on D; peak memory with the chosen soundfont stays under 600 MB on A and B and
300 MB on C and D. **If a tier misses,** the fallback is not to drop the design: that tier is offered only the
smaller soundfonts (the phone's list in ROADMAP AN3), or the small compiled synthesiser behind the same port
(for example TinySoundFont, one C source for Windows, Linux and Android).

## Consequences

- One cursor-sync path, one export path, one place to fix timing and lag, on every platform.
- A staff per stem makes ROADMAP C16 (a sound per instrument, layered) natural, and practice's *hear my
  part* trivial.
- A held note falls silent while Practice's *wait for me* holds (accepted in C19); rendering is per segment
  between waits.
- The worst failure is *stale sound*: hearing the old music after an edit. Defences: the engine version and
  soundfont hash are in every key; a *Render everything again* command; a test that every audible edit
  changes a chunk key and no inaudible one does.
- ADR 5's "the audio thread only renders" is replaced by "the audio thread plays a buffer".
