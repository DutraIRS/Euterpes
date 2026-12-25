\version "2.24.0"

% A born-digital page for the tests of euterpes/adapters/pdf_glyphs.py.
% Made with: lilypond -o glyphs glyphs.ly   (LilyPond 2.26.0)

\header {
  title = "Fixture"
  composer = "Nobody"
  tagline = ##f
}

\score {
  \new Staff {
    \clef treble \key g \major \time 2/4
    g'8-. a'8 b'4 | cis''4\f d''4( | e''2) | r4 g'4 \bar "|."
  }
}
