\version "2.24.0"
\paper { indent = 0 tagline = ##f }
\score {
  \new Staff {
    \clef treble \time 2/4
    c''4~ c''8 d''8( |
    e''4) \tuplet 3/2 { f''8 e''8 d''8 } |
    \omit TupletNumber
    \tuplet 3/2 { c''8 d''8 e''8 } \tuplet 3/2 { f''8 e''8 d''8 } |
    \acciaccatura d''8 c''4 \grace { b'16 c''16 } d''4 |
    <e' g'>2~ |
    <e' g'>4 r4 \bar "|."
  }
}
