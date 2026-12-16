\version "2.24.0"
% How far LilyPond's glyphs reach: the probe behind tests/core/engraving/test_layout_extents.py.
% Run ``lilypond extents.ly``: its standard output has one CLEF line per clef, with the clef's
% glyph, its staff position, and its extent in staff spaces above the middle line, and one GROB
% line per note head and fingering, with the same extent and the digit. A line starts with each
% clef in turn, to print it full size; the others are change clefs.
#(set-global-staff-size 20)
\paper { ragged-right = ##t ragged-bottom = ##t print-page-number = ##f }
\header { tagline = ##f }
#(define (report-clef grob)
   (let* ((st (ly:clef::print grob))
          (x (ly:stencil-extent st X))
          (y (ly:stencil-extent st Y))
          (pos (ly:grob-property grob 'staff-position 0)))
     (format #t "CLEF ~a pos ~a | ~a ~a | ~a ~a~%" (ly:grob-property grob 'glyph-name) pos
             (car x) (cdr x) (+ (car y) (/ pos 2)) (+ (cdr y) (/ pos 2)))
     st))
#(define (report grob)
   (let* ((sys (ly:grob-system grob))
          (staff (ly:grob-object grob 'staff-symbol))
          (e (ly:grob-extent grob sys Y))
          (m (ly:grob-relative-coordinate staff sys Y))
          (text (ly:grob-property grob 'text))
          (glyph (ly:grob-property grob 'glyph-name)))
     (format #t "GROB ~a | ~a ~a | ~a~%" (grob::name grob) (- (car e) m) (- (cdr e) m)
             (if (string? text) text (if (string? glyph) glyph "-")))))
\score {
  \new Staff {
    \override Staff.Clef.stencil = #report-clef
    \override Fingering.after-line-breaking = #report
    \override NoteHead.after-line-breaking = #report
    \clef treble \time 4/4
    g'4-0 g'4-1 g'4-2 g'4-3 |
    g'4-4 g'4-5 g'4-6 g'4-7 |
    g'4-8 g'4-9 g'2 |
    g'1 |
    \clef bass c4 \clef alto c'4 \clef tenor c'4 \clef treble c''4 |
    \break
    \clef bass c4 \clef "treble_8" c'4 \clef "bass_8" c4 \clef percussion c'4 |
    \break
    \clef alto c'4 \clef "treble^8" c''4 \clef "bass^8" c4 \clef treble c''4 |
    \break
    \clef tenor c'4 \clef percussion c'4 r2 |
  }
  \layout { \context { \Score \omit BarNumber } }
}
