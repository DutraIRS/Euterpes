% F103: alignment-distances of the first system
\version "2.24.0"
\score {
  \new PianoStaff <<
    \new Staff { \once \override Score.NonMusicalPaperColumn.line-break-system-details =
      #'((Y-offset . 10) (alignment-distances . (12)))
      c''1 d''1 }
    \new Staff { \clef bass c1 d1 }
  >>
}
