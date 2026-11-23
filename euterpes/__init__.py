"""Euterpes: write, hear and practice music.

The name is the genitive of Euterpe (Εὐτέρπης), the Muse of music: "of Euterpe".

This module is the single place for the program's names and addresses. Everything else,
including the packaging scripts and the website, reads them from here.
"""

__version__ = "0.1.0"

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
RELEASES_URL = REPO_URL + "/releases/latest"
SPONSOR_URL = "https://ko-fi.com/dutrairs"
AUDIVERIS_URL = "https://audiveris.github.io/audiveris/"
"""Where to get Audiveris, the free program that reads printed music for the import."""
