\version "2.26.0"
\header { title = "Kyrie XI" subtitle = "Orbis factor" tagline = ##f }
\layout { ragged-right = ##f \context { \Staff \remove "Time_signature_engraver" } \context { \Voice \remove "Stem_engraver" } }
<< \new Voice = "a" \relative c' { \cadenzaOn \clef "treble_8" a'4( g a f) d( e f) d d2 \bar "'" a'4( c a g) f( g a) \bar "|" g( f e) d2 \bar "||" \break a'4( b c d) c( b a) a2 \bar "'" g4( a) f( e d) e f d2 \bar "|." }
\new Lyrics \lyricsto "a" { Ky -- ri -- _ _ e __ le -- _ i -- son. Chri -- ste e -- le -- _ _ i -- son. } >>
