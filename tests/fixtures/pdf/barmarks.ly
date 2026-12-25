\version "2.24.0"
\header { title = "Letters" composer = "A. Writer" }
\score {
  \new Staff \relative c'' {
    \time 2/4 \tempo "Allegro" c4 d | \mark \default e f |
    \mark \markup \box "B" g a | \mark \markup \box \bold "12" b a |
    \mark \markup \musicglyph "scripts.segno" g f\segno \bar "||"
    \break \mark \markup \circle "C" e d |
    \mark \markup \musicglyph "scripts.coda" c2^\markup \bold "D" \bar "|."
  }
  \layout { }
}
