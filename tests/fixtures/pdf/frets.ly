\version "2.26.0"
\include "predefined-guitar-fretboards.ly"
\header { title = "Morning Road" composer = "Trad." }
ch = \chordmode { c1 | a:m | f | g:7 | c | g:m | f2 g:7 | c1 }
\score { << \new ChordNames \ch \new FretBoards \ch
 \new Staff { \new Voice = "m" \relative c' { \time 4/4 \key c \major \tempo "Brightly" \repeat volta 2 { e4 g g a | c,2 e4 e | f a a g8 f | g1 \break | e4 g g c | b2 g4 e | f a g f | e1 } } }
 \new Lyrics \lyricsto "m" { \set stanza = "1." Down the road in the morn -- ing light I go a -- long the riv -- er side, and home I_ will come at last to -- day. }
 \new Lyrics \lyricsto "m" { \set stanza = "2." Up the hill in the eve -- ning shade I go a -- long the moun -- tain side, and home I_ will come at last to -- day. }
 \new PianoStaff << \new Staff \relative c' { \key c \major <c e g>2 q | <c e a> q | <c f a> q | <b f' g> q | <c e g> q | <b e g> q | <c f a> <b f' g> | <c e g>1 } \new Staff \relative c { \clef bass \key c \major c4 g' c, g' | a, e' a, e' | f, c' f c | g d' g, b | c g' c, g' | e b' e, b' | f c g' g, | c1 } >> >> \layout { } }
