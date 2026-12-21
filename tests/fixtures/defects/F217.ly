% F217: sans ignored; sharp in justify-line
\version "2.24.0"
{ c'1 }
\markup \override #'(line-width . 60) \justify-line { \sans "word" \sharp "x" }
