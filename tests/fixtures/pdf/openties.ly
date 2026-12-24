\version "2.24.0"
\header { title = "Open" composer = "A. Writer" }
\score {
  \new PianoStaff <<
    \new Staff \relative c'' {
      \time 4/4 c4\laissezVibrer d <e g>2\laissezVibrer | f4 g\caesura a b\laissezVibrer |
      c1\startTrillSpan | d2 e2\stopTrillSpan | r4 c,2\startTrillSpan d4\stopTrillSpan |
      \break
      c'4\startTrillSpan d\stopTrillSpan e f | g1~\startTrillSpan | g2 a4\stopTrillSpan r | c,1\repeatTie |
      c2~\laissezVibrer c2 | <c e>1\laissezVibrer |
    }
    \new Staff \relative c {
      \clef bass c1\laissezVibrer | c2 d | e4 f g a | <b d>2.~ q4 | c2 c, | c1 | d | e4 f\laissezVibrer r2 | g1 | c,2 c | <c g'>1\laissezVibrer |
    }
  >>
  \layout { }
}
