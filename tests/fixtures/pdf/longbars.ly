\version "2.26.0"
% Bars longer than a whole note: whole rests that last what they show and others that last the
% bar, a voice that enters late with nothing printed before it, seconds on long ledger lines.
\score {
  \new PianoStaff <<
    \new Staff \relative c'' {
      \time 3/2 a2 r1 | r1 a2 |
      << { \voiceOne d1.\fermata } \new Voice { \voiceTwo s2 a4. bes16 a gis4. a8 } >> |
      << { a2 b c } \\ { R1. } >> | R1. |
      \time 4/2 r1 a2 b | R\breve | <a' b>\breve | <g a>1 <c,, d> |
      \time 5/4 r1 g'4 \bar "|."
    }
    \new Staff \relative c {
      \clef bass
      c2 d e | f1. | <d f a>1. | r1 c2 | d1. |
      c1 d | r1 c | c\breve | <c, d>1 <e f> |
      R1*5/4
    }
  >>
  \layout { }
}
