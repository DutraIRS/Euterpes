# Faults of the engraver recorded by the library

While making the music library (Hanon, Taffanel and Gaubert, Wohlfahrt), its makers wrote down every fault of Euterpes they met, in 48 notes files under `Kallimacheia/build/work`. This index gathers them: 342 records, 224 distinct faults (records whose `same as` is empty), made 2026-12-21. Each record's full text and the constructs it names are in `index.json`. No status is given here: whether a fault still holds is decided later, by a small test file for each. Items numbered `#bN` stood as bullets, not numbers, in their file, counted from the top of its fault sections. 46 items under those headings were left out because they are not faults: observations that something works, tools of the makers, notes that the picture reader was not run, pointers to other notes, and residual differences from the scan.

| group | records | distinct |
|---|---:|---:|
| ignored-setting | 80 | 37 |
| markup | 74 | 52 |
| mark-placement | 50 | 35 |
| beam-stem | 26 | 18 |
| notation-missing | 26 | 14 |
| page-geometry | 22 | 22 |
| slur-tie | 19 | 16 |
| other | 19 | 11 |
| fingering | 13 | 10 |
| spacing | 9 | 5 |
| staff-size | 4 | 4 |
| all | 342 | 224 |

## ignored-setting

| id | source | fault | same as |
|---|---|---|---|
| F002 | hanon-part-2/NOTES-B.md#2 | Negative `indent`/`short-indent` ignored; right end of lines on even pages capped (~2933 px at 300 dpi) so scan lines running to ~3000 px come out 2.7-4 staff spaces short. |  |
| F008 | hanon-part-2/NOTES-B.md#8 | `fingeringOrientations = #'(up)` on chords: Euterpes puts the top two digits above and the rest below; scan/LilyPond stack all above. |  |
| F013 | hanon-part-2/NOTES.md#3 | `MetronomeMark.extra-offset` ignored (replaced by zero-dimension translated markups). |  |
| F019 | hanon-part-2/NOTES.md#9 | `Rest.staff-position` override and pitched rests (`b4\rest`) ignored; two rests in one staff are merged. |  |
| F021 | hanon-part-3/NOTES-B1.md#1 | `\tempo` / `MetronomeMark.extra-offset` ignored; tempo is drawn at the first note. Workaround: zero-dimension translated markup on the first note. |  |
| F030 | hanon-part-3/NOTES-B11.md#1 | NEW: `\set fingeringOrientations = #'(up)` is honoured for the RH voice (stems up) but ignored for a stems-down chord voice in the bass staff: the lower note's digit went below the staff next to the b... |  |
| F041 | hanon-part-3/NOTES-B13.md#2 | NEW: negative `indent` is clamped to 0 (as `\hspace` negative was clamped in B12); the scan's staff starts 6.5 px further left than the shared margins allow. |  |
| F042 | hanon-part-3/NOTES-B13.md#3 | NEW: `fingeringOrientations = #'(right)` is not honoured for a chord (digits placed above/below); LilyPond places them right of the chord. |  |
| F046 | hanon-part-3/NOTES-B14.md#3 | NEW: `\layout { line-width = ... }` is ignored, the staves cannot end beyond 2888 px on an even page; positive `indent` works (left end 294.5 reached with 1.86 mm). |  |
| F056 | hanon-part-3/NOTES-B16.md#4 | `\layout { line-width }` ignored, so staves cannot reach the scan's right end on even pages (B13/B14). | F046 |
| F060 | hanon-part-3/NOTES-B17.md#3 | `\layout { line-width }` / page width handling: staves cannot be made to reach the scan's right end on even pages (as B13/B14/B16). | F046 |
| F065 | hanon-part-3/NOTES-B18.md#3 | `\tweak extra-offset` on a fingering inside or after a chord had no visible effect (tried on "4"). |  |
| F068 | hanon-part-3/NOTES-B18.md#6 | Negative/small indent: brace and staff start right of where the margin puts them (as B16/B17). | F041 |
| F086 | hanon-part-3/NOTES-B21.md#1 | Fingering is always placed outside the staff: `\override Fingering.staff-padding = #'()` and `extra-offset` (override) are ignored; the scan has 3-2 / 4-2 inside the staff, next to the dyad. Suggested... |  |
| F092 | hanon-part-3/NOTES-B22.md#1 | Fingering is always outside the staff; `staff-padding = #'()` is ignored (as B21). | F086 |
| F095 | hanon-part-3/NOTES-B22.md#4 | A markup value of `Staff.ottavation` is ignored and "8vb" is printed; a plain string works. |  |
| F096 | hanon-part-3/NOTES-B22.md#5 | A negative `indent` has no effect (-2.4 mm and -4.8 mm give the same left edge as 0). LilyPond honours it. | F041 |
| F100 | hanon-part-3/NOTES-B23.md#3 | `\tweak extra-offset` on a chord fingering has no effect; a left fingering after a start-repeat collides with the dots. | F065 |
| F101 | hanon-part-3/NOTES-B23.md#4 | On even pages the staves do not reach the right margin (as B21). | F046 |
| F105 | hanon-part-3/NOTES-B24.md#1 | `\set fingeringOrientations = #'(right)` before a chord with `-2 -5` fingerings is not honoured (the `(left)` case in s5 bar 1 is). | F042 |
| F106 | hanon-part-3/NOTES-B24.md#2 | A negative indent cannot move the staves left (as B22): odd page starts 51 px right of the scan. | F041 |
| F108 | hanon-part-3/NOTES-B25.md#1 | Even pages: staves do not reach the right margin, and \layout line-width has no effect. | F046 |
| F109 | hanon-part-3/NOTES-B25.md#2 | `\set fingeringOrientations = #'(up)` / `(down)` not honoured for chords (digits split above and below); written with per-note ^ / _ instead. | F008 |
| F114 | hanon-part-3/NOTES-B26.md#1 | `\tweak extra-offset` on \dim (dashed spanner) had no visible effect; the word stayed hidden in the left hand's beams. |  |
| F118 | hanon-part-3/NOTES-B26.md#5 | `\tweak extra-offset` on a left-hand fingering had no visible effect; a translated markup was needed. | F065 |
| F119 | hanon-part-3/NOTES-B26.md#6 | A markup `\column` of fingering lines ignores `\override #'(baseline-skip . n)` (lines far too widely spaced). |  |
| F120 | hanon-part-3/NOTES-B26.md#7 | As in NOTES-B25: line-width ignored; per-chord fingering orientation up/down not honoured. |  |
| F122 | hanon-part-3/NOTES-B27.md#2 | line-width ignored (as NOTES-B25/B26). | F046 |
| F124 | hanon-part-3/NOTES-B28.md#1 | Odd page with inner-margin 8.3 mm: staff starts at 13.3 mm (brace pushed inside; negative indent not honoured). | F041 |
| F128 | hanon-part-3/NOTES-B29.md#1 | Right margin: the staff cannot reach closer than 13.3 mm to the paper edge on this even page (paper inner-margin 8.3 mm, line-width not honoured beyond that); same minimum margin as the odd-page fault... | F046 |
| F129 | hanon-part-3/NOTES-B29.md#2 | DynamicTextSpanner.dash-period / dash-fraction ignored. |  |
| F139 | hanon-part-3/NOTES-B30.md#1 | Margins: the staff cannot start left of 13.3 mm on this odd page (negative indent ignored) and line-width does not widen it on the right; indent moves both ends. Indent 0.95 mm chosen as a compromise. |  |
| F147 | hanon-part-3/NOTES-B4.md#2 | Staff left edge cannot go left of the margin plus brace width (about 157 px = 13.3 mm on this odd page); `indent` below 0 is clamped. The scan's staves start at x 100-112 px, so the first bar of every... | F041 |
| F153 | hanon-part-3/NOTES-B4.md#9 | `\accidentalStyle voice` is accepted but ignored: Euterpes remembers accidentals per STAFF across voices, so where both hands share a staff (S3 bar 1 both hands in the bass staff, S4 both on the trebl... |  |
| F156 | hanon-part-3/NOTES-B5.md#1 | `line-width` in \layout is ignored; right end of the line is fixed (2888 px on the even page 84, margin 162 px instead of inner margin 98 px); scan staves reach 2955. Bar line x beyond it are clamped. | F046 |
| F157 | hanon-part-3/NOTES-B5.md#2 | Staff left edge cannot go left of margin + brace (157 px on odd pages; scan p.85 staves start at x about 5). | F041 |
| F163 | hanon-part-3/NOTES-B6.md#2 | Even pages: line cannot end right of x=2888.5 px (scan staves reach ~2970-2980); last bars compressed (up to ~12 px on 3-bar+final systems, ~15 px p.87 S1). | F046 |
| F164 | hanon-part-3/NOTES-B6.md#3 | Left staff edge fixed by margin+brace; `indent` only honoured when no instrumentName text (used indent 6.95mm + a zero-size translated "52." markup on p.87). |  |
| F174 | hanon-part-3/NOTES-B7.md#2 | Even pages: line end limited to x=2888.5 px (scan staves reach ~2985-3006); last bars compressed. | F046 |
| F186 | hanon-part-3/NOTES-B9.md#1 | NEW: staff width and margins are fixed by head.ly for all pages; pages of the scan differ in staff length and left offset by 3 % / 25 px, so a per-page `line-width` or margin silent command is wanted ... |  |
| F192 | hanon-part-3/NOTES.md#1 | `\omit TupletNumber` / `\override TupletNumber.stencil = ##f` in a \layout \context are ignored; only the override inside the music is read. (Worked around.) |  |
| F196 | hanon-part-3/NOTES.md#5 | `\tempo \markup ...` is drawn at the first note, ~11 mm right of where the scan has it (at the clef). | F021 |
| F204 | taffanel-gaubert/NOTES.md#32 | `TextSpanner.style = #'line` ignored (dashed). `{ \once \override TextSpanner.style = #'line e'''8\startTextSpan f''' g''' a'''\stopTextSpan }` |  |
| F207 | taffanel-gaubert/NOTES.md#35 | Time signature style per staff ignored. `<< \new Staff { \time 4/4 \numericTimeSignature c''1 } \new Staff { \time 4/4 \override Staff.TimeSignature.style = #'C c''1 } >>` |  |
| F211 | taffanel-gaubert/NOTES.md#3 | `fontSize` / `StaffSymbol.staff-space` overrides ignored. `\new Staff \with { fontSize = #-2 \override StaffSymbol.staff-space = #(magstep -2) } { c''1 }` |  |
| F224 | taffanel-gaubert/NOTES.md#16 | `\tweak extra-offset` on a text script ignored. `{ c''1-\tweak extra-offset #'(-3 . 0) ^\markup "Lent" }` |  |
| F226 | taffanel-gaubert/NOTES.md#18 | `\remove "Bar_number_engraver"` in `\layout` not honoured (`\omit BarNumber` works); `\textEndMark` unknown. |  |
| F229 | taffanel-gaubert/NOTES.md#21 | `\set Staff.forceClef = ##t` ignored: no clef reprinted. `\score { { c''1 \cadenzaOn \stopStaff s4 \bar "" \startStaff \cadenzaOff \set Staff.forceClef = ##t \clef treble d''1 } }` Also `\once \omit S... |  |
| F230 | taffanel-gaubert/NOTES.md#22 | `\set Timing.measureLength` ignored (a bar line is still drawn after three quarters). `\score { { \time 3/4 \set Timing.measureLength = #(ly:make-moment 3/2) c''1. } }` |  |
| F238 | wohlfahrt-02-05/NOTES.md#2 | `\override #'(baseline-skip . 2.3)` on `\left-column` had no visible effect (No. 2, bowing note: second line sits about 4 pt low). | F119 |
| F241 | wohlfahrt-02-05/NOTES.md#5 | Fingerings are always set above/below the staff, never inside it next to the head as the scan does (all four). | F086 |
| F243 | wohlfahrt-06-09/NOTES.md#1 | `^` on an articulation is ignored: `f'^>` (No. 8, last line, and `a2.~^>`) puts the accent below the note; the scan has every accent above the staff. `\once \override Script.direction = #UP` had no ef... |  |
| F244 | wohlfahrt-06-09/NOTES.md#2 | `^(` does not put a slur above (No. 8, `e'2^( a'4`, drawn below); worked around with `\slurUp ... \slurNeutral`. |  |
| F246 | wohlfahrt-06-09/NOTES.md#4 | Fingerings are always set outside the staff; the scan often sets the 0 inside it next to the head (Nos. 7-9). | F086 |
| F251 | wohlfahrt-10-13/NOTES.md#1 | `^` on an articulation is ignored (known): No. 12, line 5 bar 4, `d''8^>` (stems up) gets the accent below. | F243 |
| F253 | wohlfahrt-10-13/NOTES.md#3 | `\omit TupletNumber` / `\omit TupletBracket` are ignored; `\override TupletNumber.stencil = ##f` works (No. 11). | F192 |
| F256 | wohlfahrt-10-13/NOTES.md#6 | `baseline-skip` has no effect on `\left-column` (known); lines pulled up with `\raise` (No. 10 note). | F119 |
| F260 | wohlfahrt-10-13/NOTES.md#10 | Fingerings are always outside the articulation and the staff (No. 12, "0" above the accent, scan has it below; several "4" and "0" the scan sets inside the staff). | F086 |
| F267 | wohlfahrt-14-17/NOTES.md#5 | Fingerings are always outside the staff (known). | F086 |
| F270 | wohlfahrt-18-21/NOTES.md#b1 | `^(` / `_(` slur direction is ignored; `\slurUp` / `\slurDown` work. | F244 |
| F271 | wohlfahrt-18-21/NOTES.md#b2 | `\tweak extra-offset`, `\translate`, `\lower` on a plain TextScript are ignored (No. 18 "a tempo" uses a zero-dimension translated markup, which moves about 2 staff spaces per unit). | F224 |
| F277 | wohlfahrt-22-25/NOTES.md#1 | `\dynamicUp` is skipped by the parser and `^\<` is ignored: hairpins are always below (No. 22, line 1; the scan and LilyPond have them above). Suggested fix: honour dynamicUp/Down and the direction ma... |  |
| F279 | wohlfahrt-22-25/NOTES.md#b1 | No. 22: hairpins below in the Euterpes PDF; print dot under a beam (line 9) left out. | F277 |
| F280 | wohlfahrt-22-25/NOTES.md#b3 | 24: hairpins below the staff in Euterpes (known `\dynamicUp` fault); plain LilyPond sets them above. | F277 |
| F283 | wohlfahrt-26-30/NOTES.md#2 | `\once \stemUp` before a chord stays in force for all following notes (No. 27, bar 16); `\stemNeutral` added after the chord. |  |
| F284 | wohlfahrt-26-30/NOTES.md#3 | No automatic kneed beams, and `\stemUp g8[ \stemDown b'']` does not make one (No. 27, leaps g-b'', e'-b'', d'-b''). |  |
| F286 | wohlfahrt-26-30/NOTES.md#5 | `\once \stemDown` also stays in force after its note (No. 28); `\stemNeutral` added after each. | F283 |
| F290 | wohlfahrt-26-30/NOTES.md#9 | A dynamic cannot be moved: `\tweak X-offset`, `\override DynamicLineSpanner.Y-offset` and `\translate` inside `\markup` are ignored without a report. No. 30: the `mf` on the pickup lands under its slu... |  |
| F297 | wohlfahrt-31-34/NOTES.md#4 | A dynamic cannot be moved: the DynamicLineSpanner overrides have no effect; `f` sits lower than printed (No. 32), under the fingering instead of left of the note (No. 33). | F290 |
| F302 | wohlfahrt-35-38/NOTES.md#1 | `\omit TupletNumber` ignored. Workaround: `\override TupletNumber.stencil = ##f`. `{ \omit TupletNumber \tuplet 3/2 { c''8 d'' e'' } \tuplet 3/2 { c'' d'' e'' } r2 }` | F192 |
| F303 | wohlfahrt-35-38/NOTES.md#2 | Tuplet direction ignored (`\tupletDown`, `TupletBracket.direction`): the number stays on the stem side. LilyPond puts it below. No workaround; visible in No. 35 bar 1, where one "3" covers a fingering... |  |
| F305 | wohlfahrt-35-38/NOTES.md#4 | `\tweak extra-offset` on a fingering ignored (works on a dynamic). `{ c''4-\tweak extra-offset #'(3 . 3) _4 c'' r2 }` | F065 |
| F310 | wohlfahrt-39-42/NOTES.md#4 | No kneed beams: one stem direction per beam (LilyPond's auto-knee and `\stemUp`/`\stemDown` inside a beam have no effect). No. 40 line 10 bar 2 and line 11 bar 4. `{ g8[ g''16 g''] }` | F284 |
| F311 | wohlfahrt-39-42/NOTES.md#5 | A fingering is set under the slur although asked outside it; `\override Fingering.avoid-slur = #'outside` is ignored. `{ \override Fingering.avoid-slur = #'outside c''8 e''16-.^2( e''-.) r4 }` |  |
| F324 | wohlfahrt-47-50/NOTES.md#1 | `\omit TupletNumber` in `\with` is not honoured (the 3 prints). `\score { \new Staff \with { \omit TupletNumber } { \tuplet 3/2 { g'8 a' b' } } \layout {} }` | F192 |
| F325 | wohlfahrt-47-50/NOTES.md#2 | `TextSpanner.style = #'line` ignored: dashed with an end hook. `{ \override TextSpanner.style = #'line g''8\startTextSpan a'' g'' a''\stopTextSpan }` | F204 |
| F326 | wohlfahrt-47-50/NOTES.md#3 | Offsets on a text script are ignored (`\translate`, `\lower`, `\tweak extra-offset`), so it cannot be moved. `{ g'4^\markup \translate #'(0 . -4) \italic "a tempo" }` | F224 |
| F331 | wohlfahrt-51-54/NOTES.md#3 | `TextSpanner.direction = #DOWN` is ignored (and, as known, `style = #'line`). `{ \override TextSpanner.direction = #DOWN a'4\startTextSpan b' c''\stopTextSpan d'' }` |  |
| F338 | wohlfahrt-55-60/NOTES.md#4 | extra-offset and \raise ignored on TextScript: `{ c''1-\tweak extra-offset #'(0 . 4) _\markup \italic "x" }`. | F224 |
| F340 | wohlfahrt-55-60/NOTES.md#6 | TextSpanner style 'line drawn dashed with a hook (55, first bars). | F204 |

