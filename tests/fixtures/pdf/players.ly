\version "2.26.0"
#(set-global-staff-size 14)
\score {
  <<
    \new Staff \with { instrumentName = \markup \column { "2 Clarinets" \line { "in B" \flat } } } \relative c'' {
      \time 4/4 \tempo "Allegro ma non troppo"
      <e g>4\ff-. <d fis>-. <c e>-. <b d>-. | <a c>2 <g c>4 r | c1
    }
    \new Staff \with { instrumentName = "Horn" } \relative c'' {
      \key f \major f1\ff~ | f2 f4 r | f1
    }
    \new GrandStaff <<
      \new Staff \with { instrumentName = "Violin I" } \relative c''' {
        \key bes \major bes16\ff bes a a g g f f es es d d c c bes bes |
        bes8 c d es f4 r | bes,2 c
      }
      \new Staff \with { instrumentName = "Violin II" } \relative c'' {
        \key bes \major d8:16\ff c: bes: a: g: f: es: d: | d4 g f r | f8:32 f: a: a: g4: f:
      }
    >>
    \new Staff \with { instrumentName = "Double Bass" } \relative c {
      \clef bass \key bes \major bes'4\ff f g d | es2 f4 r | bes,1 \bar "|."
    }
  >>
}
