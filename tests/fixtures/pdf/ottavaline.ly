\version "2.26.0"
% Octave signs that go on over the end of a line, near the low notes of the line of music before;
% the last of them is for the low notes, and near the high ones of the line after
scale = \relative c' {
  c16[ d e f g a b c] | d[ e f g a b c d] | e[ f g a b c d e] | \ottava #1 f[ g a b c b a g] | \break
  f[ e d c] \ottava #0 b[ a g f] | e[ d c b a g f e] |
}
low = \relative c, {
  c16[ d e f g a b c] | d[ e f g a b c d] | e4 c | g,, a |
  c' c | c c |
}
\score {
  \new PianoStaff <<
    \new Staff { \time 2/4 \stemUp \scale \scale e'''2 | e''' \break | e'''4 e''' | c'2 \bar "|." }
    \new Staff {
      \clef bass \low \low \stemUp c,4 c, | \ottava #-1 g,,8 g,, g,, g,, | g,,4 \ottava #0 c, | c,2
    }
  >>
  \layout { }
}
