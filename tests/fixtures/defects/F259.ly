% F259: Y-offset places the top of the ink
\version "2.24.0"
\score {
  \new Staff {
    \once \override Score.NonMusicalPaperColumn.line-break-system-details =
      #'((Y-offset . 30))
    c'1
  }
}
