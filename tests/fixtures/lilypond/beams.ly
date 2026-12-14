\version "2.24.0"
#(set-global-staff-size 20)
\paper {
  paper-width = 210\mm
  paper-height = 297\mm
  top-margin = 10\mm
  bottom-margin = 10\mm
  left-margin = 15\mm
  right-margin = 15\mm
  indent = 0\mm
  ragged-right = ##t
  ragged-bottom = ##t
  ragged-last-bottom = ##t
  print-page-number = ##f
  system-system-spacing = #'((basic-distance . 22) (minimum-distance . 22) (padding . 0) (stretchability . 0))
}
\header { tagline = ##f }
#(define (report-beam grob)
   (let* ((pos (ly:grob-property grob 'positions))
          (stems (ly:grob-object grob 'stems))
          (n (ly:grob-array-length stems))
          (first (ly:grob-array-ref stems 0))
          (sys (ly:grob-system grob))
          (xs (map (lambda (i) (ly:grob-relative-coordinate (ly:grob-array-ref stems i) sys X))
                   (iota n)))
          (xp (ly:grob-property grob 'X-positions)))
     (format #t "BEAM ~a ~a ~a ~a | ~a ~a | ~a~%" (car pos) (cdr pos) n
             (ly:grob-property first 'direction)
             (car xp) (cdr xp)
             (string-join (map (lambda (x) (number->string x)) xs) " "))))
\score {
  \new Staff {
    \clef treble \time 2/4
    \omit Staff.TimeSignature
    \override Beam.after-line-breaking = #report-beam
  \stemUp c'8[ c' c' c'] |
  \stemUp d'8[ d' d' d'] |
  \stemUp e'8[ e' e' e'] |
  \stemUp f'8[ f' f' f'] |
  \stemUp g'8[ g' g' g'] |
  \stemUp a'8[ a' a' a'] | \break
  \stemUp b'8[ b' b' b'] |
  \stemUp c''8[ c'' c'' c''] |
  \stemUp d''8[ d'' d'' d''] |
  \stemUp e''8[ e'' e'' e''] |
  \stemUp f''8[ f'' f'' f''] |
  \stemUp g''8[ g'' g'' g''] | \break
  \stemUp a''8[ a'' a'' a''] |
  \stemUp b''8[ b'' b'' b''] |
  \stemUp c'''8[ c''' c''' c'''] |
  \stemUp c'16[ c' c' c' c' c' c' c'] |
  \stemUp d'16[ d' d' d' d' d' d' d'] |
  \stemUp e'16[ e' e' e' e' e' e' e'] | \break
  \stemUp f'16[ f' f' f' f' f' f' f'] |
  \stemUp g'16[ g' g' g' g' g' g' g'] |
  \stemUp a'16[ a' a' a' a' a' a' a'] |
  \stemUp b'16[ b' b' b' b' b' b' b'] |
  \stemUp c''16[ c'' c'' c'' c'' c'' c'' c''] |
  \stemUp d''16[ d'' d'' d'' d'' d'' d'' d''] | \break
  \stemUp e''16[ e'' e'' e'' e'' e'' e'' e''] |
  \stemUp f''16[ f'' f'' f'' f'' f'' f'' f''] |
  \stemUp g''16[ g'' g'' g'' g'' g'' g'' g''] |
  \stemUp a''16[ a'' a'' a'' a'' a'' a'' a''] |
  \stemUp b''16[ b'' b'' b'' b'' b'' b'' b''] |
  \stemUp c'''16[ c''' c''' c''' c''' c''' c''' c'''] | \break
  \stemUp c'32[ c' c' c' c' c' c' c' c' c' c' c' c' c' c' c'] |
  \stemUp d'32[ d' d' d' d' d' d' d' d' d' d' d' d' d' d' d'] |
  \stemUp e'32[ e' e' e' e' e' e' e' e' e' e' e' e' e' e' e'] |
  \stemUp f'32[ f' f' f' f' f' f' f' f' f' f' f' f' f' f' f'] |
  \stemUp g'32[ g' g' g' g' g' g' g' g' g' g' g' g' g' g' g'] |
  \stemUp a'32[ a' a' a' a' a' a' a' a' a' a' a' a' a' a' a'] | \break
  \stemUp b'32[ b' b' b' b' b' b' b' b' b' b' b' b' b' b' b'] |
  \stemUp c''32[ c'' c'' c'' c'' c'' c'' c'' c'' c'' c'' c'' c'' c'' c'' c''] |
  \stemUp d''32[ d'' d'' d'' d'' d'' d'' d'' d'' d'' d'' d'' d'' d'' d'' d''] |
  \stemUp e''32[ e'' e'' e'' e'' e'' e'' e'' e'' e'' e'' e'' e'' e'' e'' e''] |
  \stemUp f''32[ f'' f'' f'' f'' f'' f'' f'' f'' f'' f'' f'' f'' f'' f'' f''] |
  \stemUp g''32[ g'' g'' g'' g'' g'' g'' g'' g'' g'' g'' g'' g'' g'' g'' g''] | \break
  \stemUp a''32[ a'' a'' a'' a'' a'' a'' a'' a'' a'' a'' a'' a'' a'' a'' a''] |
  \stemUp b''32[ b'' b'' b'' b'' b'' b'' b'' b'' b'' b'' b'' b'' b'' b'' b''] |
  \stemUp c'''32[ c''' c''' c''' c''' c''' c''' c''' c''' c''' c''' c''' c''' c''' c''' c'''] |
  \stemUp c'16[ d' e' f' g' a' b' c''] |
  \stemUp c''16[ b' a' g' f' e' d' c'] |
  \stemUp e'16[ f' g' a' b' c'' d'' e''] | \break
  \stemUp e''16[ d'' c'' b' a' g' f' e'] |
  \stemUp g'16[ a' b' c'' d'' e'' f'' g''] |
  \stemUp g''16[ f'' e'' d'' c'' b' a' g'] |
  \stemUp b'16[ c'' d'' e'' f'' g'' a'' b''] |
  \stemUp b''16[ a'' g'' f'' e'' d'' c'' b'] |
  \stemUp c'16[ e' f' g' a' g' f' e'] | \break
  \stemUp e'16[ f' g' a' g' f' e' c'] |
  \stemUp e'16[ g' a' b' c'' b' a' g'] |
  \stemUp g'16[ a' b' c'' b' a' g' e'] |
  \stemUp g'16[ b' c'' d'' e'' d'' c'' b'] |
  \stemUp b'16[ c'' d'' e'' d'' c'' b' g'] |
  \stemUp b'16[ d'' e'' f'' g'' f'' e'' d''] | \break
  \stemUp d''16[ e'' f'' g'' f'' e'' d'' b'] |
  \stemUp c'8[ e' c' e'] |
  \stemUp c'8[ g' c' g'] |
  \stemUp g'8[ b' g' b'] |
  \stemUp g'8[ d'' g' d''] |
  \stemUp d''8[ f'' d'' f''] | \break
  \stemUp d''8[ a'' d'' a''] |
  \stemDown c'8[ c' c' c'] |
  \stemDown d'8[ d' d' d'] |
  \stemDown e'8[ e' e' e'] |
  \stemDown f'8[ f' f' f'] |
  \stemDown g'8[ g' g' g'] | \break
  \stemDown a'8[ a' a' a'] |
  \stemDown b'8[ b' b' b'] |
  \stemDown c''8[ c'' c'' c''] |
  \stemDown d''8[ d'' d'' d''] |
  \stemDown e''8[ e'' e'' e''] |
  \stemDown f''8[ f'' f'' f''] | \break
  \stemDown g''8[ g'' g'' g''] |
  \stemDown a''8[ a'' a'' a''] |
  \stemDown b''8[ b'' b'' b''] |
  \stemDown c'''8[ c''' c''' c'''] |
  \stemDown c'16[ c' c' c' c' c' c' c'] |
  \stemDown d'16[ d' d' d' d' d' d' d'] | \break
  \stemDown e'16[ e' e' e' e' e' e' e'] |
  \stemDown f'16[ f' f' f' f' f' f' f'] |
  \stemDown g'16[ g' g' g' g' g' g' g'] |
  \stemDown a'16[ a' a' a' a' a' a' a'] |
  \stemDown b'16[ b' b' b' b' b' b' b'] |
  \stemDown c''16[ c'' c'' c'' c'' c'' c'' c''] | \break
  \stemDown d''16[ d'' d'' d'' d'' d'' d'' d''] |
  \stemDown e''16[ e'' e'' e'' e'' e'' e'' e''] |
  \stemDown f''16[ f'' f'' f'' f'' f'' f'' f''] |
  \stemDown g''16[ g'' g'' g'' g'' g'' g'' g''] |
  \stemDown a''16[ a'' a'' a'' a'' a'' a'' a''] |
  \stemDown b''16[ b'' b'' b'' b'' b'' b'' b''] | \break
  \stemDown c'''16[ c''' c''' c''' c''' c''' c''' c'''] |
  \stemDown c'32[ c' c' c' c' c' c' c' c' c' c' c' c' c' c' c'] |
  \stemDown d'32[ d' d' d' d' d' d' d' d' d' d' d' d' d' d' d'] |
  \stemDown e'32[ e' e' e' e' e' e' e' e' e' e' e' e' e' e' e'] |
  \stemDown f'32[ f' f' f' f' f' f' f' f' f' f' f' f' f' f' f'] |
  \stemDown g'32[ g' g' g' g' g' g' g' g' g' g' g' g' g' g' g'] | \break
  \stemDown a'32[ a' a' a' a' a' a' a' a' a' a' a' a' a' a' a'] |
  \stemDown b'32[ b' b' b' b' b' b' b' b' b' b' b' b' b' b' b'] |
  \stemDown c''32[ c'' c'' c'' c'' c'' c'' c'' c'' c'' c'' c'' c'' c'' c'' c''] |
  \stemDown d''32[ d'' d'' d'' d'' d'' d'' d'' d'' d'' d'' d'' d'' d'' d'' d''] |
  \stemDown e''32[ e'' e'' e'' e'' e'' e'' e'' e'' e'' e'' e'' e'' e'' e'' e''] |
  \stemDown f''32[ f'' f'' f'' f'' f'' f'' f'' f'' f'' f'' f'' f'' f'' f'' f''] | \break
  \stemDown g''32[ g'' g'' g'' g'' g'' g'' g'' g'' g'' g'' g'' g'' g'' g'' g''] |
  \stemDown a''32[ a'' a'' a'' a'' a'' a'' a'' a'' a'' a'' a'' a'' a'' a'' a''] |
  \stemDown b''32[ b'' b'' b'' b'' b'' b'' b'' b'' b'' b'' b'' b'' b'' b'' b''] |
  \stemDown c'''32[ c''' c''' c''' c''' c''' c''' c''' c''' c''' c''' c''' c''' c''' c''' c'''] |
  \stemDown c'16[ d' e' f' g' a' b' c''] |
  \stemDown c''16[ b' a' g' f' e' d' c'] | \break
  \stemDown e'16[ f' g' a' b' c'' d'' e''] |
  \stemDown e''16[ d'' c'' b' a' g' f' e'] |
  \stemDown g'16[ a' b' c'' d'' e'' f'' g''] |
  \stemDown g''16[ f'' e'' d'' c'' b' a' g'] |
  \stemDown b'16[ c'' d'' e'' f'' g'' a'' b''] |
  \stemDown b''16[ a'' g'' f'' e'' d'' c'' b'] | \break
  \stemDown c'16[ e' f' g' a' g' f' e'] |
  \stemDown e'16[ f' g' a' g' f' e' c'] |
  \stemDown e'16[ g' a' b' c'' b' a' g'] |
  \stemDown g'16[ a' b' c'' b' a' g' e'] |
  \stemDown g'16[ b' c'' d'' e'' d'' c'' b'] |
  \stemDown b'16[ c'' d'' e'' d'' c'' b' g'] | \break
  \stemDown b'16[ d'' e'' f'' g'' f'' e'' d''] |
  \stemDown d''16[ e'' f'' g'' f'' e'' d'' b'] |
  \stemDown c'8[ e' c' e'] |
  \stemDown c'8[ g' c' g'] |
  \stemDown g'8[ b' g' b'] |
  \stemDown g'8[ d'' g' d''] | \break
  \stemDown d''8[ f'' d'' f''] |
  \stemDown d''8[ a'' d'' a''] |
  }
  \layout { \context { \Score \omit BarNumber } }
}
