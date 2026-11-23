# Import and export

## Import

*File ▸ Import…* (**Ctrl+I**) or **Import** in the toolbar. The result opens as a **new, unsaved score**, as LilyPond text. Save it to keep it. If the score you have open has unsaved changes, Euterpes asks first.

| You bring in | File types | Notes |
|---|---|---|
| MusicXML | `.musicxml`, `.xml`, `.mxl` (compressed) | Read directly. |
| MIDI | `.mid`, `.midi` | Notated by quantising to a grid: chords, rests, ties across bar lines. |
| LaTeX | `.tex`, `.lytex` | The LilyPond inside the document. If it holds several pieces, Euterpes asks *Which one?* |
| A scan or picture of printed music | `.pdf`, `.png`, `.jpg`, `.jpeg`, `.tif`, `.tiff`, `.svg` | Read by [Audiveris](https://audiveris.github.io/audiveris/). |

### Scans and Audiveris

Reading printed music needs **Audiveris**, a free program that runs on this computer. Euterpes does not install it. Without it, importing a scan shows a window with **Get Audiveris**; install it and import the page again. The work happens in the background, with a progress window. Nothing is uploaded.

Recognition is never perfect. Read the result against the page, fix what is wrong in the text (see [Writing music](writing.md)), and play it to hear errors.

### Record into notation

You can also play a piece in. See [Recording into notation](recording.md).

## Export

Click **Export** in the toolbar, or open *File ▸ Export*. Euterpes writes the file only where you choose.

| Menu entry | You get |
|---|---|
| Export as PDF | The score, engraved by Euterpes' own engraver, on the paper chosen in Options. |
| Export as a PNG picture | The same, as a picture. |
| Export as an SVG picture | The same, as a scalable drawing. |
| Export as MIDI | The performance as a Standard MIDI File, with the score's tempo marks and time signatures, so another program (or Euterpes, importing it back) finds the metre and the written lengths. |
| Export as WAV | The performance as 16-bit audio. |
| Export as MP3 | The performance as mono 192 kbit/s, 44.1 kHz MP3. |
| Export as MusicXML | The score for other notation programs. |
| Save a copy as LilyPond | The text as it is. |

When LilyPond is installed, there are also *Export as PDF/PNG/SVG with LilyPond* and a print preview. See [LilyPond engraving](lilypond.md).

### Audio

WAV and MP3 are rendered in the background, with a progress note, using the built-in synthesiser or the [soundfont](playback.md#your-own-soundfont) you chose. MP3 is encoded by LAME through `lameenc`, which ships with the program (LGPL, listed in `THIRD_PARTY_NOTICES.md`); if it is missing, the menu entry says so.

### MusicXML

The export holds notes, ties, chords, tuplets, grace notes, voices, piano staves, keys, clefs, metres, tempo, dynamics, articulations, slurs and bar lines. Reading the file back gives the same notes.

### From scripts

The same exports, and imports, work without a window: see [Command line](command-line.md).
