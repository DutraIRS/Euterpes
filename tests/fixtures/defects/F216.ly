% F216: a horizontal \draw-line was not drawn (reported fixed by the makers).
\version "2.24.0"
\markup { \line { "left" \draw-line #'(8 . 0) "right" } }
{ c'1 }
