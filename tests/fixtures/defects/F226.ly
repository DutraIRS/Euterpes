% F226
\version "2.24.0"
\score { \relative c' { c1 d e \break f g }
  \layout { \context { \Score \remove "Bar_number_engraver" } } }

\score { \relative c' { c1 d e f \textEndMark "fine" } }
