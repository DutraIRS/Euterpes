% F212: \magnifyStaff on one staff of several.
\version "2.24.0"
\new StaffGroup << \new Staff { c''1 } \new Staff \with { \magnifyStaff #4/5 } { c'1 } >>
