\version "2.26.0"
\score { \new PianoStaff << \new Staff \relative c'' { \time 3/4 \slurDashed e4( d cis) | \slurDotted a8( b c d e f) | \slurHalfDashed g4( e c) | \tieDashed c2.~ | c4 \slurSolid b( a) | \tieDotted <c e>2.~ | <c e> | \phrasingSlurDashed g4\( a b | c b g\) | \slurDashed c4( e)( d) \bar "|." }
\new Staff \relative c { \clef bass c2.~ | \tieDashed c~ | c | \tieDotted <c g'>4~ <c g'>2 | \slurDashed c8( g' e' g, c, g' | c,2.) | \slurDotted c4( d e | f g a | c2.) | c, } >> \layout { } }
