# Accuracy of the import of printed music, release by release

This page is written by `tools/accuracy/release_record.py` from the records in
`tools/accuracy/releases/`. Do not edit it by hand.

Each release reads the whole benchmark with its own program and publishes what it got, so that
no release reads worse than the one before without everyone seeing it. The benchmark is one
train set, which the work looks at, and one test set, which nobody looks at: no piece of it is
opened, listed or used to choose between two versions, for the reader or for the engraver, and
only its totals are told. Each set has scans of real printed pages, synthetic pieces composed
at random, and PDFs of the Mutopia Project. A synthetic piece and a PDF are read two ways: as a
scan (a picture of each page) and from the PDF's own signs.

A cell is the share in per cent of what the pages print that was read right, rounded down, so
100 means every one. `+3` after it: three more were read that are not on the page. `-`: the
column prints none. Cells under 95 are in bold. The number after a column's name is how many
pieces were scored, of how many where some could not be.

No release has published its numbers yet: the first record is that of the release after
1.4.1.
