\version "2.26.0"
\score { << \new Staff \with { \magnifyStaff #1/2 instrumentName = "Violin" } \relative c'' { \key es \major \time 4/4 \tempo "Andante"
   g8-.\p( bes-.) es4-1 \tuplet 3/2 { d8( es f) } \appoggiatura g8 f4 | es4.\trill d16 es f2~ | f8 as g f es16( d c bes) as8-> g | <g es'>2\f r8 g-0 bes4 |
   \clef alto es,16 d es f g as bes c d,4. as'8 | \clef treble g2~\< g8\! r16 bes32 c d8 fis | g1\fermata }
 \new PianoStaff \with { instrumentName = "Piano" } << \new Staff \relative c' { \key es \major <g bes es>2\p <as d f> | <g bes es>4 q <bes d as'>2 | r8 <c es as> q q <as c f>4 <b f'> | <bes es>1 |
   <es g>2 <d as'> | es'8 d c bes as g f es | <bes es g>1 }
 \new Staff \relative c { \clef bass \key es \major es4-5 bes' bes, bes' | es, g bes bes, | as as' f g | es, es' g bes | c, g' bes, f' | es,2. bes'4 | es,1 \bar "|." } >> >> }
