% F203: \startGroup ... \stopGroup (Horizontal_bracket_engraver) is not drawn.
\version "2.24.0"
\new Staff \with { \consists "Horizontal_bracket_engraver" } { e'''8\startGroup f''' g''' a'''\stopGroup }
