# Playback and metronome

Euterpes converts supported score events into timed notes for playback. Written musical positions use exact rational values internally; conversion to seconds occurs at the audio boundary. The transport supports basic playback controls and timing, while the metronome provides click schedules and tempo tools.

## Playback

Connect an audio output device before starting playback. The application schedules synthesised notes against the audio stream clock so the audible output and score cursor share a timing reference. Available instrument sounds are synthesised; this is not a sampled orchestral library.

The current implementation has limits inherited from the score parser and playback model. Unsupported score syntax, articulations, dynamics or instrument details may not sound as expected. Use the source score and LilyPond output as the authoritative notation where the live representation differs.

## Metronome

The metronome can produce clicks from score timing or run independently at a chosen tempo. The timing engine handles metre-aware beats, grouped beats, pickups and count-in schedules. The controls exposed by the current application may be narrower than the core timing capabilities.

## Practice

Choose the staves that are your part, pick your input (the on-screen keyboard, a MIDI
keyboard or the microphone) and press Start practising. In **Wait for me** the music holds
at each note until you play it; in **Keep tempo** it runs on and each note is judged on
time, early, late, wrong or missed, with the verdicts drawn on the score and summed up at
the end.

**Input delay.** Every note you play reaches the program a few milliseconds late; the
delay differs between inputs. Press the metronome button beside the input list, tap any
note in time with the clicks, and the median distance between click and tap is measured
and set as the input delay, so timing judgements are fair. The delay can also be set by
hand in Options.

## Not yet a practice platform

MIDI input assessment, microphone pitch tracking and an accompaniment that waits for a performer are planned capabilities. They should not be assumed available in the current application. Follow [ROADMAP.md](https://github.com/DutraIRS/Euterpes/blob/main/ROADMAP.md) for project direction and the release notes for implemented changes.
