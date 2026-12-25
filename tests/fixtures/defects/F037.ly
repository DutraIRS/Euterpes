% F037: \euterpes-bars edges in staff spaces are drawn at one staff space per unit.
\version "2.24.0"
euterpes-bars =
#(define-void-function (edges) (string?)
   "Euterpes' own: where the bar lines of the line beginning here stand. LilyPond does nothing."
   #t)
\new Staff { \euterpes-bars "30 60" c''4 d'' e'' f'' | g''1 | }
