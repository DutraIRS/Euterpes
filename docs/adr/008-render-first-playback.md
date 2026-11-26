# ADR 8: Playback is rendered first, from a content-addressed cache

Status: **proposed** (2026-11-26). Becomes *accepted* when spike S1 (ROADMAP) shows the numbers below.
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

## The gate (spike S1)

Measure, on the user's i5-11300H and on a real phone: render speed as a multiple of real time with the
Light, Standard and Best soundfonts, at 100, 140 and 400 %, for Prelude in C♯, Clair de lune and the
Beethoven sonata. **Accept** if every case is ≥ 2× (and the first 10 s of audio exist within 1 s). **Reject
or amend** if not: the fallback is the same design with a small compiled synthesiser (such as
TinySoundFont, one C source for Windows, Linux and Android) behind the same port. Record the numbers here.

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
