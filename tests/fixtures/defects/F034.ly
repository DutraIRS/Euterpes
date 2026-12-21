% F034: with \euterpes-bars the line ends where LilyPond's line ends (paper width minus margins).
\version "2.24.0"
euterpes-bars =
#(define-void-function (edges) (string?)
   "Euterpes' own: where the bar lines of the line beginning here stand. LilyPond does nothing."
   #t)
\paper { paper-width = 210\mm  left-margin = 15\mm  right-margin = 15\mm  indent = 3.3\mm  ragged-right = ##f }
\new PianoStaff <<
  \new Staff { \euterpes-bars "30 400" c''4 d'' e'' f'' | g''1 | }
  \new Staff { \clef bass c4 d e f | g1 | }
>>