## slur-tie

| id | source | fault | same as |
|---|---|---|---|
| F121 | hanon-part-3/NOTES-B27.md#1 | Ties from a 32nd to the following quarter chord are tiny (barely visible hooks) where the scan has a full arc. |  |
| F126 | hanon-part-3/NOTES-B28.md#3 | Ties from a 32nd to a quarter chord are tiny (as NOTES-B27). | F121 |
| F220 | taffanel-gaubert/NOTES.md#12 | Slur across a `\break`: only a short piece near the last notes is drawn, not from the start of the new line. `{ c''4( d'' e'' f'' \break g'' a'' b''2) }` |  |
| F232 | taffanel-gaubert/NOTES.md#24 | A slur does not clear higher notes under it and runs through their heads. `\score { { \time 3/4 g''8^( d''' a'' e''' b'' g'') } }` |  |
| F245 | wohlfahrt-06-09/NOTES.md#3 | Slurs run through fingering figures that stand on the same side (No. 9, e.g. line 1 bar 3, line 2 bars 1 and 5). |  |
| F261 | wohlfahrt-10-13/NOTES.md#11 | Slurs stand away from their notes and can run through a fingering (No. 10 bar 1; last bar's A-a slur is low). |  |
| F265 | wohlfahrt-14-17/NOTES.md#3 | A slur under two quarters with stems up (`a4( g')`) hangs far below the notes; the scan's starts at the head and rises to the second note (No. 17, e.g. line 4 bar 3). |  |
| F266 | wohlfahrt-14-17/NOTES.md#4 | Slurs run through fingerings on the same side (known; No. 16, line 1 bar 1). | F245 |
| F276 | wohlfahrt-18-21/NOTES.md#b7 | Slurs on beamed groups are drawn flatter than in the scan. |  |
| F278 | wohlfahrt-22-25/NOTES.md#2 | Without an explicit `^(` some slurs that LilyPond puts above (mixed stem directions) come out below (No. 22). |  |
| F282 | wohlfahrt-26-30/NOTES.md#1 | `\alterBroken direction #'(1 -1) Slur` is not parsed: check reports errors ("direction is not a note name"), so it was left out (No. 26, slur over the break after bar 5: scan has the second part below... |  |
| F289 | wohlfahrt-26-30/NOTES.md#8 | A slur written after a tie on the same note (`e4~(`) is dropped without a report; `e4(~` keeps both (No. 29). |  |
| F291 | wohlfahrt-26-30/NOTES.md#10 | In a chord, `_~` / `^~` on single notes does not set the tie direction (No. 30, upper tie of the last chord). |  |
| F296 | wohlfahrt-31-34/NOTES.md#3 | A slur opening on a note with a fingering above is not drawn (No. 32, c'''8^3( b''^2)); `^(` draws it. |  |
| F307 | wohlfahrt-39-42/NOTES.md#1 | Slurs are always level: both ends are set to the more extreme height (`layout.py`, `_slur`), so ends float away from their notes and the arc can cross inner heads or beams. `{ e'8^( [gis' b' d''] c''[... |  |
| F308 | wohlfahrt-39-42/NOTES.md#2 | A slur broken over a line end: the second half starts 3 staff spaces before the end note instead of at the start of the line (`_arc(centre_end - 3.0, ...)`). Seen in No. 41. `\new Staff \relative { c'... | F220 |
| F309 | wohlfahrt-39-42/NOTES.md#3 | A note that begins both a phrasing slur and a slur has one side for both (`mark_reader.py`, `slur_side`): the later `^(` overrides `_\(`. No. 42 line 3 bar 2. LilyPond draws the long slur below. `{ c'... |  |
| F333 | wohlfahrt-51-54/NOTES.md#5 | Very deep slur under ledger-line notes with an accidental. `{ \time 6/8 a16_( gis a b cis' d') s s8 s4 }` |  |
| F341 | wohlfahrt-55-60/NOTES.md#7 | Slurs over wide beamed intervals drawn short and flat (56). |  |

