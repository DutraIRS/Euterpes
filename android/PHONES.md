# What phones need (to discuss)

The first Android port is for tablets and copies the desktop: a rail at the left, a ribbon, the
LilyPond text beside the score, a bar of controls along the bottom. A phone is about 360 to 420 dp
wide in portrait and 700 to 900 dp in landscape, so most of that does not fit. These are the
changes to decide, each with a suggestion.

## The window

| Desktop and tablet | Phone, suggested |
|---|---|
| The rail at the left (six pages, Donate, Options) | A bottom navigation bar with five pages (Write, Practice, Tuner, Metronome, Library); Composition, Donate and Options in a "More" menu |
| The ribbon of four tabs with captioned groups | A slim top bar with the few tools used most (zoom, page, text); the rest in a sheet that slides up |
| New, Open, Save, Import, Record, Export at the ribbon's right | An overflow menu (⋮) |
| The bottom bar: play, stop, loop, tempo, metronome, constant speed, bar and time, sound | Play, stop and the bar and time; tempo, loop and the metronome in a small sheet opened from the bar |

## The Write page

- **The text beside the score** cannot fit: make it a separate view (a tab, or a sheet over the
  score), not a panel beside it.
- **The score on A4 sheets** is too small to read on a phone. Suggest **follow mode** by default
  (one line moving past a fixed cursor), with pages kept as a choice.
- **Editing** (when it comes): a palette as a bottom sheet; notes chosen by tap, moved by drag.

## The other pages

- **Library:** the tree and the details on one screen do not fit: the tree first, the details
  on their own screen after a tap.
- **Metronome:** fits in portrait as it is (the pendulum above, the controls below), the
  controls on two rows.
- **Tuner:** fits in portrait; the string buttons wrap onto two rows.
- **Practice** (when it comes): the on-screen piano needs landscape, or one scrollable octave.

## To decide

1. Portrait first (follow mode, sheets that slide up), or landscape only to begin with?
2. One app adapting to the width (the same code, the layout chosen by size class), or separate
   phone screens? Suggested: one app, two layouts, switched at 840 dp.
