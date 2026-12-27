# The library

The library is a folder where Euterpes keeps your pieces together, the way Calibre keeps books.

![The Library page](../website/assets/screenshots/library-light.png)

## Choose where it lives

The Windows installer asks on its *Library* page; the suggestion is *Documents\Euterpes\Library*, or the folder you used before. Choose any folder. Installing again keeps the library where it is and adds nothing to it. With the portable zip and on Linux, where no installer asks, Euterpes asks **Where should it live?** the first time instead. You can change it later with **Change library location…** on the Library page; **Choose a library…** appears when there is none yet.

A fresh library is filled with ten pieces to try, sorted into folders by era, then by author (`antiquity/seikilos/seikilos-epitaph/`, `romantic/chopin/…`):

- Seikilos, *The Epitaph of Seikilos*, under *Antiquity* (the score Euterpes opens with, with its drawing of Seikilos)
- Bach, *Polonaise in F major*
- Petzold, *Minuet in G* (its opening eight bars: the score Euterpes used to open with)
- Mozart, *Menuet KV 2*
- Beethoven, *Piano Sonata no. 1, I. Allegro*
- Chopin, *Nocturne op. 9 no. 2*
- Debussy, *Clair de lune*
- Rachmaninoff, *Prelude op. 3 no. 2*
- Beethoven, *Symphony no. 5, I. Allegro con brio*, and *Piano Concerto no. 3, I. Allegro con brio*: whole first movements, full scores of twelve and seventeen staves, with transposing instruments and a sound for each, to try layout and playback on an orchestra. They are typeset from the Mutopia Project's LilyPond sources, which Euterpes opens as they are written.

A library made by an older version is given the pieces that newer versions ship, once each; a piece you remove is not added again.

Setting up and rendering the audio happen in the background, and the page says so while they do.

## Browse and open

Open **Library** (**Ctrl+5**). **Search** above the tree keeps the pieces whose title, composer, catalogue number, year, character, source or folder holds every word you type; capitals and accents do not count. The tree is the library's folder tree, exactly: each folder is a category, each piece a leaf. Folder names are kebab-case on disk and shown in Title Case (`late-romantic` shows as *Late Romantic*); a piece shows its title. Click one to see its composer, catalogue number, year, character, source and licence. When the piece's folder holds a PDF, its pages show beside the details, the first twelve, to scroll through.

## Arrange it

**New category…**, beside *Add a piece…*, makes a category. Right-click the tree for it too, and for **Rename category…** and **Remove category** (only an empty one). On a piece, **Rename piece…** gives it a new title, and its folder and the files named after it (`.ly`, `.pdf`, `.wav`, `.mid`) the name that goes with the title; **Remove piece…** asks first, then moves its folder to the bin, where it can be restored. **Show in folder** opens a piece's or a category's folder in the file manager. Drag a piece or a category onto another category to move it there, or onto the empty space to move it to the top. Each of these does the same to the folders on disk at once, so the library folder and the page never differ. It works the other way too: make, rename, move or delete folders in the file manager, or edit a piece's `metadata.json`, and the page shows the change a moment later. A library made by an older version, with the pieces right under an era's folder, is rearranged by era and author the next time it opens; pieces you placed elsewhere stay where they are.

**Open this piece** opens the piece on the Write page as a **new, unsaved** score. Double-clicking a piece in the tree opens it at once, without going through the button. The library itself is never changed by what you do to the copy. Save it to keep your edits (**Ctrl+S**).

## Add a piece

Press **Add a piece…** on the Library page, or **Ctrl+Shift+I** (*File ▸ Add to library…*), and choose a file to bring in: a LilyPond file, MusicXML, MEI, ABC, MIDI, a LaTeX file, a scan or a recording (see [Import and export](import-export.md)). A LilyPond file comes in as it is written, with the pictures beside it that it names. The score you have open is never touched. Euterpes reads the file and guesses a title and composer. Check them, fill in *Catalogue number*, *Year*, *Character*, *Source*, *Licence* and *Folder* (for example `romantic/chopin`), and confirm. Euterpes then makes the piece's PDF, MIDI and audio.

## What is on disk

Each piece has one folder, named after the piece, holding:

- the LilyPond source (`.ly`),
- its MIDI file,
- its engraved PDF,
- its audio (WAV: a piece you add plays in the soundfont chosen in Options; the pieces that ship with Euterpes, and audio rendered again, use the built-in synthesizer),
- `metadata.json`.

Folders above a piece's own are yours to arrange by composer, era or anything else, as deep as you like, from the page or in your file manager. A folder with a `metadata.json` is a piece. You can copy, back up or sync the library folder like any other.

A library whose audio was made by an older version is rendered again once, in the background.

The pieces that ship with Euterpes are public domain or under Creative Commons Attribution-ShareAlike licences; each shows its source and licence in its details.
