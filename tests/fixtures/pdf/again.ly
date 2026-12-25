\version "2.24.0"
\paper { indent = 0 }
\new Staff {
  \mark "Var. 1"
  \repeat percent 4 { c'4 } |
  \repeat percent 2 { c'8( d') e' f' } |
  \repeat percent 4 { c'16 d' e' f' } |
  \repeat percent 4 { c'8. d'16 } |
  \break
  \mark "Var. 2"
  \repeat percent 4 { \tuplet 6/4 { c'16 e' g' c'' g' e' } } |
  \repeat percent 3 { c'4 d' e' f' } |
  \repeat percent 2 { c'2 d' | e'4 f' g'2 } |
}
\layout { ragged-right = ##f }
