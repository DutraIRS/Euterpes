% F218: score inside markup
\version "2.24.0"
{ c'1 }
\markup \line { "a" \score { \new Staff { c'1 } \layout {} } "b" }
