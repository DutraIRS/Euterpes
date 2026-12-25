% F257: with-dimensions and translate inside a line
\version "2.24.0"
{ c'1 }
\markup \line { "a" \with-dimensions #'(0 . 0) #'(0 . 0) \translate #'(0 . -3) "note" "b" }
