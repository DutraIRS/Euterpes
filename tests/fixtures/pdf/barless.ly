\version "2.24.0"

% A time signature and no bar lines: the bars are where the metre puts them.
% Made with: lilypond -o barless barless.ly   (LilyPond 2.26.0)

\header {
  title = "Barless fixture"
  tagline = ##f
}

\score {
  \new PianoStaff <<
    \new Staff {
      \time 3/4 c''4 d'' e'' | f''2 g''4 | a''8 g'' f'' e'' d''4 | cis''2. \break
      d''4 e'' f'' | g''2. | a''8 b'' c''' b'' a''4 | g''2 r4 |
    }
    \new Staff {
      \clef bass \time 3/4 c4 g c' | f2 c4 | d4 a, d | a,2. \break
      d4 a, d | g,2 g4 | f4 c f | c2 r4 |
    }
  >>
  \layout {
    \context { \Score \hide BarLine \hide SpanBar }
  }
}