## beam-stem

| id | source | fault | same as |
|---|---|---|---|
| F020 | hanon-part-2/NOTES.md#10 | Cross-staff beams: slope is computed from the end notes (scan prints them level). |  |
| F026 | hanon-part-3/NOTES-B1.md#6 | Cross-staff beam (Nº 47 S6 bar 2, group 4 in the lower staff): Euterpes slopes the beam steeply to the pitches; the scan beam is flat. `\once \override Beam.positions = #'(0.5 . 0.5)` is in the .ly (r... | F020 |
| F029 | hanon-part-3/NOTES-B10.md#3 | Still open from B7-B9: beam slopes/stem lengths cannot follow the scan; courtesy clef before barline; dashed vs dotted ottava bracket; header page number style; no way to say "inner beam broken, outer... |  |
| F033 | hanon-part-3/NOTES-B11.md#5 | Still open from B7-B10: beam slopes/stem lengths cannot follow the scan; no way to say "inner beam broken, outer continuous" other than stemRight/LeftBeamCount; header page number style; per-page marg... |  |
| F039 | hanon-part-3/NOTES-B12.md#7 | Still open from earlier: beam slopes/stem lengths cannot follow the scan; round heads for the scan's fat thirds; header page number/footer shared with every page; export note "pdf cannot hold the text... |  |
| F045 | hanon-part-3/NOTES-B14.md#2 | NEW: `\stemDown` written once before a system's first beam group was not honoured for the RH voice (stems stayed up) although LilyPond honours it; repeating `\stemDown` before every beam group fixes i... |  |
| F049 | hanon-part-3/NOTES-B15.md#1 | Beam slope: beams of broken-octave groups come out horizontal where the 1900 engraving (and often the melodic direction) slopes them. |  |
| F053 | hanon-part-3/NOTES-B16.md#1 | Beam slope: broken-octave groups come out horizontal where the engraving slopes them. | F049 |
| F058 | hanon-part-3/NOTES-B17.md#1 | Beam slope: broken-octave groups come out horizontal where the engraving slopes them. | F049 |
| F080 | hanon-part-3/NOTES-B2.md#6 | Cross-staff beam/stem/ledger layout plausible but differs from scan. |  |
| F137 | hanon-part-3/NOTES-B3.md#6 | Beams of a turning group (p81 part 1 S2 bar 2 groups 3-4) are drawn sloped by Euterpes; scan beams are flat. | F049 |
| F151 | hanon-part-3/NOTES-B4.md#6 | Beams of a descending third group are drawn sloped where the scan has them flat; cross-staff beams slope differently from the scan (as in B3). | F049 |
| F167 | hanon-part-3/NOTES-B6.md#6 | Beams are sloped by Euterpes where scan beams are nearly flat; cross-staff beams (G/F major) very steep. | F049 |
| F176 | hanon-part-3/NOTES-B7.md#4 | Beams sloped by Euterpes where scan beams are almost flat; secondary-beam breaks work with stemRight/LeftBeamCount. | F049 |
| F184 | hanon-part-3/NOTES-B8.md#5 | Beam slopes/stem lengths cannot follow the scan's flat beams (no beam-position control). | F049 |
| F188 | hanon-part-3/NOTES-B9.md#4 | NEW: no way to say "inner beam broken, outer beam continuous" (F minor RH bar 2); only secondary-beam break via stemLeft/RightBeamCount. |  |
| F191 | hanon-part-3/NOTES-B9.md#7 | Still open from B7/B8: beam slopes/stem lengths cannot follow the scan; courtesy clef before the barline; dashed vs dotted ottava bracket; `\vspace` units; `\translate` inside `\fill-line`. |  |
| F242 | wohlfahrt-02-05/NOTES.md#6 | Beam slants differ slightly from the scan in places. |  |
| F250 | wohlfahrt-06-09/NOTES.md#8 | Beam slants and slur shapes differ slightly from the scan. |  |
| F252 | wohlfahrt-10-13/NOTES.md#2 | No automatic beaming in 3/8 (No. 12 exported as single flagged eighths); explicit `[ ]` written on every bar. |  |
| F254 | wohlfahrt-10-13/NOTES.md#4 | Beams over `\tuplet 3/2` of sixteenths in 2/4 join six notes; explicit `[ ]` needed (No. 11). |  |
| F264 | wohlfahrt-14-17/NOTES.md#2 | `:16` tremolo strokes are thin, always slanted upward and do not follow the beam's slope; the scan's are thick and parallel to the beam (No. 15). |  |
| F269 | wohlfahrt-14-17/NOTES.md#7 | A first stem-down/beam-up 16th group can reach into the heading above the first line (No. 17); the heading was moved up with `\euterpes-space`. |  |
| F301 | wohlfahrt-31-34/NOTES.md#8 | Stem direction: automatic choice differs from the scan for some mixed beams (No. 31 line 5, No. 32 line 7); `\stemUp ... \stemNeutral` used. |  |
| F319 | wohlfahrt-43-46/NOTES.md#1 | No beam across a rest, even a manual beam (`notation.py`, `beamable()` takes notes only). Most of No. 44. `{ c''8[ r16 c''16] }` |  |
| F337 | wohlfahrt-55-60/NOTES.md#3 | A grace note inside a manual beam breaks the beam: `{ a''8[ \slashedGrace c'''8 b'' a''] }`. |  |

