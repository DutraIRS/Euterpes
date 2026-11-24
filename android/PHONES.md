# Phones

The first Android port is for tablets and copies the desktop: a rail at the left, a ribbon, the
LilyPond text beside the score, a bar of controls along the bottom. A phone is about 360 to 420 dp
wide in portrait and 700 to 900 dp in landscape, so most of that does not fit.

## Decided (23 November 2026)

1. **Portrait first.** A phone on its side gets the same phone layout for now.
2. **One app, two layouts.** The same code and pages; the window takes the phone's layout when
   the screen is narrower than 600 dp or lower than 480 dp (`COMPACT_WIDTH`, `COMPACT_HEIGHT`
   in `Phone.kt`), and switches at once when a tablet turns or a phone unfolds.

## Done

| Desktop and tablet | Phone |
|---|---|
| The rail at the left (six pages, Donate, Options) | Write, Practice, Composition, Library and Options (≡) along the bottom; the Tuner and the Metronome from the bar of controls; Donate on the Options page |
| The ribbon of four tabs with captioned groups | The tabs along the foot of Write; a tab opens its groups in a panel over them, the score still in sight above, so a note can be tapped and then a symbol |
| New, Open, Save, Import, Record, Export at the ribbon's right | ⋮ in the top bar on Write |
| Undo and Redo in the ribbon's top row | In the top bar, with the text's button |
| The text beside the score | The text in place of the score, by the top bar's button or the View tab |
| The score on A4 sheets | The score engraved on paper 100 mm wide with narrow margins: the staff, at the same size in millimetres, is twice as large on the screen, and the music reflows |
| The bottom bar: play, stop, loop, tempo, metronome, constant speed, bar and time, microphone, sound | Play, stop, the bar and time, the Tuner, the Metronome (its rod swinging while it ticks), the tempo with a menu holding the metronome's switch, the microphone, sound |
| Library: the tree and the details side by side | The details under the tree once a piece is chosen |
| Metronome and Tuner: controls on one row | The controls wrap onto two rows |

## Still to decide

- **Follow mode** (one line moving past a fixed cursor) as a phone's default, once Scroll and
  Follow come to Android; the narrow paper serves until then.
- **Landscape on a phone:** a layout of its own (the rail back, the palette at the side), or
  the portrait layout as now.
- **Practice:** the on-screen piano needs landscape, or one scrollable octave.
- **Dragging notes**, when it comes: a long press to pick a note up, so a drag still scrolls.
