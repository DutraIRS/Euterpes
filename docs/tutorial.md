# Tutorial: your first 30 minutes

A hands-on tour. Each step says what to do and what you should see. Steps marked *optional* need a MIDI keyboard, a microphone or an instrument; skip them if you have none.

Prefer a game? *Help ▸ Orpheus' Journey* teaches the same skills as a short adventure.

## 1. Install and open the first score

1. Download **Euterpes-Setup.exe** from the [latest release](https://github.com/DutraIRS/Euterpes/releases/latest) and run it. On Linux, take one of the Linux packages from the same page; see [Getting started](getting-started.md#install).
2. Start Euterpes.

**You should see** the Write page with the *Epitaph of Seikilos*, the oldest whole song known: LilyPond text on the left, the staff on the right. If a window asks where your library should live, accept the suggestion for now.

![The Write page](../website/assets/screenshots/write-light.png)

## 2. Play it

Press **Ctrl+Space**, or the green Play button at the bottom left.

**You should see** a cursor move across the staff as the music sounds. Press **Ctrl+Space** again to pause and **Ctrl+.** to stop and go back to the start. While you work on the score, **Space** alone does the same.

Try the **Tempo** box beside Play: 50 plays at half speed. The score is unchanged; only the playback is slower.

## 3. Keep time

Click the **Metronome** button in the bottom bar: the metronome starts ticking. Press Play: it now clicks along with the music. Click the button again to stop it. Its small arrow opens the Metronome page and sets the count-in.

**You should see** a small pendulum swinging on the Metronome button while it ticks, and hear a click on every beat, with an accent on the first beat of each bar.

## 4. Change a note in the text

1. In the text, find a note such as `d4` and change it to `e4`.
2. Stop typing for a moment.

**You should see** the note move on the staff. The score follows the text a moment after you pause.

## 5. Break the text and mend it

Type `zz4` somewhere among the notes.

**You should see** the invalid text underlined. Rest the mouse on it to read what is wrong. The bottom bar counts the problems; click its sign to jump to the next. Delete `zz4` and the line disappears. Everything else keeps playing and drawing: Euterpes keeps what it cannot read, and tells you.

## 6. Click a note

A piece opens in **Read** (**View**, the eye in the *Mouse* group of the Write tab), where a click on a note only sets where Play starts, so that nothing changes by accident. Press **E**, or **Edit**, the pencil under it, to switch to **Edit**. Then click a notehead on the staff.

**You should see** the note highlighted and its text selected in the editor. It works the other way too: move the text cursor and the matching note lights up.

## 7. Drag a note

In Edit, choose **Move**, the hand on the Write tab. Press on a notehead and drag it up or down.

**You should see** a ghost of the note step along the staff. Let go: the text changes (a different letter or octave), and **Ctrl+Z** puts it back in one step. No other note in the file changes.

## 8. Use the palette

Click a symbol in the ribbon above the staff to arm it: a different note value (on the Notes tab), a rest, a dot, a sharp, a staccato dot (Marks), *mf*. It stays pressed, the pointer carries it over the score, and the bottom bar says what is armed. Then click each note it goes on, or drag the symbol onto a note. The same symbol again, **Esc** or a right-click puts it down. With nothing in hand, a right-click opens a menu of what can be done there.

With a note value armed, click an empty place on the staff to write a note there.

**You should see** the text change to match. Try the keyboard too: with a note selected, **Up** and **Down** move it a step, **Ctrl+Up** an octave, **3** makes it a quarter note, **.** adds a dot, **+** a sharp, **Delete** makes it a rest. The letters **A** to **D**, **F** and **G** add a note after it (**E** switches between Read and Edit). See [Writing music](writing.md).

## 9. Select, copy and transpose

1. Drag a rectangle over several notes on the staff. (Shift or Ctrl and click adds or removes one; **Ctrl+A** selects all.)
2. Press **Ctrl+C**, click a note further on and press **Ctrl+V**.
3. Choose *Edit ▸ Transpose…*, pick *By an interval*, *Up*, *Major second*, and apply it to *The selected notes*.

**You should see** the copy pasted after the note you clicked, and the selected notes a tone higher. Each action is one step for Undo.

## 10. Hide the text

Press **Ctrl+T**, click the tab on the divide between the text and the score, or press **Text** on the View tab.

**You should see** the text slide away to the left and the score take the whole page. Press **Ctrl+T** again to bring it back as you left it.

## 11. Save and export

Press **Ctrl+S** and give the score a name. Then click **Export**, at the far right of the ribbon.

**You should see** a menu: PDF, PNG, JPEG, SVG, MIDI, WAV, FLAC, MP3, Ogg Vorbis, MusicXML and a copy as LilyPond. Choose *Export as PDF* and open the file.

## 12. Practice

Open **Practice** (**Ctrl+2**). In the ribbon choose your part, for example *Right hand*, leave **Setup** on *On-screen and computer keys* and press **Start practicing**.

![The Practice page](../website/assets/screenshots/practice-light.png)

Play the highlighted note on the on-screen keys (or the computer's A, S, D, F… row). In *Wait for me* the music holds until you play the right note.

**You should see** the music stop at each note and go on when you play it. When you finish, a summary shows how many notes you found and how many were on time. With a MIDI keyboard, press **Setup** and choose it under *Input*.

## 13. Loop a hard bar

Hold **Alt** and drag across two or three bars of the score, then press the Loop button in the bottom bar. Tick *Start slower, then speed up* to begin at 60 per cent and gain 10 per cent each pass.

**You should see** the bars shaded and the music return to their start each time. See [Practicing](practice.md).

## 14. Tune an instrument (optional)

Open **Tuner** (**Ctrl+3**). Choose an instrument, for example *Violin*, and press **Long tone** for a string's note to tune to. Or press **Listen** and play a string.

![The Tuner page](../website/assets/screenshots/tuner-light.png)

**You should see** a needle that centers when the string is in tune, with the note's name and the cents above or below.

## 15. Look around

- **Metronome** (**Ctrl+4**): a stand-alone click with tap tempo.
- **Library** (**Ctrl+5**): the pieces you keep. *Open this piece* opens one.
- **Rhythm**, **Sight-reading** and **Dictation**, the tabs beside Practice on the Practice page: play a rhythm in time, play a few bars at sight, or write down a melody you hear. See [Practicing](practice.md).
- *View ▸ Theme of the program*: try Dark or Sepia.

## What next?

- [Writing music](writing.md) for everything the staff editor can do.
- [Import and export](import-export.md) to bring in a MusicXML or MIDI file.
- [Keyboard shortcuts](keyboard-shortcuts.md).
