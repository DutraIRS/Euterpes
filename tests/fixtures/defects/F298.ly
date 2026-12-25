% F298: Y-offset of a second score set on a magnified staff
\version "2.24.0"
\score { \new Staff { c'1 } }
\score {
  \new Staff \with { \magnifyStaff #7/10 } {
    \once \override Score.NonMusicalPaperColumn.line-break-system-details =
      #'((Y-offset . 60))
    d'1
  }
}
