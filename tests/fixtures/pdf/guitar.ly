\version "2.24.0"
\header { title = "Guitar" }
\score { \new Staff << \clef "treble_8" \time 3/4 \new Voice { \voiceOne e'8-4 d' c'-1 b a-0 g | <c' e' g'>4\arpeggio-1 r8 g'\3 f'\2 e' | d'4^\markup { "CII" } c'2 | <g b d' g'>2.\fermata | \appoggiatura d'16 c'4 b8 c' d' e' | g'2. }
 \new Voice { \voiceTwo a,2.\rightHandFinger #1 | c4 g,2 | d2. | g,2 r4 | c2. | <c e>2.-2 } >> \layout { } }
