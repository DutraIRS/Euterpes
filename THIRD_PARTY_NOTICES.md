# Third-party notices

Euterpes is released into the public domain through the Unlicense. It is distributed with the
following third-party components. This file lists every component and how it ships; the full
licence texts are in the repositories linked from each entry.

| Component | Licence | How it ships |
|---|---|---|
| Qt 6 / PySide6-Essentials | LGPL v3 | Separate libraries, loaded at run time |
| CPython | Python Software Foundation licence | Bundled by the Windows packages and the Android app |
| Chaquopy | MIT | Built into the Android app; runs its Python |
| NumPy | BSD 3-Clause | Bundled |
| sounddevice and PortAudio | MIT (sounddevice); MIT (PortAudio) | Bundled |
| python-rtmidi and RtMidi | MIT (python-rtmidi); RtMidi licence (MIT-compatible) | Bundled |
| mido | MIT | Bundled |
| pypdfium2 and PDFium | Apache 2.0 or BSD 3-Clause (pypdfium2); BSD 3-Clause (PDFium) | Bundled; draws a library piece's PDF in the Library page's preview |
| fontTools | MIT | Bundled; reads the fonts embedded in a PDF, to name each music sign of a page that is imported |
| lameenc and LAME | LGPL v3 (lameenc); LGPL v2 or later (LAME) | Bundled as compiled modules, loaded at run time, used for MP3 export. Their source is at <https://github.com/chrisstaite/lameenc> and <https://lame.sourceforge.io/> |
| python-soundfile and libsndfile | BSD 3-Clause (python-soundfile); LGPL v2.1 or later (libsndfile, with libogg and libvorbis, BSD 3-Clause, built in) | Bundled; libsndfile is a separate shared library, loaded at run time, used for Ogg Vorbis export. Its source is at <https://github.com/libsndfile/libsndfile> |
| miniaudio (pyminiaudio and the miniaudio library) | MIT (pyminiaudio); MIT-0 or public domain (miniaudio, dr_mp3, dr_flac, stb_vorbis) | Bundled; decodes MP3, FLAC and Ogg recordings when they are imported |
| Bravura music font | SIL Open Font License 1.1 | Bundled as a font file |
| Fluent UI System Icons (Microsoft), a subset | MIT | Bundled as SVG files with their licence (`euterpes/resources/icons/fluent/`); drawn where the Windows icon fonts are missing |
| Hypothesis, pytest and the other development tools | MIT / BSD / MPL-2.0 as marked on PyPI | Development only, not distributed |
| LilyPond | GPL v3 or later | Never required. Detected when installed; if bundled, as an unmodified separate program with its licence and a source link |
| homr 1.0.0 and its six models | AGPL v3 (homr); CC BY-SA 4.0 (the models: homr model weights by the homr contributors, <https://github.com/liebharc/homr>) | Bundled by the desktop packages, unmodified: the Python package with the program, the models in `engines/homr` with its licence (`LICENSE.txt`) and a link to its source (`SOURCE.txt`, <https://github.com/liebharc/homr/tree/v1.0.0>). Runs in a process of its own (`euterpes.omr_worker`) to read printed music. The Android app bundles the same package, unmodified, and runs it inside the app's process (`euterpes.mobile_scan`), as Android has no second Python to start |
| RapidOCR 3.10.1 and three PP-OCR models (PP-OCRv6 detection and recognition, small; the mobile direction classifier) | Apache 2.0 | Bundled by the desktop packages, unmodified: the Python package with the program, the models in `engines/homr` with its licence (`OCR-LICENSE.txt`) and a link to its source (`SOURCE.txt`, <https://github.com/RapidAI/RapidOCR/tree/v3.10.0>). Reads the words of a scanned page, in the same process as homr. The Android app bundles the same package, unmodified but without the inference engines it does not run, and the same three models with their licence and source note in its asset pack |
| omegaconf (with the ANTLR runtime it carries), PyYAML | BSD 3-Clause (omegaconf, ANTLR); MIT (PyYAML) | Bundled with RapidOCR, which reads its settings with them; the Android app bundles PyYAML's pure-Python part |
| Shapely, pyclipper, colorlog, tqdm | BSD 3-Clause (Shapely); MIT (pyclipper, colorlog); MPL 2.0 and MIT (tqdm) | Bundled with RapidOCR by the desktop packages. The Android app has none of them: small modules of Euterpes' own stand in for the parts RapidOCR uses |
| ONNX Runtime | MIT | Bundled with homr; runs its models. The Android app bundles ONNX Runtime for Android instead |
| OpenCV (opencv-python-headless) | Apache 2.0 (OpenCV); MIT (the Python package) | Bundled with homr. The Android app bundles OpenCV for Android (Apache 2.0) instead, reached through a module of Euterpes' own |
| Pillow, requests | MIT-CMU (Pillow); Apache 2.0 (requests) | Bundled with homr, which imports them; Euterpes never lets homr download anything. The Android app bundles Pillow, but not requests |
| FreeType, libjpeg, libpng | FreeType License (FreeType); IJG licence (libjpeg); libpng licence (libpng) | Bundled by the Android app with Pillow, as Chaquopy builds them |
| typing_extensions | Python Software Foundation licence | Bundled by the Android app, which homr imports it from |
| oemer, Audiveris | MIT (oemer); AGPL v3 (Audiveris) | Not bundled or used |

No soundfont is bundled. Euterpes can play a SoundFont 2 file you bring yourself (Options,
Sound), and downloads one of three free soundfonts there only when you press Download. Each has
its own licence, which is yours to check.

On Windows LAME is built into the `lameenc` module (a separate `.pyd` file); on Android,
`lameenc` loads a separate `libmp3lame.so`. Euterpes imports it for MP3 export.
Redistributors must check and fulfil the applicable LGPL obligations for their package, including
licence texts, source and replacement of the libraries. No component with a stronger copyleft licence is
linked into Euterpes' own code: homr is imported only by `euterpes.omr_worker`, which the
program starts as a process of its own on the desktop, and nothing else imports it. The Android
app has no second process to give it, so there homr shares the app's process; the app as a whole
is then passed on under the AGPL's terms, which Euterpes' public-domain source already meets.
Euterpes' source stays in the public domain; a package that carries homr passes homr on under
the AGPL, with its source a link away, and Euterpes' source is public too. If you redistribute a Windows package, check
`dist/` for the exact versions bundled with your build.
