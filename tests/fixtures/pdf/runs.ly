\version "2.24.0"
\header { title = "Runs" composer = "A. Writer" }
\score {
  \new PianoStaff <<
    \new Staff \relative c'' {
      \time 4/4 c4 \tuplet 22/16 { c32 d e f g a b c b a g f e d c b a g f e d c } d4 | \tuplet 15/8 { e16 f g a b c d c b a g f e d c } \tuplet 17/16 { c32 d e f g a b c d c b a g f e d c } |
      \time 6/8 \tuplet 10/6 { c16 b a g f e d c d e } f4. | \tuplet 13/12 { f32 g a b c b a g f e d c b } c4. |
      \time 4/4 \tuplet 35/32 { c64 d e f g a b c d e f g a g f e d c b a g f e d c b a b c d e f g a b } c,2 |
    }
    \new Staff \relative c {
      \clef bass c8 e g e c e g e | c e g e d f g f | c4. d | e f | c8 e g e c e g e |
    }
  >>
  \layout { }
}
