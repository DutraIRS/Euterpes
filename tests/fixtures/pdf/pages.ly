\version "2.24.0"
#(set-global-staff-size 18)
\paper {
  #(set-paper-size "a5")
  indent = 10\mm
  left-margin = 12\mm
  right-margin = 12\mm
  top-margin = 8\mm
  tagline = ##f
}
\score {
  \new Staff {
    \clef treble \time 4/4
    c'4 d'4 e'4 f'4 | g'1 | \break
    a'4 b'4 c''4 d''4 | e''2 d''2 | c''1 | \pageBreak
    b'4 a'4 g'4 f'4 | e'1 \bar "|."
  }
}
