"""Euterpes: write, hear and practice music.

The name is the genitive of Euterpe (Εὐτέρπης), the Muse of music: "of Euterpe".

This module is the single place for the program's names and addresses. Everything else,
including the packaging scripts and the website, reads them from here.
"""

__version__ = "0.9.0"

APP_NAME = "Euterpes"
ORG_NAME = "Euterpes"
APP_USER_MODEL_ID = "Euterpes.Desktop"
"""Groups windows and pinned shortcuts on the Windows taskbar."""
APP_ID = "io.github.dutrairs.euterpes"
"""The Linux application ID: the desktop entry, AppStream and Flatpak names, and the window's."""

SCORE_SUFFIX = ".ly"
"""The file type of a score: plain LilyPond text."""

REPO_URL = "https://github.com/DutraIRS/Euterpes"
HOMEPAGE_URL = "https://dutrairs.github.io/Euterpes/"
DOCS_URL = HOMEPAGE_URL + "docs/"
ISSUES_URL = REPO_URL + "/issues"
BUG_REPORT_URL = ISSUES_URL + "/new?template=bug_report.yml"
"""GitHub's form for a bug report, which ``.github/ISSUE_TEMPLATE/bug_report.yml`` shapes."""
RELEASES_URL = REPO_URL + "/releases/latest"
SPONSOR_URL = "https://ko-fi.com/dutrairs"
AUDIVERIS_URL = "https://audiveris.github.io/audiveris/"
"""Where to get Audiveris, the free program that reads printed music for the import."""

SOUNDFONT_DOWNLOADS = (
    (
        "light",
        "Light: TimGM6mb",
        6,
        "GPL 2",
        "TimGM6mb.sf2",
        "https://raw.githubusercontent.com/craffel/pretty-midi/"
        "c58acefd146c2c6f33c4436d2d66859032bf3956/pretty_midi/TimGM6mb.sf2",
        "82475b91a76de15cb28a104707d3247ba932e228bada3f47bba63c6b31aaf7a1",
    ),
    (
        "standard",
        "Standard: GeneralUser GS 2.0.3",
        32,
        "GeneralUser GS licence",
        "GeneralUser-GS.sf2",
        "https://raw.githubusercontent.com/mrbumpy409/GeneralUser-GS/"
        "97049183643d5fc5a9322a69c5b09efb667c6c3a/GeneralUser-GS.sf2",
        "9575028c7a1f589f5770fccc8cff2734566af40cd26ed836944e9a5152688cfe",
    ),
    (
        "best",
        "Best: MuseScore General",
        216,
        "MIT",
        "MuseScore_General.sf2",
        "https://ftp.osuosl.org/pub/musescore/soundfont/MuseScore_General/MuseScore_General.sf2",
        "ee51d2c4b1525e70f19a45909c4fd7a2e26d91d115fa89dbf5a6bc413d8b9bf3",
    ),
)
"""The free General MIDI soundfonts Options offers to download, lightest first: key, name, size
in MB, licence, file name, pinned address and SHA-256. The installer offers the same three
(packaging/installer.iss keeps its own copy of this list: Inno Setup cannot read Python)."""
