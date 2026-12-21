% F115
\version "2.24.0"
\new PianoStaff <<
  \new Staff = "up" { \clef treble c''8 e'' g'' c''' }
  \new Staff = "down" { \clef bass
    \override TextSpanner.style = #'dashed-line
    \override TextSpanner.bound-details.left.text = "dim."
    \change Staff = "up" c''8[\startTextSpan e'' \change Staff = "down" g c] c1\stopTextSpan }
>>
