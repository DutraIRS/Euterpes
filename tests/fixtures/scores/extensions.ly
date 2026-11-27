\version "2.24.0"

% The block Euterpes owns: no-op functions with plain-string arguments (ADR 10).
euterpes-note =
#(define-void-function (text) (string?)
   "Euterpes' own note about what follows; LilyPond ignores it."
   #t)

euterpes-mark =
#(define-music-function (text music) (string? ly:music?)
   "Euterpes' own mark around music; LilyPond keeps the music."
   music)

\header {
  title = "Extensions"
  composer = "Euterpes"
  euterpes-source = "maths/picture.png"
  euterpes-longer-field-name = "kept"
}

\euterpes-note "top level"

\score {
  \new PianoStaff <<
    \new Staff = "right" {
      \clef treble
      \time 4/4
      c'4 \euterpes-note "inside music" d' e' f' |
      \euterpes-mark "around music" { g'4 a' b' c'' } |
    }
    \new Staff = "left" {
      \clef bass
      c4 c c c |
      c c c c |
    }
  >>
}
