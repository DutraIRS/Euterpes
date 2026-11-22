\version "2.26.0"
\header {
  title = "Minuet in G"
  composer = "Christian Petzold"
  opus = "BWV Anh. 114"
}

% The opening of the minuet from the Notebook for Anna Magdalena Bach (1725), long
% attributed to Bach. Euterpes opened with it before the Song of Seikilos.

\score {
  \new PianoStaff <<
    \new Staff \relative c'' {
      \key g \major
      \time 3/4
      \tempo 4 = 112
      d4\mf g,8 a b c |
      d4 g, g |
      e'4 c8 d e fis |
      g4 g, g |
      c4 d8 c b a |
      b4 c8 b a g |
      fis4 g8 a b g |
      a2. |
      \bar "|."
    }
    \new Staff \relative c' {
      \clef bass
      \key g \major
      <g b d>2 a4 |
      b2. |
      c2. |
      b2. |
      a2. |
      g2. |
      d'4 b g |
      d'4 d,8 c' b a |
    }
  >>
}
