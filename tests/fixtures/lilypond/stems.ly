\version "2.24.0"
#(set-global-staff-size 20)
\paper { ragged-right = ##t ragged-bottom = ##t print-page-number = ##f }
\header { tagline = ##f }
#(define (report-stem grob)
   (let* ((heads (ly:grob-object grob 'note-heads)))
     (if (and (ly:grob-array? heads) (> (ly:grob-array-length heads) 0))
         (format #t "STEM ~a ~a ~a ~a ~a ~a~%"
                 (ly:grob-property (ly:grob-array-ref heads 0) 'staff-position)
                 (ly:grob-property grob 'direction)
                 (ly:grob-property grob 'duration-log)
                 (ly:grob-property grob 'stem-begin-position)
                 (ly:grob-property grob 'length)
                 (ly:grob-property grob 'stem-end-position)))))
\score {
  \new Staff {
    \clef treble \time 4/4 \autoBeamOff
    \omit Staff.TimeSignature
    \override Stem.after-line-breaking = #report-stem
  \stemUp c'4 c'8 c'16 c'32 r32 r16 r8 r16 r4 |
  \stemUp d'4 d'8 d'16 d'32 r32 r16 r8 r16 r4 |
  \stemUp e'4 e'8 e'16 e'32 r32 r16 r8 r16 r4 |
  \stemUp f'4 f'8 f'16 f'32 r32 r16 r8 r16 r4 |
  \stemUp g'4 g'8 g'16 g'32 r32 r16 r8 r16 r4 | \break
  \stemUp a'4 a'8 a'16 a'32 r32 r16 r8 r16 r4 |
  \stemUp b'4 b'8 b'16 b'32 r32 r16 r8 r16 r4 |
  \stemUp c''4 c''8 c''16 c''32 r32 r16 r8 r16 r4 |
  \stemUp d''4 d''8 d''16 d''32 r32 r16 r8 r16 r4 |
  \stemUp e''4 e''8 e''16 e''32 r32 r16 r8 r16 r4 | \break
  \stemUp f''4 f''8 f''16 f''32 r32 r16 r8 r16 r4 |
  \stemUp g''4 g''8 g''16 g''32 r32 r16 r8 r16 r4 |
  \stemUp a''4 a''8 a''16 a''32 r32 r16 r8 r16 r4 |
  \stemUp b''4 b''8 b''16 b''32 r32 r16 r8 r16 r4 |
  \stemUp c'''4 c'''8 c'''16 c'''32 r32 r16 r8 r16 r4 | \break
  \stemDown c'4 c'8 c'16 c'32 r32 r16 r8 r16 r4 |
  \stemDown d'4 d'8 d'16 d'32 r32 r16 r8 r16 r4 |
  \stemDown e'4 e'8 e'16 e'32 r32 r16 r8 r16 r4 |
  \stemDown f'4 f'8 f'16 f'32 r32 r16 r8 r16 r4 |
  \stemDown g'4 g'8 g'16 g'32 r32 r16 r8 r16 r4 | \break
  \stemDown a'4 a'8 a'16 a'32 r32 r16 r8 r16 r4 |
  \stemDown b'4 b'8 b'16 b'32 r32 r16 r8 r16 r4 |
  \stemDown c''4 c''8 c''16 c''32 r32 r16 r8 r16 r4 |
  \stemDown d''4 d''8 d''16 d''32 r32 r16 r8 r16 r4 |
  \stemDown e''4 e''8 e''16 e''32 r32 r16 r8 r16 r4 | \break
  \stemDown f''4 f''8 f''16 f''32 r32 r16 r8 r16 r4 |
  \stemDown g''4 g''8 g''16 g''32 r32 r16 r8 r16 r4 |
  \stemDown a''4 a''8 a''16 a''32 r32 r16 r8 r16 r4 |
  \stemDown b''4 b''8 b''16 b''32 r32 r16 r8 r16 r4 |
  \stemDown c'''4 c'''8 c'''16 c'''32 r32 r16 r8 r16 r4 | \break
  }
  \layout { \context { \Score \omit BarNumber } }
}
