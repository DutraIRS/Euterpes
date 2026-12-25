% F035: translate inside fill-line; negative hspace
\version "2.24.0"
{ c'1 }
\markup \override #'(line-width . 60) \fill-line { \translate #'(10 . 0) "moved" }
\markup \line { "abc" \hspace #-3 "def" }
