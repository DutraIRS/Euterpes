% F149: text and the first line of a score that start left of the left margin
\version "2.24.0"
\markup \translate #'(-10 . 0) "starts left of the margin"
\score {
  \new Staff {
    \once \override Score.NonMusicalPaperColumn.line-break-system-details =
      #'((X-offset . -10))
    c'1 d'1
  }
}
