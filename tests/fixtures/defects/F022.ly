% F022: top-level markups: with-dimensions, translate, fill-line in column, negative vspace
\version "2.24.0"
{ c'1 }
\markup \with-dimensions #'(0 . 0) #'(0 . 0) \translate #'(8 . 0) "moved"
\markup \override #'(line-width . 60) \column { "a" \fill-line { "L" "R" } }
\markup \column { "top" \vspace #-2 "pulled up" }
