% F272: translate inside with-dimensions in a top-level markup
\version "2.24.0"
{ c'1 }
\markup \with-dimensions #'(0 . 0) #'(0 . 0) \translate #'(0 . 5) "raised"
\markup "after"
