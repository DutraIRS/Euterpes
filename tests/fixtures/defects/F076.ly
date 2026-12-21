% F076: a per-system X offset in line-break-system-details
\version "2.24.0"
\score {
  \new Staff {
    \once \override Score.NonMusicalPaperColumn.line-break-system-details =
      #'((X-offset . 20))
    c'1 d'1
  }
}
