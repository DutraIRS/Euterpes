\version "2.26.0"
\header { title = "Oboe" tagline = ##f }
\new Staff \relative c'' { \time 4/4 R1*2 | << { \voiceTwo R1 } \new CueVoice { \voiceOne g8^"Flute" a b c d4 c } >> | \new CueVoice { \stemUp b4 a8 b c d e f } | \oneVoice c,2-> d | \grace { d16 e } f2 r | << { \voiceTwo R1 } \new CueVoice { \voiceOne r2 e4^"Horn" g } >> | \acciaccatura c8 c'2 \grace c,16 r2 | e1 \bar "|." }
