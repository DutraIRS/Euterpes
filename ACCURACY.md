# Accuracy of the import of printed music, release by release

This page is written by `tools/accuracy/release_record.py` from the records in
`tools/accuracy/releases/`. Do not edit it by hand.

Each release reads the whole benchmark with its own program and publishes what it got, so that
no release reads worse than the one before without everyone seeing it. The benchmark is one
train set, which the work looks at, and one test set, which nobody looks at: no piece of it is
opened, listed or used to choose between two versions, for the reader or for the engraver, and
only its totals are told. Each set has scans of real printed pages, synthetic pieces composed
at random, and PDFs of the Mutopia Project. A synthetic piece and a PDF are read two ways: as a
scan (a picture of each page) and from the PDF's own signs.

A cell is the share in per cent of what the pages print that was read right, rounded down, so
100 means every one. `+3` after it: three more were read that are not on the page. `-`: the
column prints none. Cells under 95 are in bold. The number after a column's name is how many
pieces were scored, of how many where some could not be.

## 1.4.2

Read with the program of commit `808c29d2`, published 2026-12-27.

| | Train scans (9) | Train synthetic, as scans (142) | Train PDF, as scans (196) | Train synthetic, own signs (142) | Train PDF, own signs (196) |
|---|---|---|---|---|---|
| Pitch | 99.0 | 98.7 | 97.4 | 99.9 | 99.8 |
| Length | 97.7 | 97.4 | 95.2 | 99.9 | 99.0 |
| Place in the bar | 97.4 | 96.9 | **93.1** | 99.9 | 98.9 |
| Precision | 96.6 | 97.1 | **94.8** | 99.9 | 99.1 |
| Rests | 100 +1 | 97.2 +41 | 96.1 +476 | 99.9 +1 | 99.6 +33 |
| Beams | 95.8 +21 | 97.2 +193 | 96.0 +701 | 99.9 +3 | 99.4 +77 |
| Tuplets | **84.0** +10 | 95.3 +52 | **76.3** +20 | 99.7 | **84.5** +2 |
| Ties | 100 +9 | 97.3 +46 | **94.3** +172 | 99.4 | 99.3 +8 |
| Slurs | **94.1** +5 | 95.6 +49 | 96.2 +282 | 100 +2 | 99.8 +6 |
| Articulations | 96.1 +33 | **93.7** +113 | **94.1** +446 | 100 | 99.7 +205 |
| Fingerings | **77.8** +18 | 98.1 +37 | **69.5** +142 | 100 | 97.9 +17 |
| Pedal | - | 98.9 +2 | **83.8** +35 | 100 | 96.7 +1 |
| Dynamics | 97.2 +2 | 96.7 +12 | 96.1 +47 | 99.5 +1 | 96.7 +4 |
| Hairpins | **91.5** | 97.1 +3 | **91.0** +8 | 100 | **94.2** +2 |
| Words | **92.7** +6 | 95.6 +16 | **81.9** +161 | 99.8 +1 | 98.8 +209 |
| Lyrics | - | 98.5 +42 | 96.3 +1129 | 99.9 +1 | 97.0 +880 |
| Bar lines | **89.6** +3 | 98.1 +9 | 97.0 +12 | 100 | 100 +4 |
| Endings | 100 | 100 | 100 | 100 | 100 |
| Clefs | **45.1** +4 | 98.8 +5 | **94.0** +21 | 100 | 99.7 +3 |
| Keys | **70.5** | 99.4 +4 | **90.3** +3 | 100 | 100 +2 |
| Time signatures | **94.7** | 99.4 +3 | **93.1** +22 | 100 | 99.6 +1 |
| Octave signs | 100 +1 | 100 | **93.1** | 100 | 100 |
| Grace notes | 100 +1 | 97.9 +16 | 98.1 +111 | 99.7 | 99.6 +2 |
| Metronome marks | 100 | 96.6 | **63.6** +1 | 100 | 100 +2 |
| Pieces right to the note | 2 | 71 | 95 | 133 | 163 |
| Pieces losing over a tenth | 1 | 13 | 21 | 0 | 2 |
| Pieces the reader failed on | 0 | 0 | 0 | 0 | 0 |
| Answer files not understood | 0 | 0 | 0 | 0 | 0 |
| Pages read only in part | 0 | 1 | 15 | 0 | 0 |
| Measured | 2026-12-26 23:11 | 2026-12-26 23:47 | 2026-12-27 14:43 | 2026-12-26 21:14 | 2026-12-26 21:27 |
| Commit | 808c29d2 | 808c29d2 | 808c29d2 | 808c29d2 | 808c29d2 |

