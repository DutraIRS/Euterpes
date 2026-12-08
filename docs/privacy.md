# Privacy

## What leaves your computer

**Nothing, apart from one small update check and the downloads you ask for.** Euterpes has no accounts, no telemetry and no ads, and it loads nothing from the internet while you work. These are all the network requests it can make:

| When | Euterpes contacts | What is sent |
|---|---|---|
| About 4 seconds after it starts (can be turned off) | `https://dutrairs.github.io/Euterpes/version.json` | One HTTPS request for that file, with the header `User-Agent: Euterpes/<version>`. No scores, settings or identifiers. Failures are silent. |
| You click a web link, **Donate**, *Help ▸ Documentation*, or the update notice's **Download** | Your web browser opens the page | Nothing from Euterpes. |
| You choose **Report on GitHub…** in the error window | Your web browser opens a new, empty issue form with a title | Nothing until you paste the report and submit it yourself. |
| While installing, if you chose a soundfont on the installer's Sound page | GitHub, or the MuseScore mirror at OSU Open Source Lab for the best one | One HTTPS download of that file. Nothing about you or your computer. |
| You press **Download** beside a free soundfont in *Options ▸ Sound* | The installer's addresses for its three; GitHub or the Internet Archive for the playful ones | One HTTPS download of that file, with the header `User-Agent: Euterpes/<version>`, kept only if its SHA-256 checksum is right. Nothing about you or your computer. |
| You add a LaTeX text block, no LaTeX program is found, and you agree to download Tectonic (Windows) | GitHub, for one fixed version of Tectonic | One HTTPS download, kept only if its SHA-256 checksum is right. The first time Tectonic sets a block, it fetches the TeX packages it needs from the internet itself. |

To stop the update check, untick *Help ▸ Check for updates at startup* (or the same box in Options). Euterpes then makes no network request of its own.

On Android there is no update check: the app goes on the internet only to download a soundfont you choose in *Options ▸ Sound*, and its web links open in your browser.

LilyPond, homr, its text reader, a LaTeX program and your soundfont run or are read **on this computer**. Their work is never uploaded.

## The microphone

The microphone opens only while the tuner, practice (its exercises included) or recording is listening. The sound is analyzed as it arrives, to find the pitch, and is **never sent**, and not written to the logs. It is stored in one case only: you tick **Record this run** on the Practice page and play with the microphone. The recording then stays in `Documents\Euterpes\Recordings` until you delete it, in *Recordings…* or by hand. Recording into notation keeps the notes you played in memory only; the score written from them is yours to save or discard.

Two switches in the bottom bar override everything: the **microphone** switch keeps the microphone closed whatever asks for it, and the **sound** switch silences the whole program. They are remembered.

## Where your data lives

| What | Where |
|---|---|
| Your scores | Wherever you save them. |
| On Android, a score with unsaved changes | The app's private storage, left out of backups, until you save or discard it. |
| The library: LilyPond, MIDI, PDF, audio and `metadata.json` for each piece | The folder you chose, by default *Documents\Euterpes\Library*. |
| Preferences and the adventure's progress | The registry, under `HKEY_CURRENT_USER\Software\Euterpes\Euterpes`. |
| What to practice next | `practice-progress.json` in `%LOCALAPPDATA%\Euterpes`. Only counts, never your notes or the piece's name. At most 200 pieces. **Forget my history** deletes it. |
| Logs | `%LOCALAPPDATA%\Euterpes\Logs`, rotated at about 1 MB, four files. They record errors, not your music. |
| Soundfonts you downloaded, and copies of those you added with *Keep a copy* | `%LOCALAPPDATA%\Euterpes\Soundfonts` |
| Tectonic, if you let Euterpes download it | `%LOCALAPPDATA%\Euterpes\Tools` |
| A copy of the score's text | Inside each file you export (PDF, pictures, MIDI, MusicXML, audio), so it opens again with nothing lost. Whoever you send the file to receives it too, comments included; turn it off in *Options ▸ General* ([details](import-export.md#a-copy-of-the-score-in-every-file)). |

The error window shows the full traceback. **Copy the report** writes it to the clipboard with your home folder shown as `~`, so your user name is not shared.

## Safety of score files

A `.ly` file can contain Scheme code. Euterpes' own reader never runs it. LilyPond does, when it engraves, with your access to the computer (LilyPond has had no safe mode since version 2.23.12), so Euterpes asks before engraving a score that contains `\include` or Scheme, and runs LilyPond with a time limit in a temporary folder. See [LilyPond engraving](lilypond.md#safety).

## Removing everything

When the program is gone, the uninstaller shows one box, **Delete the library, the settings, the logs and the caches**, left clear. Press *OK* as it is and only the program goes; tick it first and the library folder, the settings, the logs and the local data are deleted too. A silent uninstall (`/VERYSILENT`) keeps your data unless you add `/DELETEDATA`. To delete by hand, remove the library folder, `%LOCALAPPDATA%\Euterpes` and the registry key above.
