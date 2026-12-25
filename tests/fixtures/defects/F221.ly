% F221: instrumentName of a PianoStaff with named staves
\version "2.24.0"
\new PianoStaff \with { instrumentName = "II" } << \new Staff \with { instrumentName = "1" } { c''1 } \new Staff \with { instrumentName = "2" } { c'1 } >>
