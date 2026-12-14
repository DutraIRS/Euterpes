\version "2.24.0"
% Where LilyPond puts fingerings: the probe behind tests/core/engraving/test_fingering_heights.py.
% Run ``lilypond fingerings.ly``: its standard output has one GROB line per fingering, staccato,
% stem and beam, with the grob's extent in staff spaces above the middle line, its text (the
% digit) and its direction. Each bar is one case, in the order of the test's table.
#(set-global-staff-size 20)
\paper { ragged-right = ##t ragged-bottom = ##t print-page-number = ##f }
\header { tagline = ##f }
#(define (report grob)
   (let* ((sys (ly:grob-system grob))
          (staff (ly:grob-object grob 'staff-symbol))
          (e (ly:grob-extent grob sys Y))
          (m (ly:grob-relative-coordinate staff sys Y))
          (text (ly:grob-property grob 'text)))
     (format #t "GROB ~a | ~a ~a | ~a ~a~%" (grob::name grob) (- (car e) m) (- (cdr e) m)
             (if (string? text) text "-") (ly:grob-property grob 'direction))))
\score {
  \new Staff {
    \override Fingering.after-line-breaking = #report
    \override Script.after-line-breaking = #report
    \override Stem.after-line-breaking = #report
    \override Beam.after-line-breaking = #report
    \autoBeamOff
    \clef treble \time 4/4
    \stemUp g'4-5 r2. |
    \stemUp e''4-5 r2. |
    \stemDown g'4_5 r2. |
    \stemDown c''4_5 r2. |
    \stemUp g'8-5 r8 r2. |
    \stemUp e''8-5 r8 r2. |
    \stemDown g'8_5 r8 r2. |
    \stemDown c''8_5 r8 r2. |
    \stemDown g'16_5 r16 r8 r2. |
    \stemDown c''32_5 r32 r16 r8 r2. |
    \stemUp g'16[-5 g'-5 g'-5 g'-5] r2. |
    \stemUp e''16[-5 e''-5 e''-5 e''-5] r2. |
    \stemDown c''16[_5 c''_5 c''_5 c''_5] r2. |
    \stemDown g'16[_5 g'_5 g'_5 g'_5] r2. |
    \stemDown a''4-5 r2. |
    \stemUp d'4_5 r2. |
    \stemNeutral <c'^5 e'^3 g'^1>4 r2. |
    <c'_5 e'_3 g'_1>4 r2. |
    \stemUp g4-._5 r2. |
  }
  \layout { \context { \Score \omit BarNumber } }
}
