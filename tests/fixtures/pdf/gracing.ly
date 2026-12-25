\version "2.24.0"
\header { title = "Graces" }
\score {
  \new Staff \relative c'' {
    \time 4/4 \acciaccatura { d16 e } f2 \appoggiatura { g16 a } f2 | \grace { d16( e) } f2 \grace { d16( e f) } g2 | \grace { d16( e f } g2) \grace { c,16 d e } f2 |
    \stemUp \acciaccatura { d16 e } f2 \grace { d16( e) } f2 | \stemNeutral \acciaccatura { b'16 a } g2 \appoggiatura { <c e>16 d } c2 | f,4 \acciaccatura { b16 a } g4( f e) |
    \slashedGrace { d8( } e2) \slashedGrace d8 e2 | \afterGrace c2( { d16 e) } f2 | \afterGrace c1\trill { b16 c } | c1 \bar "|."
  }
}
