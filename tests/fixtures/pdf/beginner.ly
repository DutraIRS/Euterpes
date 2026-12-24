\version "2.26.0"
% Heads with their names in them, as in a beginner's book, beside a rehearsal letter in a circle
\header { title = "First Steps" }
\score {
  \new PianoStaff <<
    \new Staff \relative c' {
      \easyHeadsOn
      \set Score.rehearsalMarkFormatter = #format-mark-circle-letters
      \time 4/4 c4-1 d e f | g2 g | \mark \default a8 b c b a4 g | e1 |
      <c e g>4 d2. | \improvisationOn c4 c8 c c4. c8 \improvisationOff | c1 \bar "|."
    }
    \new Staff \relative c {
      \clef bass \easyHeadsOn
      c1-5 | e2 g | f4 f, a c | \grace d8 c1 | c2 b4 b | c1 | <c e>1
    }
  >>
  \layout { }
}
