% F001: consecutive \score blocks with no \noPageBreak or \pageBreak
\version "2.24.0"
\score { \new Staff { c'1 d'1 } }
\score { \new Staff { e'1 f'1 } }