| | Test scans (8) | Test synthetic, as scans (20) | Test PDF, as scans (68 of 71) | Test synthetic, own signs (20) | Test PDF, own signs (68 of 71) |
|---|---|---|---|---|---|
| Pitch | 99.7 | 98.4 | 95.4 | 99.9 | 96.7 |
| Length | 99.5 | 97.5 | **94.1** | 99.7 | **94.5** |
| Place in the bar | 99.3 | 97.3 | **93.1** | 99.6 | **93.6** |
| Precision | 99.4 | 97.6 | **94.3** | 99.7 | **94.7** |
| Rests | 99.6 +2 | 97.6 +14 | 97.0 +159 | 100 +1 | 99.3 +21 |
| Beams | 99.0 +6 | 97.2 +50 | 97.8 +160 | 100 | 98.9 +29 |
| Tuplets | - | **91.8** +11 | 96.9 | 98.4 | 95.9 +1 |
| Ties | 100 +4 | **92.3** +14 | **89.7** +81 | 98.2 +1 | **94.5** +7 |
| Slurs | 99.3 +14 | 96.9 +14 | 95.1 +183 | 100 +1 | 98.6 +25 |
| Articulations | **92.7** +32 | **92.8** +22 | **94.2** +86 | 100 | 98.8 +3 |
| Fingerings | **77.3** +14 | 96.8 +17 | 95.9 +42 | 100 | 99.1 +41 |
| Pedal | - | 97.2 +1 | **89.8** +201 | 100 | 100 +147 |
| Dynamics | 100 +1 | 95.4 +3 | 97.0 +25 | 100 | 97.4 +10 |
| Hairpins | **90.0** | **94.4** +2 | **86.8** +7 | 100 | **91.8** +11 |
| Words | **66.6** +9 | **94.3** +2 | **90.3** +98 | 100 | 96.3 +408 |
| Lyrics | - | 99.5 +6 | **89.3** +171 | 100 | **82.6** +57 |
| Bar lines | **85.7** +3 | 100 +2 | **89.4** +28 | 100 +2 | 98.7 +7 |
| Endings | - | 100 | 100 | 100 | 100 |
| Clefs | **78.0** +1 | 100 | **87.4** +14 | 100 | 98.2 +1 |
| Keys | **78.5** | 100 | **79.0** +8 | 100 | 97.2 +3 |
| Time signatures | **92.8** | 100 | 97.2 +18 | 100 | 99.0 +2 |
| Octave signs | 100 | 100 | **50.0** | 100 | 100 |
| Grace notes | - | 96.0 +2 | **89.9** +31 | **94.6** | **92.2** +54 |
| Metronome marks | - | **85.7** | **75.0** | 100 | 100 |
| Pieces right to the note | 2 | 2 | 28 | 14 | 44 |
| Pieces losing over a tenth | 0 | 2 | 10 | 0 | 7 |
| Pieces the reader failed on | 0 | 0 | 0 | 0 | 0 |
| Answer files not understood | 0 | 0 | 3 | 0 | 3 |
| Pages read only in part | 1 | 0 | 7 | 0 | 0 |
| Measured | 2026-12-26 21:40 | 2026-12-26 21:57 | 2026-12-26 23:08 | 2026-12-26 21:28 | 2026-12-26 21:32 |
| Commit | 808c29d2 | 808c29d2 | 808c29d2 | 808c29d2 | 808c29d2 |

232 cells: 57 at 100, 63 under 95

## Every release: notes read in their place

| Release | Train scans | Train synthetic, as scans | Train PDF, as scans | Train synthetic, own signs | Train PDF, own signs | Test scans | Test synthetic, as scans | Test PDF, as scans | Test synthetic, own signs | Test PDF, own signs |
|---|---|---|---|---|---|---|---|---|---|---|
| 1.4.2 | 97.4 | 96.9 | 93.1 | 99.9 | 98.9 | 99.3 | 97.3 | 93.1 | 99.6 | 93.6 |
