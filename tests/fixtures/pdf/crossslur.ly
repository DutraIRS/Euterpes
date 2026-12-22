\version "2.24.0"

% Slurs that cross from one staff to the other, a voice changing staff.
% Made with: lilypond -o crossslur crossslur.ly   (LilyPond 2.26.0)

\header {
  title = "Cross-staff slur fixture"
  tagline = ##f
}

\score {
  \new PianoStaff <<
    \new Staff = "up" {
      \clef treble \time 3/4
      g''2. | g''2. | g''2. \bar "|."
    }
    \new Staff = "down" {
      \clef bass \time 3/4
      c16( g c' \change Staff = "up" e' g'4) r4 |
      \change Staff = "down" c16( g c' \change Staff = "up" e' g'4) r4 |
      \change Staff = "down" c16( g c' \change Staff = "up" e' g'4) r4 \bar "|."
    }
  >>
}
