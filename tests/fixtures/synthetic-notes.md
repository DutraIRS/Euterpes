# Synthetic test pieces: what the reader and the engraver get wrong

74 small LilyPond 2.26 files, each testing one construct (6 are "dense" pieces of 15-16 bars), made 2026-12-21.
Sources and LilyPond's own PDFs: `scratch/benchmark/train/synthetic/syn-NAME/syn-NAME.ly` and `syn-NAME-a4.pdf`.
The list of names: `tools/accuracy/benchmark.json` (`train`, `synthetic`, the names that begin with `syn-`).

How each tool was run (state of the repository that day, with the other sessions' uncommitted work):

- Reader: `omr_accuracy.py --set train --kind synthetic --misses`, one file at a time (a file whose
  truth does not parse stops the whole run). The reader took the PDFs' own signs (0.0-0.1 s a piece), no picture reading.
- Engraver: `euterpes.cli check` and `euterpes.cli export`; 27 of the pairs were looked at as pictures
  (LilyPond above, Euterpes below). "viewed" below means that; "not viewed" means check was clean and the
  export was written but no picture was compared.
- `check` said "no problems" for every file except `arpeggio`, `dense-guitar`, `fingerings-left-right`. So
  every silent drop below is invisible to `check`.

## Biggest general causes, first

1. **Euterpes sets notes too far apart.** Every viewed piece has fewer bars on a system than LilyPond (nocturne 2 a system,
   LilyPond 3-4; violin 3-4 against 4-6; guitar 4-5 against 5), so pieces run onto more systems and pages. Not in `check`.
2. **The reader loses what a bar needs to be right: accidentals and octave shifts carried over a tie, a bar line or a
   line break.** `acc-tie-across-bars`, `ottava-across-break`, `hairpin-across-break`.
3. **Tuplets and tremolos without a visible bracket are read as plain notes** (`tuplet-duplet-68`, the triplet
   with slurs in `dense-violin`, `scale-durations`, `tremolo-repeat`): lengths are wrong, 9 to 62 % right.
4. **The engraver drops a whole kind of thing without a message:** `\chords` / `ChordNames` (2 files), `\hide Rest`
   (rests stay), the arrows of `\arpeggioArrowUp/Down` (only a warning), `\upprall`, `\downmordent`; and
   it stops reading a bar at a string number after a fingering (`-3\5(`).
5. **Cross-staff beams:** the engraver draws the beam in the wrong staff with the stems unattached; the reader
   puts the notes in the wrong staff (11 notes, 73 % right, 18 % in place).
6. **Marks the reader never reads:** `\arpeggio`, `\glissando`, `ff`, `sfz`, fingering 4, `-!`, `\longfermata`, `\turn`
   and the other ornaments (they are mixed up), `\sostenutoOn` (read as words), chord names (read as words), `\mark "Fine"`.
7. **Line ends in the engraver:** a clef change before a line break is not drawn at the line end; an ottava line
   across a break gets a hook; the last system is not stretched to the full width as LilyPond does; hairpins that cross
   a break leave a stub.
8. **Dynamics under a staff with lyrics collide with the words** (`dense-vocal`).
9. **Volta brackets are not raised over high notes** (`repeats-volta`): the "1." and "2." sit on the whole note.
10. **A page with only a few glyphs is judged "not music"** by the reader (`page-break`, 2 pages of 2 bars), and the
    fallback engine then crashes (`KeyError: 'Key'` in homr `relieur.py`).

## The table

Reader column: pitch+length right (of notes), then marks missed (`-`) or invented (`+`) as `--misses` prints them.
Fault ids are from `tests/fixtures/defects/INDEX.md`; "new" means no id there matches.

### Engraver drops or misdraws

| file | construct | reader result | engraver result | suspected cause | known fault |
|---|---|---|---|---|---|
| chord-names | `\new ChordNames` + `\chordmode` | 100/100 %; invents words "Am" | check clean; viewed: no chord names at all | ChordNames context not read or not drawn, no message | new |
| dense-vocal | chord names + lyrics + dynamics, 3/4 | 100/100 %; invents words "Em" x2 | check clean; viewed: no chord names; `mf`, `f`, `p` printed on top of lyric words ("Sing", "hill", "clear"); 3 systems of 5 bars | chord names dropped; dynamics and lyrics share one height | new |
| voices-hidden-rest | `\once \hide Rest r4`, `\hide Rest r2` | 100/100 % | check clean; viewed: both rests are drawn | `\hide Rest` ignored | F019 is near (rest overrides ignored) |
| arpeggio | `\arpeggio`, `\arpeggioArrowUp/Down` | notes 100 %; arpeggio signs missed x4 | check warns "Unknown command \arpeggioArrowUp/Down"; viewed: wavy line drawn, no arrows | arrow commands unknown | new |
| dense-guitar | left-hand fingerings with string numbers `-3\5(`, treble_8, arpeggiated end chord | truth does not parse in Euterpes' own parser, no reader result | check: errors "Unexpected \", "Unexpected 5", "Unexpected (" on 15 lines; viewed: fingerings kept, circled string numbers and all slurs missing | `-N\S` (fingering then string number) breaks the bar | new |
| fingerings-left-right | `\rightHandFinger #1`, `c''4-2\3` | truth does not parse | check: warnings "Unknown command \rightHandFinger", errors on `\3` | right-hand finger commands and string numbers unknown | new |
| ornaments | trill, turn, mordent, prall, reverseturn, prallprall, upprall, downmordent | notes 100 %; ornament kinds mixed up: -turn, +reverseturn, -downmordent, -prallprall, -upprall | check clean; viewed: `\upprall` and `\downmordent` not drawn (b'' c''' bare), turn drawn as a different sign | ornament table incomplete | new |
| dense-nocturne | 12/8 piano, tuplets, acciaccatura, hairpins, slurs, pedal-less | 100/100 %; slur read as tie x1 (bar 5), line breaks +4 | viewed: 2 bars a system, 8 systems over 2 pages against LilyPond's 4; hairpin broken at a bar line in bar 5-6; tempo mark in plain bold | spacing too wide | cause 1; new |
| dense-mozart | 4/4 piano, Alberti, trill, grace, volta, hairpin over a line break | 100/100 %; slur read as tie x1; `:|.` read `:\|.\|:` | viewed: 3 bars a system; the hairpin that crosses a line break leaves a small stub `<` on the next line | spacing; hairpin continuation | F140, F219 (related) |
| dense-violin | violin: bowings, trill, triplets with slurs, hairpins | 98.7 / 94.9 %: triplet read as plain eighths (bar 9), a note moved from bar 12 to 13; extra 4 | viewed: matches LilyPond except spacing (3 bars a system, 5 systems against 3) | spacing; triplet detection (reader) | cause 1, 3 |
| dense-invention | two-staff 16th lines | 98.6 / 98.6 %: 4 notes wrong in bars 7, 11, 12, beam counts wrong in bars 7, 11; line breaks +4 | not viewed | beam groups with many 16ths | new |

### Page and line geometry

| file | construct | reader result | engraver result | suspected cause | known fault |
|---|---|---|---|---|---|
| ottava-across-break | `\ottava #1` open over `\break` | 44 % right: bar 2's 4 notes read an octave too high, bar 3's whole note (after the bracket) also; extra 5 | viewed: hook at the end of line 1; label "8va" where LilyPond prints "8"; last system not stretched | bracket end and state not carried over the break | F093, F141, F158 (engraver); F004 (label) |
| hairpin-across-break | `\<` across `\break`, ending in `\f`, `\>` ending in `\p` | 100 %; hairpin dim read in bar 4 instead of 3 | viewed: hairpin drawn (starts after the head, LilyPond at the head); last system short, not stretched | line-end handling | F140, F219 hold no longer for the plain case |
| clef-changes | mid-bar and line-end clef changes, alto and tenor | 100 %; clef -bass x2, -alto, +bass: small clefs missed or confused | viewed: no courtesy clef at the end of line 1; last system short | clef at line end not drawn | F087, F133, F007, F047 |
| repeats-volta | `\repeat volta 2` with `\alternative`, volta 3 | 100 %; `:\|.` read as `:\|.\|:` | viewed: "1." and "2." brackets sit on the high whole notes (collision) | volta height ignores notes | new |
| bars-kinds | `.\|:`, `:..:`, `:\|.\|:`, `\|\|`, `:\|.`, `\|.` | 100 %; `:..:` read as `:\|.\|:` | viewed: `:..:` drawn with a thin bar between thick ones, LilyPond draws thick-thick | bar kind drawn wrongly | F098, F165 |
| page-break | `\pageBreak` | the file reader judges neither page to hold music, falls back to homr which crashes (`KeyError: 'Key'`) | check clean, 2 pages written; not viewed | small pages "hold no music" | new |
| system-breaks | five `\break` | 100 % | not viewed | | |
| paper-indent | `\paper` indent, line-width, instrumentName | 100 % | not viewed | | F002, F046 may apply |
| magnify-staff | `\magnifyStaff #2/3` | 100 % | not viewed | | F258 may apply |
| pianostaff | `PianoStaff` two staves | 100 % | not viewed | | |
| staffgroup | `StaffGroup`, 3 staves | 100 % | not viewed | | |

### Beams, tuplets, tremolos, graces, voices

| file | construct | reader result | engraver result | suspected cause | known fault |
|---|---|---|---|---|---|
| beams-cross-staff | `\change Staff` in a beam | 81.8 / 72.7 %, 18 % in place; 2 notes put in the wrong staff, extra 2 | viewed: beam drawn between the upper staff's notes, the lower notes' stems hang loose | cross-staff beams not supported | F020, F026, F080 |
| beams-broken-secondary | `subdivideBeams` | 100 %; beam -8 +4 x2 (read as two beams of 4) | not viewed | beam count of a broken beam | new |
| beams-over-rests | `c''8[ r e'' r]` | 100 %; beams -2, -3 (read as split at rests) | not viewed | beam over a rest cut | new |
| beams-grace | grace notes in beams | 100 %; beam -3 +2 | viewed: grace group drawn too large, its beam runs into the main eighths' | grace beams | new |
| graces | `\grace`, `\acciaccatura`, `\appoggiatura`, `\afterGrace` | 100 % of the main notes but 8 grace notes invented as real notes | viewed: `\afterGrace` pair drawn lower and wrong in pitch next to the half note | afterGrace | F329 |
| tuplet-duplet-68 | `\tuplet 2/3` in 6/8 | 62.5 % length, extra 3: duplets read as plain eighths | viewed: number "2" in bold, large, under the beam | tuplet font/place | F303 near |
| tuplet-quintuplet | `\tuplet 5/4` | 100 % | not viewed | | |
| tuplet-triplet-dotted | triplets next to dotted | 100 % | not viewed | | |
| scale-durations | `\scaleDurations 2/3` | 22 % length: no bracket drawn by LilyPond, read as quarters | not viewed | invisible in the PDF: not recoverable | none |
| tremolo-colon | `c''2:8 d''2:16 ...` | 100 % | not viewed | | |
| tremolo-repeat | `\repeat tremolo` | 9.1 % length, extra 10 | viewed: strokes drawn as steep thick beams, stem lengths differ | tremolo read as notes of half the length | new |
| beams-3-8 | 3/8 auto-beaming | 100 % | not viewed | | |
| beams-6-8 | 6/8 auto-beaming | 100 % | not viewed | | |
| beams-32nd-64th | 32nd and 64th beams | 100 % | not viewed | | |
| voices-four | `\voiceOne` to `\voiceFour` | 100 % notes; 12 notes in the wrong place in bar 1 | viewed: close to LilyPond | voices in one column | F079 not it |
| voices-three | three voices | 100 % | not viewed | | |
| voices-two-shared | shared c''2 in two voices | 90 %: the shared head counted once (-72) | not viewed | one head for two voices | new |
| voices-spacer | `s2` in a voice | 100 %; 1 note in the wrong place | not viewed | | |
| voices-crossing | crossing voices | 100 % | not viewed | | |
| voices-short-voice | voice shorter than bar (`e'2 s2`) | 100 % | not viewed | | |
| dots-two-voices-column | two voices, dots in one column | 100 % | viewed: matches | fixed earlier | |
| dots-adjacent-chords | dots in adjacent chords | 100 % | not viewed | | |
| dots-double | `4..`, `8..`, `2..` | 100 % | not viewed | | |
| dots-rests | dotted and double-dotted rests | 100 %; 1 note in the wrong place (after `r4..`) | not viewed | double dot on a rest | new |
| time-9-8-dotted | 9/8 | 100 % | not viewed | | |
| time-12-8-dotted | 12/8 | 100 % | not viewed | | |
| time-changes | 4/4, 3/4, 6/8, 2/4, 5/4 | 100 % | not viewed | | |
| partial-pickup | `\partial 4` | 100 % | not viewed | | |

### Marks

| file | construct | reader result | engraver result | suspected cause | known fault |
|---|---|---|---|---|---|
| acc-tie-across-bars | `cis''2. ~ cis''4`, `fis'1 ~ fis'2` | 87.5 %: the tied continuation after a bar line read as F natural | not viewed | accidental not carried through a tie | new |
| acc-carried | accidentals through a bar | 100 % | not viewed | | |
| acc-cautionary | `c''!`, `f'?` | 100 % | not viewed | | |
| acc-key-changes | five key changes | 100 % | not viewed | | |
| acc-naturals-double | `cisis`, `ceses`, naturals | 100 % | not viewed | | |
| ottava-8va | `\ottava #1` in one system | 100 % | viewed with ottava-across-break only | | |
| ottava-15ma | `\ottava #2` | 100 %; fingering "1" invented from the "15" | not viewed | "15ma" read as a fingering | new |
| ottava-8vb | `\ottava #-1` | 100 % | not viewed | | |
| slurs-short-long | slurs | 100 % | not viewed | | |
| phrasing-slurs | `\(` `\)` | 100 % | not viewed | | |
| slur-across-break | slur over `\break` | 100 % | not viewed | | |
| ties-chords | ties inside chords | 100 %; ties missed (-67, -64): one tie of a 3-note chord lost | viewed: ties drawn as flat arcs through the chord's middle | chord ties | new |
| hairpins | `\<` `\>` | 100 % | not viewed | | |
| hairpin-ending-dynamic | hairpin ending in `\f`, `\p` | 100 % | not viewed | | |
| cresc-dim-text | `\cresc`, `\dim` text spans | 100 %; -cresc -dim as hairpin, +words "cre", "dim" | not viewed | text spanner read as words | new |
| dynamics | p mp mf f ff sfz fp pp sf rfz fff | 100 %; -ff, -sfz | not viewed | | |
| articulations | `-.` `--` `->` `-^` `-+` `-!` `-_` fermatas | 100 %; -stopped, -longfermata | viewed: `-!` and `\longfermata` drawn as LilyPond; marks fine | reader misses two | new |
| fingerings | `-1`..`-5` | 100 %; fingering 4 missed x2 | not viewed | digit 4 | new |
| fingerings-chord | fingerings in chords | 100 %; fingering 4 missed | viewed: stacked as LilyPond; digits bold and larger | | F008 near |
| glissando | `\glissando` | 100 %; glissando missed x4 | not viewed | not read | new |
| pedal | `\sustainOn/Off`, `\sostenutoOn` | 100 %; pedal read as words ("Ped", "Sost"), sostenuto pedal missed x2 | viewed: pedal signs sit about 1.5 spaces lower than LilyPond's; end marker `*` smaller | pedal height | new |
| tempo-rehearsal | `\tempo`, `\mark \default` | 100 %; `\mark "Fine"` missed | not viewed | | |
| words-markup | `^\markup`, `_\markup`, `^"pizz."` | 100 % | not viewed | | |
| lyrics | `\lyricsto`, melisma `__` | 100 % | not viewed | | |
| dynamics + lyrics | see dense-vocal | | | | |

## Rerun

```bash
cd /c/Users/quiia/Desktop/Euterpes
export PYTHONPATH=. PYTHONIOENCODING=utf-8 QT_QPA_PLATFORM=offscreen
# LilyPond's own PDF for one file
LP=/c/Users/quiia/AppData/Local/Programs/LilyPond/2.26.0/bin/lilypond
here=scratch/benchmark/train/synthetic
n=syn-ottava-across-break; $LP --pdf -o $here/$n/$n-a4 $here/$n/$n.ly
# Reader on the whole kind, or on one piece
.venv/Scripts/python tools/accuracy/omr_accuracy.py --set train --kind synthetic --misses
.venv/Scripts/python tools/accuracy/omr_accuracy.py --set train --kind synthetic --piece $n --misses
# Engraver
.venv/Scripts/python -m euterpes.cli check $here/$n/$n.ly
.venv/Scripts/python -m euterpes.cli export $here/$n/$n.ly -o OUT.pdf
```
