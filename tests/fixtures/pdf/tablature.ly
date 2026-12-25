\version "2.26.0"
mus = \relative c { \key g \major \time 3/4 g8 b d g b d | <e, g c>4 r q | a,8 c' e a, e' c | \break g,2.~ | g4 fis''-1 a-3 | <g,, b' g'>2. \bar "|." }
\score {
  \new StaffGroup \with { instrumentName = "Guitar" } <<
    \new Staff { \clef "treble_8" \mus }
    \new TabStaff { \tabFullNotation \mus }
    \new Staff \with { instrumentName = "Bass" } \relative c, {
      \clef "bass_8" \key g \major g2. | c | a4 b c | g2. | g4 d' d, | g2.
    }
  >>
}
