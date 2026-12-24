\version "2.26.0"
rit = { \once \override TextSpanner.bound-details.left.text = \markup \italic "rit. " }
acc = { \once \override TextSpanner.bound-details.left.text = "accel. " }
\score {
  \new PianoStaff <<
    \new Staff \relative c'' {
      c8 d e f \rit g\startTextSpan f e d | c d e f g f e d\stopTextSpan |
      \acc c1\startTextSpan | c2 d\stopTextSpan | \break
      c8 d e f g f e d | c \rit d\startTextSpan e f g f e d | \break
      c4 d e f\stopTextSpan | e c d b | c4^"dolce" \acc d\startTextSpan e d\stopTextSpan |
      \rit c2.\startTextSpan c4\stopTextSpan \bar "|."
    }
    \new Staff \relative c {
      \clef bass c2 g' | c, g' | \rit e1\startTextSpan | f2 g\stopTextSpan |
      c,1 | \once \override TextSpanner.bound-details.left-broken.text = ##f
      \rit g'\startTextSpan | c,2 g' | c, g'\stopTextSpan | c, g | c1
    }
  >>
}
