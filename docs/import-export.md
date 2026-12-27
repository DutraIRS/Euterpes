# Import and export

## Import

*File ▸ Import…* (**Ctrl+I**) or **Import** in the toolbar. The result opens as a **new, unsaved score**, as LilyPond text. Save it to keep it. If the score you have open has unsaved changes, Euterpes asks first.

You can also drag a file from Explorer or a file manager onto the window: a LilyPond file opens, and any other file in the table below is imported.

| You bring in | File types | Notes |
|---|---|---|
| MusicXML | `.musicxml`, `.xml`, `.mxl` (compressed) | Read directly. |
| MEI | `.mei`, or `.xml` | The staves, notes, chords, rests, accidentals, ties, slurs, tuplets, keys, clefs, metres, tempo, dynamics, hairpins, articulations, words, lyrics, repeats and endings. Each `mdiv` is a piece of its own. |
| ABC | `.abc` | Every tune of a tunebook: titles, composer, metre, unit length, tempo, key and mode, notes, broken rhythm, chords, ties, slurs, tuplets, grace notes, decorations, repeats with numbered endings, lyrics (`w:`) and voices (`V:`), each voice on a staff of its own. Chord symbols and voice overlays (`&`) are left out. If the file holds several tunes, Euterpes asks *Which one?* |
| MIDI | `.mid`, `.midi` | Notated by quantising to a grid: chords, rests, ties across bar lines. |
| LilyPond | `.ly`, `.ily` | The file's own text, unchanged. It must be UTF-8. |
| LaTeX | `.tex`, `.lytex` | The LilyPond inside the document. If it holds several pieces, Euterpes asks *Which one?* |
| A PDF made by a music program | `.pdf` | Read from its own signs, in seconds, when it was made by LilyPond, by Sibelius or by Euterpes. A PDF that prints several parts one after another, each under the title, asks *Which one?* Others are read as scans. |
| A scan or picture of printed music | `.pdf`, `.png`, `.jpg`, `.jpeg`, `.tif`, `.tiff`, `.svg` | Read by [homr](https://github.com/liebharc/homr). |
| A recording | `.wav`, `.mp3`, `.flac`, `.ogg` | One voice written down; see [Recordings](#recordings-experimental). |

An exported file can carry the score text for reopening: see [A copy of the score in every file](#a-copy-of-the-score-in-every-file). Separate annotations are not included in that copy.

### Scans and homr (experimental)

Printed music is read by **homr**, a free program (AGPL) that comes with Euterpes with the models it reads with: there is nothing to install, and nothing is uploaded. It reads the notes and the marks. A text reader that comes with it too (RapidOCR, Apache 2.0, with its models, also nothing to install and nothing uploaded) reads the words over the first staff of the first page: the title, the composer, a catalogue number, a subtitle and the tempo word (*Allegretto*). On every page it also reads the words written over, under and between the staves (*dolce*, *cresc.*, *poco rit.*, *a tempo*) and sets each at the note where it begins. Euterpes also finds the hairpins, crescendo and decrescendo, and sets each from the note where it begins to the note where it ends, across a line break as well. It reads the sustain pedal too: *Ped.* where it goes down and the star where it comes up. And it reads the fingerings, the digits set over and under the notes, and gives each to its note, above or below it; a bar number or a page number is not taken for one. The sentences printed under the music, its footnotes, are set after it as text, and an instruction printed above the first staff before it: both are `\markup` blocks in the file, outside the `\score`, as LilyPond prints them. The page's footer, the copyright line and the plate number, is left out. A page of a method book that ends one exercise and begins the next is read as two scores, one after the other in the file as a book prints them, the new exercise's number and its instruction set between them as `\markup` blocks, the number in bold and centred, the instruction justified; the second score carries the key, time and clefs in force, and its first line stands where the page has it. The lines of the page are kept: each line of music after the first begins with a `\break`, and each page after the first with a `\pageBreak`, so the score is laid out as the page was. The kinds of bar line are read from the page too: a double bar, a final bar and a repeat's bar lines with their dots, each written where a bar ends at it; homr reads the repeats, and misses most double bars. The page's layout is read as well: the sheet and the staff size from the picture's resolution (a PDF's pages are drawn at 300 dpi; a picture of your own says its resolution in its file, or has none, and then only the distances on the page are kept), the margins from the staves, where each line stands (`line-break-system-details`, with the distance between the staves of a line) and where its bar lines stand (`\euterpes-bars`, see [score-text.md](score-text.md)), so that the converted score is engraved as the page was. The lyrics and the instrument names are not read from a picture. (Run from the source code, `python tools/fetch_engines.py` fetches the models.)

A window shows how far the reading is. **Continue in the background** moves it to the bottom bar, where you can stop it, and where **Open** waits for you when it is done: your open score is never replaced unasked. A page takes some fifteen to thirty seconds.

From a PDF that holds its words as text, the title, subtitle, composer and catalogue number are read too, and a dashed *cresc.* or *dim.* line that was read as tenuto marks is put back. A part named for a guitar is given a treble clef with a small 8, as guitar music sounds an octave below what is written.

When a page has been read, Euterpes names the bars to compare with it: those where a staff has a moment with neither a note nor a rest, which a printed page never leaves, and those that hold more than the time signature says. Something in them was probably misread; a bar that is not named can still hold a mistake.

The same note in the bottom bar names the pages that gave less than they hold: *No music was read from page 2 of piece.pdf.* for a page that was left out, and *Page 2 of piece.pdf was read only in part: some of its words or signs may be missing.* for a page where a reader of its words or signs broke down.

A PDF is read a page at a time, and the pages that were read are joined: a page homr finds no music on, such as a title page, is left out, and the others are kept. Staccato dots are kept, except a lone dot at either end of a slur, which is the tip of the slur misread as a dot; a fermata under a note stays a fermata.

Recognition is never perfect, least of all on full orchestral pages. Each bar is held to its time signature, so a misread value spoils its own bar and no other: what runs over the bar is left out and what is missing is a rest. Where most bars of a section add up to another metre than the one read, that metre is taken; a page printed without bar lines keeps each printed line whole, without bar lines or time signatures. Read the result against the page, fix what is wrong in the text (see [Writing music](writing.md)), and play it to hear errors.

### Recordings (experimental)

Euterpes listens to the recording, as the tuner listens to the microphone, and writes down the one voice it hears: each note's pitch, where it starts and how long it lasts. The tempo is found from where the notes fall, and the key from the notes; the bars are in 3/4 when the long and loud notes fall every third beat, else in 4/4, counted from the first note (a piece that begins with an upbeat needs its bars moved). A note struck again is told apart from a held one by its attack. It works best on one instrument or one singer at a time; chords and several instruments at once come out as a single line. The first twenty minutes are written down. The work happens on this computer, in the same window as a scan: it shows how much has been listened to, **Continue in the background** moves it to the bottom bar, and **Cancel** stops it. MP3, FLAC and Ogg are decoded by miniaudio, which ships with the program (MIT).

### Record into notation

You can also play a piece in. See [Recording into notation](recording.md).

## Export

Click **Export** in the toolbar, or open *File ▸ Export*. Euterpes writes the file only where you choose.

| Menu entry | You get |
|---|---|
| Export as PDF | The score, engraved by Euterpes' own engraver, on the sheet the file's `\paper` sets, or else the paper chosen in Options. |
| Export as a PNG picture | The same, as a picture. |
| Export as a JPEG picture | The same, as a JPEG picture. |
| Export as an SVG picture | The same, as a scalable drawing. |
| Export as MIDI | The performance as a Standard MIDI File, with the score's tempo marks and time signatures, so another program (or Euterpes, importing it back) finds the metre and the written lengths. |
| Export as WAV | The performance as 16-bit audio. |
| Export as FLAC | The same samples, losslessly compressed to about half the room, by the program's own encoder. |
| Export as MP3 | The performance as mono 192 kbit/s, 44.1 kHz MP3. |
| Export as Ogg Vorbis | The performance as Ogg Vorbis, a small, open format that free players read, at about a sixth of the WAV's size. |
| Export as MusicXML | The score for other notation programs. |
| Save a copy as LilyPond | The text as it is. |

When LilyPond is installed, there are also *Export as PDF/PNG/SVG with LilyPond* and a print preview. See [LilyPond engraving](lilypond.md).

Of a file with several scores (`\book`), the app shows and exports the first;
[`euterpes-cli export`](command-line.md) prints them all to a PDF.

The regular PDF, PNG, JPEG and SVG exports include visible annotations. LilyPond exports and
preview do not; Euterpes warns before leaving annotations out. Other formats and the embedded
score copy do not preserve annotations. Keep the score's `.annotations.json` sidecar to edit
them again. On Android, the warning also distinguishes visible annotations from editable ones;
it can be disabled in export options.

### Audio

WAV, FLAC, MP3 and Ogg Vorbis are rendered in the background, with a progress note, using the built-in synthesizer or the [soundfont](playback.md#your-own-soundfont) you chose. FLAC is written by the program itself (numpy only, 16-bit mono, the samples exactly as the WAV holds them). MP3 is encoded by LAME through `lameenc`, and Ogg Vorbis by libsndfile through `soundfile`; both ship with the program (LGPL, listed in `THIRD_PARTY_NOTICES.md`), and if one is missing, its menu entry says so.

### MusicXML

The export holds notes, ties, chords, tuplets, grace notes, voices, piano staves, keys, clefs, metres, tempo, dynamics, hairpins, articulations, slurs, lyrics, words at notes, the sustain pedal, bar lines, repeats with their volta brackets, the staves' names and every header field. Words set under the music (`\markup` paragraphs) and pictures have no place in MusicXML. Read back by Euterpes, the notes and marks come back as written: a dynamic or hairpin on a spacer rest (`s`, as pianists write them between the notes) comes back on a spacer, and grace notes keep theirs. Repeats come back as `\repeat volta` with their `\alternative` endings, and play as written. From another program, a mark that stands where no note starts is set on a spacer rest.

MIDI holds the notes, the tempo, the metre, the key, the title, each staff's instrument and sound (`midiInstrument`) and the lyrics; not slurs, clefs, tuplets, grace notes or how notes are spelled.

### What each format holds

Before writing a format that cannot hold all of your score, Euterpes lists what it would lose, for this score: the words under the music for MusicXML, the slurs and clefs for MIDI, everything written for a recording. Press **Export** to go on, or **Cancel**. Tick *Do not tell me again* to stop the list; *Options ▸ General ▸ Say what a format cannot hold before exporting to it* brings it back.

### A copy of the score in every file

Each file Euterpes exports also carries your score's LilyPond text, where the format keeps private data and other programs ignore it: an attachment named `score.ly` in a PDF (PDF readers can save it), a text chunk in PNG, comments in JPEG, MusicXML and SVG, an extra track in MIDI, a chunk in WAV, a comment in FLAC and Ogg Vorbis, and a tag in MP3. Import such a file and you get your score back exactly, comments and all, even through a chain of formats (a MIDI exported, opened, exported as MP3 and opened again).

On Android, PDF exports do not carry the embedded score text. The embedded copy on either
platform does not contain annotations.

The copy carries a fingerprint of the rest of the file. If another program changes the file, the copy no longer matches and Euterpes reads the file the ordinary way, so an edit made elsewhere is never undone. Anyone you send the file to receives the copy too; turn it off in *Options ▸ General ▸ Keep a copy of the score inside exported files*, or with `--no-copy` on the command line.

### From scripts

The same exports, and imports, work without a window: see [Command line](command-line.md).
