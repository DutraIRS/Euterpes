\version "2.26.0"
\header { title = "Trio" tagline = ##f }
\new PianoStaff \with { \override StaffGrouper.staff-staff-spacing.basic-distance = #14 } << \new Staff \relative c' { \time 3/4 fis4 a d | cis a e | r fis a | d2. }
\new Dynamics { s4\p s2-> | s4 s-> s-> | s4\f s-> s | s2.-> }
\new Staff \relative c { \clef bass d4 <fis a>-. q-. | a, <g' cis>-. q-. | <a d>2 d4-> | <d, d'>2. } >>
