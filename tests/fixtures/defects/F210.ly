% F210: \magnifyStaff must not shrink the indent or the markups around the score.
\version "2.24.0"
\markup \line { \hspace #60 "avant" }
\score { \new Staff \with { \magnifyStaff #1/2 } { c''1 } \layout { indent = 100\mm } }
