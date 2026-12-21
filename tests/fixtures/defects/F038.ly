% F038: \tweak direction on one fingering of a stem-down voice.
\version "2.24.0"
\new Staff { \clef bass \stemDown c4 d-\tweak direction #DOWN -5 e-1 f }
