"""Euterpes: write, hear and practice music.

The name is the genitive of Euterpe (Εὐτέρπης), the Muse of music: "of Euterpe".

This module is the single place for the program's names and addresses. Everything else,
including the packaging scripts and the website, reads them from here.
"""

__version__ = "1.2.1"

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
DEB_URL = RELEASES_URL + "/download/Euterpes-Linux-amd64.deb"
"""The newest .deb; the release workflow's file names carry no version."""
SNAP_URL = "https://snapcraft.io/euterpes"
"""The Snap Store page."""
MS_STORE_URL = "https://apps.microsoft.com/detail/9MXHPJLTHTWR"
"""The Microsoft Store listing. The website shows the Store's badge and the program's update
notice sends Windows users there. Empty: neither."""
SPONSOR_URL = "https://ko-fi.com/dutrairs"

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

PLAYFUL_SOUNDFONT_DOWNLOADS = (
    (
        "chip",
        "Chiptune: THV bChipFreak",
        1,
        "CC BY 4.0, Jayvee Enaguas",
        "bchipfreak-0.1.wip20230424.sf2",
        "https://archive.org/download/soundfont-bchipfreak/bchipfreak-0.1.wip20230424.sf2",
        "958082f3a29ac72b098a18fb42efe454a7a8a2c73dd94d1572d7a760beaea55f",
    ),
    (
        "toy",
        "Toy keyboard: Hi-Fi Toy Keyboard",
        9,
        "CC0",
        "Hi-Fi Toy Keyboard.sf2",
        "https://raw.githubusercontent.com/NeoSoundFonts/Hi-Fi-Toy-Keyboard/"
        "29ac153af175e015b4626eed8e82145425158e9a/Hi-Fi%20Toy%20Keyboard.sf2",
        "72fb178fded7a1195392fe961708c8559ea33b92ba0f0d623a0bdbe8a9f79ec8",
    ),
    (
        "cartoon",
        "Cartoon: LibreAnimals",
        1,
        "CC0",
        "LibreAnimals.sf2",
        "https://raw.githubusercontent.com/NeoSoundFonts/LibreAnimals/"
        "129c64e3c7b4d3bd16082c86059a45e0040082dc/LibreAnimals.sf2",
        "f1d2917567b52776ce7059e1799da2d99eed7b6378a4eb53f61f95b3f0938ddd",
    ),
)
"""Playful soundfonts Options also offers, for fun, in the same form; the installer does not."""
