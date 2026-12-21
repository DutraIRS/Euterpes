\version "2.24.0"
\paper { indent = 0 tagline = ##f }
\score {
  \new Staff {
    \clef treble \time 3/4
    <c' d' e' g' b'>4. <c' g'>8 <c' g'> <e' g'> |
    <c'' e'' g'' b'' d'''>4. <g' b'>8[ <g' b'> <b' d''>] |
    <c' e'>2.:8 | e'4:16 d'4 f'4 |
  }
}
