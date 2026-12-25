\version "2.26.0"
\paper {
  indent = 0
  system-system-spacing = #'((basic-distance . 6) (minimum-distance . 6) (padding . -1) (stretchability . 0))
}
\relative c' {
  \key g \major \time 4/4
  g8( a b_4 c_1 d_0 c b_3 a_0) | g'8_3 fis( e_1 d_0) g,_0 a b_2 c_2 | b8 g'_3( d_0 b'_1 g_3 d_0 b_2 g_0) | a8_1 c_4 e_1( fis_2) <a, fis'>4 g | \break
  a''8( g e' d-4 c-1 a fis e) | b'8-1( d g-4 fis-3 e d-3 b a_0) | g8 b_1( d_4 g,_3) b-1 d-4 g_4 d_2 | <b d>4-3-1 d'-4( c a) | \break
  g8-3( b d-2 c b a-4 g fis) | <g, e'>4-0-1 <a fis'> g8-0( b d-0 g-3) | b8-1( a g d-0 e-1 c a-1 g) | g1-0 | \bar "|."
}