## fingering

| id | source | fault | same as |
|---|---|---|---|
| F038 | hanon-part-3/NOTES-B12.md#5 | NEW: no fingering-placement control for one note of a voice (the first LH "5" of Nº 55 stands in the staff in the scan): would need `\tweak Fingering.direction`/extra-offset on a single digit honoured... |  |
| F064 | hanon-part-3/NOTES-B18.md#2 | Fingering on a beamed chord is placed outside the beam even with `\override Fingering.add-stem-support = ##f` (also with a direction inside the chord). Suggested fix: honour the property. |  |
| F127 | hanon-part-3/NOTES-B28.md#4 | No fingering placement inside the staff by the alternating note (goes above the chord); no left orientation used. |  |
| F131 | hanon-part-3/NOTES-B29.md#4 | No fingering column to the left of a chord and no placement inside the staff by the alternating note (all hand-placed markups; as B28 fault 4). | F127 |
| F132 | hanon-part-3/NOTES-B3.md#1 | Fingering digits (`^1` etc.) on stem-down RH notes are all put on one common row above the staff by Euterpes; the scan (and LilyPond) puts each digit just above its note. |  |
| F145 | hanon-part-3/NOTES-B30.md#7 | No fingering column left of a chord or digit inside the staff by the alternating note (hand-placed markups, as before). | F127 |
| F171 | hanon-part-3/NOTES-B6.md#10 | Fingering `^`/`_` on cross-staff chords are placed relative to the staff of the voice (above the upper staff) instead of next to the heads; RH "below" and LH "above" stacks collide at p.87 G major sys... |  |
| F178 | hanon-part-3/NOTES-B7.md#6 | Fingering `^`/`_` stacks are placed relative to the staff of the voice (collisions with the other staff's digits are avoided only by hand-tuned alignment-distances). |  |
| F287 | wohlfahrt-26-30/NOTES.md#6 | Two fingerings on one note (`d'^1^0`) draw only one; `^\markup \finger \column { 0 1 }` used (No. 28). |  |
| F292 | wohlfahrt-26-30/NOTES.md#11 | `^\markup \finger N` is drawn as plain large text, not as a fingering; `\fontsize #-2` brings it near the right size. Needed for a second fingering on the other side of a note (No. 30, `_2^\markup \fo... |  |
| F293 | wohlfahrt-26-30/NOTES.md#12 | A fingering below a stem-down note is put under the beam; the scan has it beside the head (No. 30). |  |
| F322 | wohlfahrt-43-46/NOTES.md#4 | `\finger "40"` inside `\markup` is set as ordinary text, larger than a fingering. `{ e'''8^\markup { \finger "40" } }` | F292 |
| F335 | wohlfahrt-55-60/NOTES.md#1 | Fingerings below a chord stack in reverse order: `{ <c' e'>4_2_4 }`. |  |

## mark-placement

| id | source | fault | same as |
|---|---|---|---|
| F004 | hanon-part-2/NOTES-B.md#4 | `\ottava #1` prints "8va" unless `\set Staff.ottavation = "8"`; only one ottava bracket per Staff (scan has a second, LH, bracket). |  |
| F010 | hanon-part-2/NOTES-B.md#b1 | A TextSpanner started in a voice written on the other staff is drawn outside the staves, not at the notes. Minimal case: an LH voice switched to the upper staff with `\once \override TextSpanner.bound... |  |
| F017 | hanon-part-2/NOTES.md#7 | Two-staff-voice 8va brackets drawn stacked. |  |
| F018 | hanon-part-2/NOTES.md#8 | `\tempo` text sits about 1 staff-space higher than in LilyPond. |  |
| F024 | hanon-part-3/NOTES-B1.md#4 | A second voice in the same staff cannot get its own ottava line (scan p76 S7 / p77 S1 has two dotted 8va lines). Needs a silent command. |  |
| F025 | hanon-part-3/NOTES-B1.md#5 | Ottava bracket drawn dashed with a different hook; scan is dotted. |  |
| F048 | hanon-part-3/NOTES-B14.md#6 | Ottava bracket dashed/small "8" (NOTES-B9..B10). | F025 |
| F061 | hanon-part-3/NOTES-B17.md#4 | 8va line is dashed with a small "8"; the scan's is dotted with a larger italic 8. | F025 |
| F075 | hanon-part-3/NOTES-B2.md#1 | 8va drawn as "8va" with dashed line and different hook; scan has "8" with dotted line. | F025 |
| F081 | hanon-part-3/NOTES-B2.md#7 | Tempo markup position/size differs (font larger, overlaps neighbouring text). |  |
| F084 | hanon-part-3/NOTES-B20.md#2 | 8va bracket collision: when a zero-dimension markup overlaps the bracket's "8" horizontally, the whole bracket jumps above the markup (E minor). The scan sets text and "8" side by side on one line; Li... |  |
| F090 | hanon-part-3/NOTES-B21.md#5 | An 8va bracket that crosses a line break is closed with a hook at the end of the first line. |  |
| F093 | hanon-part-3/NOTES-B22.md#2 | A line-crossing ottava bracket gets a hook at the end of the first line; `\once \override Staff.OttavaBracket.edge-height = #'(0 . 0)` is ignored. | F090 |
| F094 | hanon-part-3/NOTES-B22.md#3 | An ottava bracket is closed at a `\bar ":/."` and reopened after it (LilyPond draws one line). |  |
| F102 | hanon-part-3/NOTES-B23.md#5 | A `^` markup on a beamed note sits lower than in LilyPond (about 2 staff spaces here). |  |
| F104 | hanon-part-3/NOTES-B23.md#7 | Line-end ottava hooks, as B22. | F090 |
| F107 | hanon-part-3/NOTES-B24.md#3 | 8va line style: dashed where the scan is dotted (as B22/B23). | F025 |
| F110 | hanon-part-3/NOTES-B25.md#3 | A markup holding only `\dynamic` ignores \translate; `\tweak extra-offset` on \p etc. works. |  |
| F111 | hanon-part-3/NOTES-B25.md#4 | `\dynamic` inside `\line { }` (the "f" of "f cresc.") was dropped; written as two marks. |  |
| F115 | hanon-part-3/NOTES-B26.md#2 | Dashed \dim line is drawn straight through cross-staff beams. |  |
| F116 | hanon-part-3/NOTES-B26.md#3 | `^\p` on the left hand was placed above the UPPER staff instead of between the staves. |  |
| F117 | hanon-part-3/NOTES-B26.md#4 | `_\p`/`_\ff` on the right hand with stem-down beams are pushed below the whole left hand instead of between the staves. |  |
| F123 | hanon-part-3/NOTES-B27.md#3 | Dynamics between the staves of a piano system need large manual extra-offsets (as NOTES-B26 faults 3 and 4). | F117 |
| F125 | hanon-part-3/NOTES-B28.md#2 | OttavaBracket.style = dotted-line ignored. | F025 |
| F130 | hanon-part-3/NOTES-B29.md#3 | A dynamic on a right-hand note with no room is pushed under the whole system instead of staying between the staves; \translate inside a zero-size \markup ... \dynamic was ignored there. Worked around ... | F117 |
| F134 | hanon-part-3/NOTES-B3.md#3 | Ottava: scan has a bracket that steps up once inside a system (p81 S2 of both parts) and a fresh "8" at the start of each following system; LilyPond/Euterpes give one level, dashed with a hook where t... |  |
| F138 | hanon-part-3/NOTES-B3.md#8 | A text script `^\markup "simile"` on a lower-staff note is drawn above the upper staff by Euterpes; attached to the upper staff note with `_` it lands between the staves as in the scan. |  |
| F140 | hanon-part-3/NOTES-B30.md#2 | A \cresc / \dim text span that crosses a line break is not drawn at all (engraving/spans.py looks for the end only among this line's notes); the same would apply to hairpins. Worked around with separa... |  |
| F141 | hanon-part-3/NOTES-B30.md#3 | Ottava across a line break: closing hook drawn at the line end; dotted style not honoured. | F090 |
| F158 | hanon-part-3/NOTES-B5.md#3 | `\ottava #1` open at the end of a \score is closed with a hook and "8" bracket piece drawn as dashed with hook; the scan's bracket runs on to the edge of the line without hook and prints "8" again at ... |  |
| F159 | hanon-part-3/NOTES-B5.md#4 | The dotted bracket is drawn dashed, with a square hook (scan: dotted line, hook down) - as in B2 fault 1. | F025 |
| F168 | hanon-part-3/NOTES-B6.md#7 | Ottava bracket: dashed with a square hook; open bracket at a system break gets a hook. | F025 |
| F177 | hanon-part-3/NOTES-B7.md#5 | Ottava bracket dashed with a square hook; scan is dotted with a short drop line. | F025 |
| F185 | hanon-part-3/NOTES-B8.md#6 | Courtesy clef before the barline; dotted vs dashed ottava bracket (see NOTES-B7). |  |
| F193 | hanon-part-3/NOTES.md#2 | Articulations with a forced direction (`^>`, `_>`) on notes of a voice that crosses staves (`\change Staff`) are drawn in the middle of the system, not above the top staff / below the bottom one as Li... |  |
| F194 | hanon-part-3/NOTES.md#3 | Text scripts (`^\markup \italic "simile"`) on a cross-staff note are set above the upper staff by Euterpes, above the staff the note is in by LilyPond and the scan (Nº 44 pp. 72-73). | F138 |
| F197 | hanon-part-3/NOTES.md#6 | Fermata on a whole note below the staff (final bar of Nº 44) is put above the staff by both engines; the scan has it next to the note. Not fixed. |  |
| F205 | taffanel-gaubert/NOTES.md#33 | `\breathe` in a spacer voice not drawn: `<< { c''1 } { s2 s2 \breathe } >>`. |  |
| F206 | taffanel-gaubert/NOTES.md#34 | `\breathe` before a bar line is drawn beside the note: `{ c''1 \breathe / d''1 }`. |  |
| F219 | taffanel-gaubert/NOTES.md#11 | Hairpin across a `\break` not drawn at all. `{ c''4\< d'' e'' f'' \break g'' a''\! b''2 }` | F140 |
| F223 | taffanel-gaubert/NOTES.md#15 | `\mark` with a fermata before a bar line is drawn over the preceding note. `{ c''1 \mark \markup \musicglyph "scripts.ufermata" \bar "//" d''1 }` |  |
| F228 | taffanel-gaubert/NOTES.md#20 | `\!` in a simultaneous spacer is ignored when the hairpin starts on a note; it runs on to the next dynamic. `\score { { << { g''4 g'' g''\> g'' } { s2. s8\! s8 } >> / g''1\p } }` |  |
| F233 | taffanel-gaubert/NOTES.md#25 | `\tuplet 3/2 8 { ... }` over four groups gets one bracket and one "3" (written as four tuplets in p27). `{ \time 6/8 \tuplet 3/2 8 { a''16 e'' dis'' e'' c'' b' c'' a' gis' a' e' dis' } e'4 }` |  |
| F273 | wohlfahrt-18-21/NOTES.md#b4 | A `\p` under a slur is set low enough to push the last line to page 2 (No. 20, fixed with `-\tweak extra-offset`). |  |
| F299 | wohlfahrt-31-34/NOTES.md#6 | An up-bow sits higher than printed and runs into the heading if the heading is placed as in the scan (Nos. 32, 33). |  |
| F306 | wohlfahrt-35-38/NOTES.md#5 | A dynamic on the first note of a slur below the notes is set under the whole slur, not under its note; with fixed staff positions it can reach the next staff. Workaround: `\tweak extra-offset` on the ... |  |
| F313 | wohlfahrt-39-42/NOTES.md#7 | Bow signs stand higher than in print and push into the heading (also noted in earlier batches). |  |
| F329 | wohlfahrt-51-54/NOTES.md#1 | `\afterGrace`: the small notes are drawn after the bar line. `{ \afterGrace c''1 { b'16 c'' } / d''1 }` |  |
| F330 | wohlfahrt-51-54/NOTES.md#2 | A hairpin that ends inside `<< >>` runs on. `{ a'2\< b' << { \voiceOne a''2\! c'''2 } \new Voice { \voiceTwo f''1 } >> \oneVoice a''1 / a''1 }` |  |
| F336 | wohlfahrt-55-60/NOTES.md#2 | Grace slash drawn low through the head: `{ \acciaccatura f'8 es'4 }`. |  |

