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
| Bravura music font | SIL Open Font License 1.1 | Bundled as a font file |
| Hypothesis, pytest and the other development tools | MIT / BSD / MPL-2.0 as marked on PyPI | Development only, not distributed |
| LilyPond | GPL v3 or later | Never required. Detected when installed; if bundled, as an unmodified separate program with its licence and a source link |
| Audiveris, homr, oemer | AGPL v3 (Audiveris, homr); MIT (oemer) | Never bundled. Run as separate programs the user installs |

No component with a copyleft licence is linked into Euterpes' own code. If you redistribute a
Windows package, check `dist/` for the exact versions bundled with your build.
