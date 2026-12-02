# Third-party notices

Euterpes is released into the public domain through the Unlicense. It is distributed with the
following third-party components. This file lists every component and how it ships; the full
licence texts are in the repositories linked from each entry.

| Component | Licence | How it ships |
|---|---|---|
| Qt 6 / PySide6-Essentials | LGPL v3 | Separate libraries, loaded at run time |
| CPython | Python Software Foundation licence | Bundled by the Windows packages |
| NumPy | BSD 3-Clause | Bundled |
| sounddevice and PortAudio | MIT (sounddevice); MIT (PortAudio) | Bundled |
| python-rtmidi and RtMidi | MIT (python-rtmidi); RtMidi licence (MIT-compatible) | Bundled |
| mido | MIT | Bundled |
| pypdfium2 and PDFium | Apache 2.0 or BSD 3-Clause (pypdfium2); BSD 3-Clause (PDFium) | Bundled; draws a library piece's PDF in the Library page's preview |
| lameenc and LAME | LGPL v3 (lameenc); LGPL v2 or later (LAME) | Bundled as compiled modules, loaded at run time, used for MP3 export. Their source is at <https://github.com/chrisstaite/lameenc> and <https://lame.sourceforge.io/> |
| miniaudio (pyminiaudio and the miniaudio library) | MIT (pyminiaudio); MIT-0 or public domain (miniaudio, dr_mp3, dr_flac, stb_vorbis) | Bundled; decodes MP3, FLAC and Ogg recordings when they are imported |
| Bravura music font | SIL Open Font License 1.1 | Bundled as a font file |
| Fluent UI System Icons (Microsoft), a subset | MIT | Bundled as SVG files with their licence (`euterpes/resources/icons/fluent/`); drawn where the Windows icon fonts are missing |
| Hypothesis, pytest and the other development tools | MIT / BSD / MPL-2.0 as marked on PyPI | Development only, not distributed |
| LilyPond | GPL v3 or later | Never required. Detected when installed; if bundled, as an unmodified separate program with its licence and a source link |
| Audiveris 5.7.1, with its Java runtime | AGPL v3; the runtime GPL v2 with the Classpath Exception | Bundled by the Windows and Linux packages, unmodified, in `engines/audiveris` with its licence (`LICENSE.txt`) and a link to its source (`SOURCE.txt`). Run as a separate program to read printed music |
| Tesseract English text data (`eng.traineddata`, tessdata 4.1.0) | Apache 2.0 | Bundled in `engines/tessdata` with its licence; Audiveris reads words with it |
| homr, oemer | AGPL v3 (homr); MIT (oemer) | Not bundled or used |

No soundfont is bundled. Euterpes can play a SoundFont 2 file you bring yourself (Options,
Sound), and downloads one of three free soundfonts there only when you press Download. Each has
its own licence, which is yours to check.

On Windows LAME is built into the `lameenc` module (a separate `.pyd` file); on Android,
`lameenc` loads a separate `libmp3lame.so`. Euterpes imports it for MP3 export.
Redistributors must check and fulfil the applicable LGPL obligations for their package, including
licence texts, source and replacement of the libraries. No component with a stronger copyleft licence is
linked into Euterpes' own code: Audiveris comes beside it and is only run, so Euterpes stays in
the public domain while whoever passes on a package passes on Audiveris under the AGPL. If you
redistribute a
Windows package, check `dist/` for the exact versions bundled with your build.
