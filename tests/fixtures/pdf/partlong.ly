\version "2.26.0"
\header { title = "Ouvertüre" instrument = "Horn in F" composer = "A. Nemo" tagline = ##f }
\layout { indent = 0 }
\new Staff \compressMMRests { \time 4/4 \key c \major \transposition f \tempo "Allegro" \set Score.rehearsalMarkFormatter = #format-mark-box-alphabet
 R1*24 | g'4\ff g' g'8 g' g'4 | c''1->~ | c''2 r | \mark \default R1*16 \bar "||" \time 3/4 R2.*11 | \clef bass c'2.\pp~ | c'2.\fermata | \clef treble \mark \default \time 4/4 \tempo "Più mosso" R1*31 | e''2\< d'' | c''1\! | \mark \default R1*102 | c''4\f r r2 | R1 \bar "|." }
