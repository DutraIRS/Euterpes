\version "2.24.0"

% Bars that a sign cuts in two: a repeat ending inside a bar, two repeats back to back, a
% double bar with an empty bar after it, and a line that ends inside a bar with no bar line.
% C clefs on the first line, and a clef that changes inside a bar.
% Made with: lilypond -o cuts cuts.ly   (LilyPond 2.26.0)

\header {
  title = "Cuts fixture"
  tagline = ##f
}

\score {
  \new PianoStaff <<
    \new Staff {
      \clef soprano \key g \major \time 3/4
      \partial 4 g'4 \bar ".|:" |
      a'4 b' c'' | d''2 \bar ":|." b'4 | c''4 b' a' | g'2 \bar ":..:" d''4 |
      e''4 d'' c'' | b'2. \bar "||"
      s2 \mark \markup \italic "Da Capo." \bar "||" d''4 |
      c''4 b' a' | g'4 a' \bar "" \break b'4 | a'2. | g'2. \bar "|."
    }
    \new Staff {
      \clef bass \key g \major \time 3/4
      \partial 4 g4 |
      fis4 g a | b8 a \clef treble g' fis' \bar ":|." g'4 | a'4 g' \clef bass fis | g2 b4 |
      c'4 b a | g2.
      s2 b4 |
      a4 g fis | e4 fis g | fis2. | g2. \bar "|."
    }
  >>
}