## markup

| id | source | fault | same as |
|---|---|---|---|
| F003 | hanon-part-2/NOTES-B.md#3 | Standalone `\markup`: `\translate`, `\lower`, `\hspace`, `fill-line`/`line-width`/`word-space` not honoured, centred/word-wrapped; `\vspace` ~2x; workaround via zero-dimension translated markups on no... |  |
| F005 | hanon-part-2/NOTES-B.md#5 | `\flat`/`\sharp` in markups are dropped; `\note {4} #1` rejected by `check`. |  |
| F011 | hanon-part-2/NOTES.md#1 | In-score `\justify-line`/`\fill-line` not justified; worked around with word-by-word `\translate` markups (p.24 footnote). |  |
| F014 | hanon-part-2/NOTES.md#4 | `\hspace`, `\overlay`, `\combine` not honoured in score markups. |  |
| F016 | hanon-part-2/NOTES.md#6 | `\euterpes-space` moves text only, not systems. |  |
| F022 | hanon-part-3/NOTES-B1.md#2 | Top-level markups ignore `with-dimensions`/`translate`; `\fill-line` inside `\column` falls back to left alignment; negative `\vspace` is erratic (workaround `\euterpes-space "-x"` between markups; a ... |  |
| F032 | hanon-part-3/NOTES-B11.md#4 | NEW: `\vspace` and `\euterpes-space` give different distances per unit (one `\vspace` unit moved the title about 46 px, i.e. two staff spaces; `\euterpes-space` one staff space), which cost iterations... |  |
| F035 | hanon-part-3/NOTES-B12.md#2 | NEW: `\translate` inside `\fill-line` is ignored (a fill-line with one translated item stays centred); had to use `\line { \hspace #45 ... }`. And `\hspace` with a negative value seems clamped at the ... |  |
| F044 | hanon-part-3/NOTES-B14.md#1 | NEW (observation to confirm): a `\markup \with-dimensions #'(0 . 0) #'(0 . 0) \translate ...` attached to a note seems to count as ink when `line-break-system-details` Y-offset places the system: chan... |  |
| F050 | hanon-part-3/NOTES-B15.md#2 | "B\flat major." written as \concat { "B" \fontsize #-3 \raise #0.6 \flat " major." } lost the flat sign in the export. Worked around with the Unicode flat character in a plain string. | F005 |
| F054 | hanon-part-3/NOTES-B16.md#2 | In markup, \raise, \translate and \super are not applied to the Unicode flat character inside \concat (tested in B16/w/ft.ly): it stays on a low baseline. (\flat itself is dropped inside \concat, see ... |  |
| F066 | hanon-part-3/NOTES-B18.md#4 | Zero-dimension markups still influence vertical placement: moving a heading moved system 3 by up to 24 px and Y-offset had to be re-fitted (as B14 fault 1). | F044 |
| F067 | hanon-part-3/NOTES-B18.md#5 | Flat character in markup not raised (B16 fault 2). | F054 |
| F072 | hanon-part-3/NOTES-B19.md#3 | Markups with zero dimensions still affect vertical placement: raising a heading moved system 1 by 34 px (B14 fault 1). | F044 |
| F073 | hanon-part-3/NOTES-B19.md#4 | Flat in markup not raised (B16 fault 2). | F054 |
| F077 | hanon-part-3/NOTES-B2.md#3 | \hspace inside \concat and \justify-line inside \fill-line ignored/left-aligned (no letter-spaced headings). |  |
| F112 | hanon-part-3/NOTES-B25.md#5 | Two \hspace in one \line: the paragraph indent from the second was lost; merged into one. |  |
| F113 | hanon-part-3/NOTES-B25.md#6 | justify-line width renders about 4 % narrower than LilyPond's for the same line-width. |  |
| F135 | hanon-part-3/NOTES-B3.md#4 | `\hspace` between words of a text `\line` is honoured, but `\override #'(word-space . x)` and `justify-line` with `\concat` words (superscripts) are not; letter-spaced headings cannot be made (scan tr... |  |
| F136 | hanon-part-3/NOTES-B3.md#5 | `\euterpes-space`/`\vspace` before the first markup: leading `\vspace` is about 48 px per unit and non-linear when large; calibrated empirically. | F032 |
| F142 | hanon-part-3/NOTES-B30.md#4 | \justify-line is not justified when the markup is \markup \fontsize n \column { \line {...} } or \markup \fontsize n \line {...}; it works as \markup \line { \hspace #n \fontsize #n ... \justify-line ... |  |
| F143 | hanon-part-3/NOTES-B30.md#5 | \fill-line with many words sets them with no spaces between. |  |
| F144 | hanon-part-3/NOTES-B30.md#6 | \hspace with a negative amount is ignored. |  |
| F148 | hanon-part-3/NOTES-B4.md#3 | Text lines made only of words (plain `\line` with `\hspace`, `\translate`, `\justify-line`+hspace) are rendered as one plain string: hspace/translate are ignored; spacing works only if one element is ... |  |
| F150 | hanon-part-3/NOTES-B4.md#5 | `\euterpes-space`/`\vspace` before the first markup of a score following markups: unit about 46 px (vspace) and 28 px (euterpes-space), as in B3. | F032 |
| F170 | hanon-part-3/NOTES-B6.md#9 | `\italic` inside a justified markup: whole line italic or none (p.87 "See" is not italic); "No" rendered as the ordinal sign. |  |
| F172 | hanon-part-3/NOTES-B6.md#11 | Top-level markup positions need tuning per system; zero-size translated markups used for key labels and tempo. |  |
| F173 | hanon-part-3/NOTES-B7.md#1 | `\flat` (and `\concat` with `\flat`) inside a markup is not rendered at all ("B major."); U+266D in the string works but its spacing is wide. Suggest: support \flat/\sharp/\natural markup commands. | F005 |
| F179 | hanon-part-3/NOTES-B7.md#8 | No automatic way found to calibrate label markup x/y; tuned by hand (zero-size translated markups). |  |
| F180 | hanon-part-3/NOTES-B8.md#1 | `\note #"4" #UP` (old syntax) is accepted by Euterpes but LilyPond 2.26 rejects it; `\note {4} #UP` (2.26 syntax) makes Euterpes produce 17 garbage pages. Used `\note-by-number #2 #0 #UP`, which both ... |  |
| F181 | hanon-part-3/NOTES-B8.md#2 | `\translate` inside `\fill-line` is ignored; `\euterpes-space` before a markup had no visible effect on markup-to-markup gaps (used `\vspace` with negative values and `\raise` instead). | F035 |
| F182 | hanon-part-3/NOTES-B8.md#3 | `\vspace` units do not match LilyPond (about 46 px per unit at this staff size). | F032 |
| F187 | hanon-part-3/NOTES-B9.md#3 | NEW: the "♭" character in a `\markup` string is drawn small and sunk (like a subscript) next to the letter; the scan's flat is full size at x-height. A `\flat` markup command or a proper glyph in the ... |  |
| F195 | hanon-part-3/NOTES.md#4 | `\column`, `\center-column`, `\raise` inside `instrumentName` are not honoured (everything is wrapped as one line). |  |
| F201 | taffanel-gaubert/NOTES.md#29 | `\column` / `\center-column` in `instrumentName` flattened. `\new Staff \with { instrumentName = \markup \center-column { "DO" "MAJ" } } { c''1 }` | F195 |
| F202 | taffanel-gaubert/NOTES.md#30 | `instrumentName` of a `StaffGroup` not drawn; `systemStartDelimiter = #'SystemStartBar` ignored. `\new StaffGroup \with { instrumentName = "104" systemStartDelimiter = #'SystemStartBar } << \new Staff... |  |
| F208 | taffanel-gaubert/NOTES.md#36 | In markup text the flat sign is small and low; `\flat` with `\fontsize` in a `\line` comes out huge and on its own line. `{ g'1^\markup "MI♭ MAJ." g'1^\markup \line { "MI" \fontsize #-4 \flat "MAJ." }... |  |
| F213 | taffanel-gaubert/NOTES.md#5 | A bold word in markup advances too little; the next word touches or overlaps it. `\markup \line { \concat { \bold \italic "pression" \hspace #1 "selon" } \raise #0 "" }` |  |
| F214 | taffanel-gaubert/NOTES.md#6 | One styled word styles the whole line in `\justify-line`, and in `\concat` unless something such as `\raise #0 ""` follows. `\markup \override #'(line-width . 100) \justify-line { "a" \italic "parler"... |  |
| F215 | taffanel-gaubert/NOTES.md#7 | `\underline` not drawn. `\markup \line { \underline "Ut" \raise #0 "" }` |  |
| F217 | taffanel-gaubert/NOTES.md#9 | `\sans` ignored; `\sharp` in a `\justify-line` not drawn. |  |
| F218 | taffanel-gaubert/NOTES.md#10 | `\score` inside `\markup` is printed as words, and `check` reports no problems. `\markup \line { "a" \score { \new Staff { c'1 } \layout {} } "b" }` |  |
| F221 | taffanel-gaubert/NOTES.md#13 | `instrumentName` of a `PianoStaff` not drawn when its staves have names. `\new PianoStaff \with { instrumentName = "II" } << \new Staff \with { instrumentName = "1" } { c''1 } \new Staff \with { instr... |  |
| F222 | taffanel-gaubert/NOTES.md#14 | `\bold \fontsize` in `instrumentName` ignored. `\new Staff \with { instrumentName = \markup \bold \fontsize #3 "1" } { c''1 }` |  |
| F227 | taffanel-gaubert/NOTES.md#19 | A text script on a note takes one style for its whole `\line`: the italic word makes "Allegretto _" italic too. `\score { { g''4^\markup \line { "Allegretto _" \italic "bien" \raise #0 "" } g'' g'' g'... |  |
| F236 | taffanel-gaubert/NOTES.md#b1 | p4: the underline of "Ut²" is in the source; Euterpes drops \underline on a line that has \hspace (reported to the Euterpes session 2026-12-16). |  |
| F237 | wohlfahrt-02-05/NOTES.md#1 | `\hspace` with a large value after words in one `\line` (No. 4 heading and page number, `\hspace #73`) did not move the second word to the right margin; worked around with a `\fill-line` and `\euterpe... |  |
| F247 | wohlfahrt-06-09/NOTES.md#5 | `\bold` is lost in footer markup (plate number, Nos. 7 and 9) and on the page number printed by a header (No. 7). |  |
| F248 | wohlfahrt-06-09/NOTES.md#6 | A header `\fill-line { \null \bold \fromproperty #'page:page-number-string }` puts the number in the middle: `\null` is not counted as an item. Worked around with `" "` in its place. |  |
| F249 | wohlfahrt-06-09/NOTES.md#7 | `\hspace` on a heading did not separate "6" from "Nº 6" in one `\line` (No. 6); two markups and a negative `\euterpes-space` used (as in Nos. 2-5). | F237 |
| F255 | wohlfahrt-10-13/NOTES.md#5 | `\sharp` / `\flat` markup commands and `\musicglyph "accidentals.sharp"` inside a `\line` with columns draw nothing but leave room (No. 10 note); Unicode sharp/flat in the string used instead. | F005 |
| F257 | wohlfahrt-10-13/NOTES.md#7 | `\with-dimensions` + `\translate` items inside a `\line` are set one after another, not at zero width (tried for the No. 10 note, then dropped). |  |
| F263 | wohlfahrt-14-17/NOTES.md#1 | `\fontsize` (as well as `\bold`) has no effect on the page number printed by a header (Nos. 14, 17): the number is smaller than the scan's. | F247 |
| F268 | wohlfahrt-14-17/NOTES.md#6 | `\raise` in `oddFooterMarkup` did not move the plate number; `bottom-margin` was used instead (No. 14). |  |
| F272 | wohlfahrt-18-21/NOTES.md#b3 | A `\translate` inside `\with-dimensions` in a top-level markup is applied downwards relative to LilyPond (No. 20 and 21 headings, compensated with `\euterpes-space`). |  |
| F274 | wohlfahrt-18-21/NOTES.md#b5 | A footer that takes room spills the last line to page 2; footers are zero-dimension and `bottom-margin` is 0. A negative bottom margin had no effect. |  |
| F275 | wohlfahrt-18-21/NOTES.md#b6 | `\fill-line { " " X }` at top level centres X instead of right-aligning it. |  |
| F281 | wohlfahrt-22-25/NOTES.md#b4 | 25: `\markup \vspace` is sized differently by LilyPond and Euterpes (same value moves a heading about 15 px against 11 px per unit at 100 dpi); made up with `\euterpes-space "22.1"`. | F032 |
| F285 | wohlfahrt-26-30/NOTES.md#4 | `\translate` in a `\with-dimensions` footer inside `\if \on-first-page` does not move the plate number (No. 27). | F268 |
| F288 | wohlfahrt-26-30/NOTES.md#7 | The plate-number footer is not moved by `\translate` (Nos. 25, 27, 28). | F285 |
| F294 | wohlfahrt-31-34/NOTES.md#1 | `\fontsize` and `\magnify` on a markup `\musicglyph` are ignored: the bow signs of No. 31's heading stay large. |  |
| F295 | wohlfahrt-31-34/NOTES.md#2 | A `\hspace` between two words of a top-level `\markup \line` collapses unless another object (here a transparent `\draw-line #'(0 . 0)`) stands in the line (No. 31, "Etuden. Studies."). | F237 |
| F304 | wohlfahrt-35-38/NOTES.md#3 | Spacing inside a markup line ignored (`\hspace` between words, also `\translate`, `\pad-to-box`, `\fill-line`): the words are set next to each other. Leading `\hspace` works. Workaround: separate mark... | F237 |
| F312 | wohlfahrt-39-42/NOTES.md#6 | A column after bold text in a markup line overlaps the text (workaround in No. 40: `\hspace` at the start of each line of the column); in plain `\markup { ... \column }` it came out bold on one line. ... |  |
| F318 | wohlfahrt-39-42/NOTES.md#b5 | Title of page 10 read as one string including "Springender Bogen." and "Springing bow (ricochet)". |  |
| F320 | wohlfahrt-43-46/NOTES.md#2 | `\if \on-first-page` before an unbraced markup is ignored: it prints on every page. `\paper { oddFooterMarkup = \markup \if \on-first-page \bold "x" } { c''1 \pageBreak c''1 }` |  |
| F321 | wohlfahrt-43-46/NOTES.md#3 | `\vspace` moves 2 staff spaces a unit (LilyPond 3); commented as intended in `markup_boxes.py`. `\markup \column { \vspace #10 "x" }` | F032 |
| F323 | wohlfahrt-43-46/NOTES.md#5 | Only one of `oddFooterMarkup`/`evenFooterMarkup` is used for all pages (read in `parser.py`, `_page_markups`; an odd footer of `##f` fell back to the even one). |  |
| F327 | wohlfahrt-47-50/NOTES.md#4 | `\hspace` between two words of a markup line is ignored (a leading one works). `\markup \line { "A" \hspace #20 "B" }` | F237 |
| F328 | wohlfahrt-47-50/NOTES.md#5 | Seen, not reduced to a snippet: plate number not bold in the footer; on No. 49's first page it is also smaller and lower. |  |
| F332 | wohlfahrt-51-54/NOTES.md#4 | A rule in a note's markup is not drawn. `{ a'4_\markup \line { \draw-line #'(10 . 0) } b' c'' d'' }` |  |
| F334 | wohlfahrt-51-54/NOTES.md#6 | Seen, not reduced: `\vspace` after the line in a footer column has no effect (53). |  |
| F339 | wohlfahrt-55-60/NOTES.md#5 | \hspace after another item in a \markup \line, and runs of spaces in a string, are lost: `\markup \line { \bold "26" \hspace #12 \bold "Title" }`. | F237 |
| F342 | wohlfahrt-55-60/NOTES.md#8 | \raise in a footer markup is honoured by Euterpes but not by LilyPond; \translate inside \with-dimensions is ignored by Euterpes. |  |

