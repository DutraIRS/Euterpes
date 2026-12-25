\version "2.24.0"
\header {
  title = "Song"
  composer = "Nobody"
  tagline = ##f
}
\paper { indent = 0 }
\score {
  <<
    \new Staff {
      \new Voice = "tune" {
        \clef treble \time 2/4 \tempo "Andante" 4 = 72
        c''4 d''4 | e''4^\markup { \italic "dolce" } c''4 | d''2~ | d''2 |
        e''4 f''4 | g''2_\markup { \italic "cresc." } \bar "|."
      }
    }
    \new Lyrics \lyricsto "tune" { Sing a mer -- ry tune __ to -- geth -- er }
  >>
}
