% F207
\version "2.24.0"
<< \new Staff { \time 4/4 \numericTimeSignature c''1 }
   \new Staff { \time 4/4 \override Staff.TimeSignature.style = #'C c''1 } >>