## staff-size

| id | source | fault | same as |
|---|---|---|---|
| F006 | hanon-part-2/NOTES-B.md#6 | Staff size only global (scan staves ~4-5% smaller than 23.05). |  |
| F210 | taffanel-gaubert/NOTES.md#2 | `\magnifyStaff` (and `layout-set-staff-size` in `\layout`) also shrinks the `indent` and the markups around the score. `\markup \line { \hspace #60 "avant" } \score { \new Staff \with { \magnifyStaff ... |  |
| F212 | taffanel-gaubert/NOTES.md#4 | `\magnifyStaff` ignored on one staff of several. `<< \new Staff { c''1 } \new Staff \with { \magnifyStaff #4/5 } { c'1 } >>` |  |
| F258 | wohlfahrt-10-13/NOTES.md#8 | A short line on a `\magnifyStaff` staff stays ragged despite `ragged-right = ##f`; `euterpes-bars` in the small staff's own spaces stretches it (No. 11). |  |

## page-geometry

| id | source | fault | same as |
|---|---|---|---|
| F001 | hanon-part-2/NOTES-B.md#1 | Consecutive `\score` blocks without `\noPageBreak`/`\pageBreak` after each are merged/overlapped by the engraver (seen with Ex. 36-38; LilyPond is fine). |  |
| F012 | hanon-part-2/NOTES.md#2 | Footers: only `\if/\unless \on-first-page` understood; no per-page footers. |  |
| F015 | hanon-part-2/NOTES.md#5 | First-page footer notes and plate number are vertically coupled. |  |
| F023 | hanon-part-3/NOTES-B1.md#3 | No per-page / per-system X offsets: scan pages drift 3-6 mm sideways, so line widths differ at the right edge. |  |
| F028 | hanon-part-3/NOTES-B10.md#1 | NEW: staff width/margins fixed by head.ly for every page but the scan's staff length and left offset vary per page (odd page: 1.1% narrower than the scan, even p. 94: 2.4% narrower); a per-page line-w... |  |
| F036 | hanon-part-3/NOTES-B12.md#3 | NEW: `line-break-system-details` Y-offset of a second \score on the same page is absolute from the page top (not from the previous score's end), while the markup lines between the scores are placed by... |  |
| F043 | hanon-part-3/NOTES-B13.md#4 | Same as B12 fault 3: the Y-offset of each line is absolute from the page top; no problem but needs per-system calibration. |  |
| F076 | hanon-part-3/NOTES-B2.md#2 | No per-system left indent / X offset (p80 S1 needed a separate \score with indent); pages drift 3-6 mm sideways. |  |
| F103 | hanon-part-3/NOTES-B23.md#6 | The `alignment-distances` of the first system came out about 1.1 staff spaces short (13.55 needed to get the scan's 12.5), while the other systems are exact. |  |
| F149 | hanon-part-3/NOTES-B4.md#4 | The default horizontal position of text and of the first score line is fixed at the left margin; cannot start left of it. |  |
| F155 | hanon-part-3/NOTES-B4.md#12 | The Euterpes layout of the first bar of every line still sits a little right of the scan (fault 2). |  |
| F183 | hanon-part-3/NOTES-B8.md#4 | Odd-page footer ("15538") starts ~62 px right of the inner margin; collides with a footnote placed in the scan's position. |  |
| F190 | hanon-part-3/NOTES-B9.md#6 | Odd/even header: even header page number is italic and ~30 px low / 25 px left of the scan's upright bold number (see residuals). |  |
| F198 | hanon-part-3/NOTES.md#7 | Euterpes and LilyPond differ by about 3 mm for the same Y-offset of the first line (different ink extents); the .ly is calibrated to Euterpes. |  |
| F199 | hanon-part-3/NOTES.md#8 | No per-system left indent / X-offset in `line-break-system-details`; the scan's first-line indents were done with the per-score `indent` only. |  |
| F200 | taffanel-gaubert/NOTES.md#28 | `\pageBreak` between markups with no score before the next `\pageBreak` is ignored; markup before a `\bookpart` moves onto its page unless a `\pageBreak` precedes it. `\score { \new Staff { c''1 } } \... |  |
| F209 | taffanel-gaubert/NOTES.md#1 | `\euterpes-bars` ignored (dense line wraps) in a score with no `\break` inside it; a `\break` at moment 0 does not count. `engraving/planning.py` `_break_lines` / `_laid_out`. Fix: follow the edges wh... |  |
| F239 | wohlfahrt-02-05/NOTES.md#3 | `\paper` line breaking: without `\euterpes-bars`, six 4/4 bars of eighths that the scan sets on one line were broken after four (No. 2, lines 4-5). Fixed with `\euterpes-bars`. |  |
| F240 | wohlfahrt-02-05/NOTES.md#4 | A `\markup` after the last system that does not fit below it moves the whole last system to page 2 (LilyPond-side page is one page); needed a negative `\euterpes-space` (No. 3, No. 5 plate number). |  |
| F259 | wohlfahrt-10-13/NOTES.md#9 | `Y-offset` places the top of the ink, so it had to be retuned line by line when marks changed. |  |
| F298 | wohlfahrt-31-34/NOTES.md#5 | In a second score on a magnified staff, `Y-offset` of `line-break-system-details` is applied in the small staff's spaces (LilyPond uses the global ones), and `system-system-spacing` is scaled too. No.... |  |
| F300 | wohlfahrt-31-34/NOTES.md#7 | A `Y-offset` for the first system under a tall heading does not move it linearly: errors of up to 1 staff space jump back and forth with steps of 0.1 (No. 31, first line). |  |

