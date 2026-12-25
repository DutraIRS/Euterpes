% F029: \override Beam.positions sets the beam's end heights (a level beam).
\version "2.24.0"
\relative c' { \time 2/4 \override Beam.positions = #'(-3 . -3) c8[ d e f] }
