\version "2.24.0"

% A part in another key over a piano part: each staff prints its own key signature.
% Made with: lilypond -o staffkeys staffkeys.ly   (LilyPond 2.26.0)

\header {
  title = "Staff keys fixture"
  tagline = ##f
}

\score {
  <<
    \new Staff {
      \clef treble \key f \major \time 2/4
      c''4 bes'4 | a'4 g'4 | f'2 \bar "|."
    }
    \new PianoStaff <<
      \new Staff {
        \clef treble \key es \major \time 2/4
        <g' bes' es''>4 <aes' c'' es''>4 | <g' bes'>4 <g' bes'>4 | <g' bes' es''>2 \bar "|."
      }
      \new Staff {
        \clef bass \key es \major \time 2/4
        es4 bes,4 | aes,4 es4 | es2 \bar "|."
      }
    >>
  >>
}
