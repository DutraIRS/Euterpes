\version "2.26.0"
\paper { indent = 0 }
\header { title = "Three Songs" composer = "A. Maker" }
m = \relative c' { \key g \major \time 4/4 \tempo "Allegro" d4 g b d | c a fis d | g b d g | d1 \bar "|." }
\score { \new Staff \m \header { piece = "I" } }
\markup \fill-line { \bold \fontsize #3 "Menuet" }
\markup \fill-line { \null \italic "B. Other" }
\score { \new Staff \relative c' { \key g \major \time 3/4 \tempo "Moderato" g'4 b d | c a fis | g b d | g2. \bar "|." } }
\markup \fill-line { \bold \fontsize #3 "Air" }
\markup \fill-line { \italic "for the left hand" }
\score { \new Staff \relative c' { \key d \major \time 3/4 \tempo "Lento" 4=60 d4^"dolce" fis a | d a fis | g e cis | d2. \bar "|." } }
\score { \new Staff \relative c' { \key d \major \time 3/4 d4 fis a | d a fis | \break g e cis | d2. \bar "||" \time 2/4 \break a'4 b | cis d | \bar "|." } \header { piece = \markup \bold "4. Air" opus = "Op. 4" } }

