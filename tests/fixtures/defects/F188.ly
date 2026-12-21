% F188: break the inner beam of a sixteenth group, the outer one continuous.
\version "2.24.0"
\relative c'' { \time 2/4 c16[ d \set stemRightBeamCount = 1 e \set stemLeftBeamCount = 1 f] g8 a }
