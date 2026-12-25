% F064: Fingering.add-stem-support = ##f on a beamed chord.
\version "2.24.0"
\new Staff {
  \override Fingering.add-stem-support = ##f
  <c'-1 e'-3>8 <d'-1 f'-3> <e'-1 g'-3> <f'-1 a'-3>
}
