# Getting started

## Requirements

- Windows 10 or later, 64-bit, or a 64-bit Linux desktop: tested on Debian 13; Ubuntu 24.04 or newer, and other distributions with glibc 2.39 or newer, should work.
- A sound output device.
- Optional: a MIDI keyboard or a microphone, for [practicing](practice.md) and [recording](recording.md).
- Optional: [LilyPond](https://lilypond.org/) 2.24 or later, for print-quality engraving.

## Install

1. Download **Euterpes-Setup.exe** from the [latest release](https://github.com/DutraIRS/Euterpes/releases/latest) and run it. Or unzip **Euterpes-Portable.zip** and run `Euterpes.exe`.
2. The installer asks which soundfont to download, if any, and where to keep your **library** of pieces (*Documents\Euterpes\Library* unless you choose another folder); see [The library](library.md#choose-where-it-lives). A silent install takes `/LIBRARY=<folder>` and `/SOUNDFONT=light|standard|best|none`.
3. The installer can also make a desktop icon and associate `.ly` files with Euterpes, so a double-click opens them. Euterpes keeps one window: a file opened while it runs goes to that window, which asks to save your changes first and comes to the front.

Every package is on the [latest release](https://github.com/DutraIRS/Euterpes/releases/latest), each with its SHA-256 checksum in `SHA256SUMS.txt`:

| Package | For | How |
|---|---|---|
| **Euterpes-Setup.exe** | Windows 10 and 11, 64-bit | Run it. It asks about the soundfont and the library, as above. |
| **Euterpes-Portable.zip** | Windows, without installing | Unzip it anywhere and run `Euterpes.exe`. Settings and logs go to `%LOCALAPPDATA%\Euterpes`, as with the installer, and it asks where the library is kept the first time. |
| **Microsoft Store** | Windows | Get it from the Store; the Store keeps it up to date. |
| **Euterpes-Linux-amd64.deb** | Debian and Ubuntu | `sudo apt install ./Euterpes-Linux-amd64.deb` |
| **Euterpes-Linux-x86_64.tar.gz** | Any 64-bit Linux | Unpack it anywhere and run `Euterpes/Euterpes`. |
| **Euterpes-Linux-x86_64.flatpak** | Any Linux with Flatpak | `flatpak install --user ./Euterpes-Linux-x86_64.flatpak`, then `flatpak run io.github.dutrairs.euterpes` |
| **Snap Store** | Any Linux with snapd | `sudo snap install euterpes`, or from [the Snap Store](https://snapcraft.io/euterpes); it is kept up to date. |

Sound needs PortAudio (`libportaudio2`), which the .deb installs; for print-quality engraving, `sudo apt install lilypond`. The Flatpak can read your home folder and uses the sound devices; the snap asks for the same through its interface plugs.

Euterpes needs no account and no internet.

## The first start

**You should see** the Write page with the *Epitaph of Seikilos* open: the LilyPond text on the left, the staff on the right and the play bar along the bottom.

Two things may be offered once:

- **Choose your library.** Pick a folder for your [library](library.md). The default is *Documents\Euterpes\Library*. Ten pieces to try are put there. After the Windows installer, which asked already, this is skipped and the library is filled at once.
- **Orpheus' Journey.** A short adventure that teaches the program, one skill at a time. Choose *Begin the adventure* or *Not now*. It waits under **Help** whenever you want it.

## The window

A rail on the left chooses the page:

| Page | Shortcut | For |
|---|---|---|
| Write | Ctrl+1 | The text and the staff. |
| Practice | Ctrl+2 | Playing your part. |
| Tuner | Ctrl+3 | Tuning an instrument. |
| Metronome | Ctrl+4 | A click with a swinging pendulum. |
| Library | Ctrl+5 | Your pieces. |

Below the rail are **Donate** (Euterpes is free; Donate opens Ko-fi) and **Options** (Ctrl+,).

The bar along the bottom has Play, Stop, the tempo, a button to the metronome, the microphone and sound switches, and a count of problems in the text.

## Open a score

Press **Ctrl+O** and choose a `.ly` file. You can also start Euterpes with a file: `Euterpes.exe piece.ly`, or drag a file from Explorer or a file manager onto the window: a `.ly` file opens, and any other (MusicXML, MIDI, a recording, a scanned page) is imported. To bring in other kinds of file see [Import and export](import-export.md).

Press **Ctrl+S** to save. Euterpes saves exactly the text you see. If another program has changed the file since Euterpes read it, you are asked first, and that version is kept beside it under another name.

## Themes and language

*View ▸ Theme of the program* (or Options) offers Follow Windows (on Linux, Follow the system), Light, Dark, Sepia, Midnight, Black and High contrast. The choice is remembered. *Options ▸ General ▸ Language* chooses the language, used from the next start, and *Options ▸ Accessibility* the size of the whole program, from 100 to 200 %. Options also has *Break long lines in the editor at the window's edge*: off by default, so a long bar stays on one line of the text; tick it to wrap the text at the panel's width instead.

## Updates

About four seconds after it starts, Euterpes makes one HTTPS request for `https://dutrairs.github.io/Euterpes/version.json`. It sends the program's version in the user agent and nothing else. If a newer version exists, a small notice says in a sentence what is new and offers **Download**; it appears once per version. **Download** opens the Snap Store for a snap, the newest `.deb` for a `.deb` install, the Microsoft Store on Windows, and otherwise the downloads on the website. On Windows the notice waits until the Microsoft Store offers the new version, which can be a few days after a release. Failures are silent.

To stop the check, untick *Help ▸ Check for updates at startup*, or *Check for updates at startup* in Options.

## Uninstalling

Use *Settings ▸ Apps*, or the uninstaller in the install folder. It shows a box, **Delete the library, the settings, the logs and the caches**, left clear: click *OK* as it is and only the program goes, so you can reinstall without losing a thing. See [Privacy](privacy.md#where-your-data-lives) for what is where.

## Run from source

Developers can run Euterpes from a Python 3.12 environment; see [Development](development.md).
