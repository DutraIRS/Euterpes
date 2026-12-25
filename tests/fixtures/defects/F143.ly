% F143: fill-line with many words
\version "2.24.0"
{ c'1 }
\markup \override #'(line-width . 90) \fill-line { "one" "two" "three" "four" "five" }
