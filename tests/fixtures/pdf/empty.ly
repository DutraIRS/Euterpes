\version "2.26.0"
#(set-global-staff-size 24)
\header { title = "Your own tune" tagline = ##f }
\score { \new Staff { \time 4/4 c'4 d' e' f' | g'1 | s1 | s1 \bar "|." } \header { piece = "1. Go on" } \layout { indent = 0 } }
\score { \new Staff { \key d \major \time 3/4 s2.*4 \bar "|." } \header { piece = "2. Write a melody of your own." } \layout { indent = 0 } }
\score { \new PianoStaff << \new Staff { \key bes \major \time 6/8 s2.*4 \bar "|." } \new Staff { \clef bass \key bes \major s2.*4 } >> \header { piece = "3. And one for two hands." } \layout { indent = 0 } }
\score { \new Staff { \key a \major \time 2/4 R2*12 \break \key f \major cis'2 | c' \bar "|." } \layout { \context { \Score skipBars = ##t } indent = 0 } }
