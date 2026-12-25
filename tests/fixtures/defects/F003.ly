% F003: standalone markup translate, lower, hspace, fill-line, line-width
\version "2.24.0"
{ c'1 }
\markup \translate #'(10 . 0) "moved"
\markup \override #'(line-width . 60) \fill-line { "left" "right" }
\markup \line { "up" \lower #2 "down" }
