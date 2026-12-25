% F229
\version "2.24.0"
\score { { c''1 \cadenzaOn \stopStaff s4 \bar "" \startStaff \cadenzaOff \set Staff.forceClef = ##t \clef treble d''1 } }

\score { { c''1 \once \omit Staff.Clef \clef bass c1 } }