## notation-missing

| id | source | fault | same as |
|---|---|---|---|
| F007 | hanon-part-2/NOTES-B.md#7 | A clef change printed before a barline is placed after it (LilyPond too). |  |
| F027 | hanon-part-3/NOTES-B1.md#7 | Euterpes reprints a repeated `\time 2/2` (LilyPond does not). |  |
| F047 | hanon-part-3/NOTES-B14.md#5 | Courtesy clef before the barline drawn after it (NOTES-B7 fault 3). |  |
| F052 | hanon-part-3/NOTES-B15.md#4 | As before (B7-B14): small dashed 8va; negative indent ignored; courtesy clef placement. | F047 |
| F055 | hanon-part-3/NOTES-B16.md#3 | Clef change at the start of a bar is drawn after the bar line instead of before it. | F047 |
| F059 | hanon-part-3/NOTES-B17.md#2 | Clef change at the start of a bar is drawn after the bar line. | F047 |
| F063 | hanon-part-3/NOTES-B18.md#1 | A \bar in mid-measure (here ":/./:") is silently not drawn; LilyPond draws it. Worked around by splitting the measure with \partial 2. Suggested fix: draw a \bar at any moment. |  |
| F070 | hanon-part-3/NOTES-B19.md#1 | A \clef written at the end of a measure (before "/") is drawn after the bar line; scan and LilyPond have it before (E flat minor, left hand, treble clef). | F047 |
| F079 | hanon-part-3/NOTES-B2.md#5 | Chord split across two staves (cross-staff, upper note in upper staff, lower in lower) cannot be expressed. |  |
| F083 | hanon-part-3/NOTES-B20.md#1 | \clef at the end of a measure is drawn after the bar line (as B19 fault 1). | F047 |
| F087 | hanon-part-3/NOTES-B21.md#2 | A \clef at the end of the last measure of a line is not drawn at all (LilyPond prints it before the line end). |  |
| F089 | hanon-part-3/NOTES-B21.md#4 | \clef at the end of a measure is drawn after the bar line (as B19/B20). | F047 |
| F098 | hanon-part-3/NOTES-B23.md#1 | `\bar ":..:"` is drawn as thin-thick-thin instead of thick-thick (LilyPond is right). |  |
| F099 | hanon-part-3/NOTES-B23.md#2 | A clef change before a `\break` draws no cautionary clef at the end of the line (tried at the end of the old bar and the start of the new one). |  |
| F133 | hanon-part-3/NOTES-B3.md#2 | Clef change set as the last event of a bar (`\clef bass /` at the end of a system, scan has the courtesy clef before the final bar line) is not drawn at all by Euterpes at line end; a mid-system clef ... | F087 |
| F146 | hanon-part-3/NOTES-B4.md#1 | `\tweak duration-log #1 <note>` inside a chord (open head on a sixteenth chord, the scan's printed "held note") is not parsed by `euterpes check` (Unexpected \tweak ... errors) and the engraver draws ... |  |
| F152 | hanon-part-3/NOTES-B4.md#8 | A start-repeat sign at the very start of a score (p. 83 S3: thick bar, thin bar, dots right after clef and time signature) cannot be written: `\bar "./:"` before the first note is accepted by the pars... |  |
| F154 | hanon-part-3/NOTES-B4.md#10 | Open note heads again not drawn (fault 1); `\tweak duration-log #1` on the LOWER note of a chord (S4 bar 2, S5) fails the same way. | F146 |
| F165 | hanon-part-3/NOTES-B6.md#4 | `\bar "./:"` at score start ignored; `:/./:` is drawn thin-thick-thin (scan thick-thick). | F098 |
| F166 | hanon-part-3/NOTES-B6.md#5 | Courtesy clef before the bar line cannot be expressed (clef drawn after the bar line). | F047 |
| F175 | hanon-part-3/NOTES-B7.md#3 | Courtesy clef before the bar line not expressible (drawn after the bar line); same for "treble at line end, next line bass". | F047 |
| F203 | taffanel-gaubert/NOTES.md#31 | `\startGroup ... \stopGroup` not drawn. `\new Staff \with { \consists "Horizontal_bracket_engraver" } { e'''8\startGroup f''' g''' a'''\stopGroup }` |  |
| F216 | taffanel-gaubert/NOTES.md#8 | (Fixed in the Euterpes of the afternoon of 2026-12-16.) Horizontal `\draw-line` was not drawn. |  |
| F225 | taffanel-gaubert/NOTES.md#17 | With `\cadenzaOn`, bar lines given by `\bar` inside the line are not drawn. `{ \cadenzaOn b'1 a' \bar ":/./:" b'1 \bar "/." }` |  |
| F231 | taffanel-gaubert/NOTES.md#23 | `\after` unknown (`check` warns). `\score { { g''1\< / \after 2. \! g''1 } }` |  |
| F234 | taffanel-gaubert/NOTES.md#26 | A `\bar` inside a bar is dropped, and a `\break` there moves to the next bar line. `{ \time 3/4 \partial 4 g'8 b' / g'4 r \bar ":/." b'8 d'' / c''4 d'' e'' }` With `\partial 2` / `\partial 4` around i... | F063 |

