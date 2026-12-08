# Privacy

**Euterpes makes one network request of its own, the update check, and downloads a free
soundfont, or Tectonic for LaTeX blocks on Windows, when you ask for one. Nothing else.**

- About 4 seconds after it starts, Euterpes fetches
  `https://dutrairs.github.io/Euterpes/version.json` to see whether a newer version exists.
  The request carries only the header `User-Agent: Euterpes/<version>`. It sends no scores,
  settings, identifiers or anything about you or your computer. If it fails, nothing happens.
- To turn it off, untick *Help ▸ Check for updates at startup*. Euterpes then makes no network
  request unless you ask it to.
- When you press **Download** beside one of the free soundfonts in *Options ▸ Sound*, Euterpes
  downloads that file from its fixed address (GitHub, the MuseScore mirror at OSU Open
  Source Lab, or the Internet Archive for the chiptune font) with the same header, and keeps it
  only if its SHA-256 checksum is right. It sends nothing about you. Without a press, it
  downloads nothing. The Android app does the same from its own Options.
- On Windows, a LaTeX text block needs a LaTeX program. If none is found and you agree,
  Euterpes downloads one fixed version of Tectonic from GitHub, checked the same way. The first
  time Tectonic sets a block, it fetches the TeX packages it needs from the internet itself.

There are no accounts, no telemetry, no analytics, no ads and no crash uploads. Your scores,
library, recordings and settings stay on your computer. The microphone is analysed as it
arrives and is never sent. Its sound is stored only when you tick **Record this run** on the
Practice page and play with the microphone.

Links you click (Donate, the documentation, Report on GitHub) open in your own web browser;
Euterpes sends nothing with them.

The details, where your data lives and how to remove it all, are in
[docs/privacy.md](docs/privacy.md). The code that makes the requests is
[euterpes/adapters/updates.py](euterpes/adapters/updates.py) and
[euterpes/adapters/downloads.py](euterpes/adapters/downloads.py).
