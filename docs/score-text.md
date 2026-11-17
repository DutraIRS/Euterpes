# Score text and editing

A score is a LilyPond `.ly` text file. Euterpes uses that text as the canonical document and parses a supported subset into its internal score model for display and playback. This avoids maintaining a separate editable score model that can drift from the file.

## Editing model

Open or write the score in the text editor. The live score view reflects the parsed text; it is not an independent notation editor. Saving preserves the text you wrote rather than regenerating the file from the rendered view. If the parser does not understand a construct, its representation in the live view can be incomplete. Keep a source backup before editing important scores.

A minimal score shape is:

```lilypond
\version "2.24.0"
\score {
  \new Staff {
    \time 4/4
    \tempo 4 = 80
    c'4 d' e' f'
  }
  \layout { }
}
```

This illustrates LilyPond notation, not a promise that every command or construct is supported by the current parser. Consult the bundled `euterpes/resources/scores/welcome.ly` for an in-project example.

## Engraving

The built-in score canvas provides the immediate interactive view. When LilyPond is installed, the application can use it for an engraved preview. These are separate renderers: the live canvas favours responsiveness, while LilyPond produces the print-quality result.

## Compatibility and safety

Euterpes does not implement the complete LilyPond language. Complex Scheme, custom engravers, and unsupported commands may not be represented by the live parser. LilyPond source can execute Scheme code when compiled, so do not compile a score from an untrusted source unless you have reviewed it. The current importers and their supported formats are still being developed; check the application and repository tests for the exact behaviour of a checkout.