## spacing

| id | source | fault | same as |
|---|---|---|---|
| F034 | hanon-part-3/NOTES-B12.md#1 | NEW: with \euterpes-bars the last edge is clamped (and all edges scaled) to a room that ends ~62-70 px (about 5.3 mm) before the right margin LilyPond itself uses (LilyPond's line ends at 2950 px on t... |  |
| F037 | hanon-part-3/NOTES-B12.md#4 | NEW: `\euterpes-bars` edges "in staff spaces" are drawn at 22.02 px per unit while the staff space of the render is 23.0 px (unit mismatch cost iterations). |  |
| F040 | hanon-part-3/NOTES-B13.md#1 | NEW: `\euterpes-bars` with a last edge beyond the line room: all edges are scaled (the first edges moved right/left by 6-11 px and the calibration diverged until the last edge was set to the room, 118... | F034 |
| F071 | hanon-part-3/NOTES-B19.md#2 | Room on even pages: staves cannot reach the scan's right end; a last \euterpes-bars edge beyond the room rescales the others (B13 fault 1). Last edge set to 113.60. | F034 |
| F078 | hanon-part-3/NOTES-B2.md#4 | Last system of a score is compressed horizontally unless \euterpes-bars is given for every system. |  |
| F088 | hanon-part-3/NOTES-B21.md#3 | On even pages the staves cannot reach the scan's right end; a last \euterpes-bars edge beyond the room rescales the others (as B13/B19). | F034 |
| F160 | hanon-part-3/NOTES-B5.md#5 | `\euterpes-bars` values that overshoot the line end change the spacing of the whole line (interior bars move); the final value has to be the real position and interior ones iterated. Suggested: clamp ... | F034 |
| F235 | taffanel-gaubert/NOTES.md#27 | In bars made narrow by `\euterpes-bars`, whole noteheads overlap (seen on p24; no minimal snippet). |  |
| F262 | wohlfahrt-10-13/NOTES.md#12 | Within a bar, long note plus four sixteenths gets narrower sixteenths than the scan (No. 13, worst in bar 1 with the two-voice chord). |  |

## other

| id | source | fault | same as |
|---|---|---|---|
| F009 | hanon-part-2/NOTES-B.md#9 | Missing natural on E after Eb in p.62 minor-third bar 1, chord 2. |  |
| F031 | hanon-part-3/NOTES-B11.md#2 | NEW: OMR `convert` on this page was unusable: read the page as 2/4 with nested tuplets for plain sixteenths, put the two-hand/two-voice structure into separate voices with rests instead of notes, no r... |  |
| F051 | hanon-part-3/NOTES-B15.md#3 | `export` prints "note: pdf cannot hold the text as you wrote it, with its comments" on the chained file (not investigated). |  |
| F057 | hanon-part-3/NOTES-B16.md#5 | `export` prints "note: pdf cannot hold the text as you wrote it, with its comments". | F051 |
| F062 | hanon-part-3/NOTES-B17.md#5 | `export` prints "note: pdf cannot hold the text as you wrote it, with its comments". | F051 |
| F069 | hanon-part-3/NOTES-B18.md#7 | `export` prints "note: pdf cannot hold the text as you wrote it, with its comments". | F051 |
| F074 | hanon-part-3/NOTES-B19.md#5 | export prints "note: pdf cannot hold the text as you wrote it, with its comments". | F051 |
| F082 | hanon-part-3/NOTES-B2.md#8 | LilyPond compile: page 79 over-full by 3.7 staff-spaces because Y offsets are calibrated to Euterpes (warnings only). |  |
| F085 | hanon-part-3/NOTES-B20.md#3 | export prints "note: pdf cannot hold the text as you wrote it, with its comments". | F051 |
| F091 | hanon-part-3/NOTES-B21.md#6 | `export` prints "note: pdf cannot hold the text as you wrote it, with its comments". | F051 |
| F097 | hanon-part-3/NOTES-B22.md#6 | `export` prints "note: pdf cannot hold the text as you wrote it, with its comments". | F051 |
| F161 | hanon-part-3/NOTES-B5.md#6 | A time signature is drawn at the start of each new \score even after `\time` unless `\omit Staff.TimeSignature` is given (known, worked around). |  |
| F162 | hanon-part-3/NOTES-B6.md#1 | OMR `convert` is useless on these pages (tuplets, garbage); not used. |  |
| F169 | hanon-part-3/NOTES-B6.md#8 | Euterpes prints a cautionary natural across octaves (p.86 S5 b3), scan does not. |  |
| F189 | hanon-part-3/NOTES-B9.md#5 | NEW: export prints the warning "pdf cannot hold the text as you wrote it, with its comments" when markup has "♭" (output is correct). | F051 |
| F314 | wohlfahrt-39-42/NOTES.md#b1 | PDF index 16 (page 9), first run: `NameError: name 'picture' is not defined` from `omr_worker.py` `_page_changes`, ending in "homr found no music". The file was modified minutes later (another session... |  |
| F315 | wohlfahrt-39-42/NOTES.md#b2 | No. 39: one printed natural before c'' missed (read as C sharp; line 8 of the study). |  |
| F316 | wohlfahrt-39-42/NOTES.md#b3 | No. 40: one d' eighth missing (line 12). |  |
| F317 | wohlfahrt-39-42/NOTES.md#b4 | No. 42: the d' quarter before the grace group (line 4 bar 2) and two notes c'' a' (line 4, fourth bar) missing; the natural f'' of line 5, fourth bar, read as F sharp. |  |
