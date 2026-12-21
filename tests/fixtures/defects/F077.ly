% F077: hspace inside concat; justify-line inside fill-line
\version "2.24.0"
{ c'1 }
\markup \concat { "A" \hspace #4 "B" }
\markup \override #'(line-width . 60) \fill-line { \justify-line { "a" "b" "c" } }
