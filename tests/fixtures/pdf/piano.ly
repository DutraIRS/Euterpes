\version "2.24.0"

% A born-digital piano page for the tests of euterpes/core/reading.
% Made with: lilypond -o piano piano.ly   (LilyPond 2.26.0)

\header {
  title = "Piano fixture"
  tagline = ##f
}

\score {
  \new PianoStaff <<
    \new Staff {
      \clef treble \key f \major \time 3/4
      <f' a' c''>4 bes'8 a'8 g'4 |
      << { c''2. } \\ { e'4 f'4 g'4 } >> |
      a'4. bes'8 c''16 d''16 e''16 f''16 |
      R2. |
      fis'2 r4 \bar "|."
    }
    \new Staff {
      \clef bass \key f \major \time 3/4
      f2. |
      c4 e4 g4 |
      f,4 r4 <c e g>4 |
      f8 g8 a8 bes8 c'4 |
      d2. \bar "|."
    }
  >>
}
