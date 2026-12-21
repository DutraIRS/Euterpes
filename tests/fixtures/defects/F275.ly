% F275: fill-line with an empty first item
\version "2.24.0"
{ c'1 }
\markup \override #'(line-width . 60) \fill-line { " " "X" }
