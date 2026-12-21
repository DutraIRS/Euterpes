% F135: word-space override and justify-line with concat words
\version "2.24.0"
{ c'1 }
\markup \override #'(word-space . 3) \line { "a" "b" "c" }
\markup \override #'(line-width . 80) \justify-line { \concat { "A" \super "1" } "b" "c" }
