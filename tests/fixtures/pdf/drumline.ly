\version "2.26.0"
\header { title = "Procession" tagline = ##f }
\new StaffGroup <<
  \new RhythmicStaff \with { instrumentName = "Triangle" } \fixed c' { \time 4/4 c4 r c r | R1 | c8 c c4 r2 | c1\fermata }
  \new Staff \with { instrumentName = "Bells" } \relative c'' { g4\mf a b c | d2 b | c4 g e d | c1 }
  \new RhythmicStaff \with { instrumentName = "Snare drum" } \fixed c' { c8 c16 c c4-> c8 c c4 | \tuplet 3/2 { c8 c c } c4 c2 | c4 c c8 c c4 | c1:32 }
  \new Staff \with { instrumentName = "Timpani" } { \clef bass c4 r g, r | g,2 g, | c4 r g, g, | c1 }
  \new RhythmicStaff \with { instrumentName = "Cymbal" } \fixed c' { R1 | r2 c\pp | R1 | c1\f }
>>
