% F254: beams over \tuplet 3/2 of sixteenths in 2/4 do not join six notes.
\version "2.24.0"
\relative c'' { \time 2/4 \tuplet 3/2 { c16 d e f g a } \tuplet 3/2 { b16 c d e f g } }
