"""The error window: the full traceback, a private report, one window at a time."""

import sys
import threading
import urllib.parse
from pathlib import Path

from euterpes import ISSUES_URL, __version__
from euterpes.ui.error_dialog import ErrorDialog, ErrorReporter, private, report_url


def _caught(error):
    try:
        raise error
    except type(error):
        return sys.exc_info()


def test_the_window_shows_the_full_traceback(qt):
    dialog = ErrorDialog(None, *_caught(ValueError("the lyre snapped")))
    text = dialog.details.toPlainText()
    assert "ValueError: the lyre snapped" in text
    assert "_caught" in text  # the frames are there, not just the message


def test_the_report_names_the_version_and_hides_the_home_folder(qt, monkeypatch):
    home = Path("C:/Users/orpheus")
    monkeypatch.setattr(Path, "home", lambda: home)
    dialog = ErrorDialog(None, *_caught(OSError(r"C:\Users\orpheus\score.ly is locked")))
    report = dialog.report()
    assert __version__ in report
    assert "orpheus" not in report
    assert r"~\score.ly" in report
    assert "orpheus" not in dialog.details.toPlainText(), "the window shows it too"


def test_private_shortens_both_spellings_of_the_home_folder():
    home = Path(r"C:\Users\eurydice")
    text = r"C:\Users\eurydice\a.ly and C:/Users/eurydice/b.ly"
    assert private(text, home) == r"~\a.ly and ~/b.ly"


def test_the_issue_form_gets_only_a_title():
    url = report_url("Euterpes 1.0: ValueError")
    assert url.startswith(f"{ISSUES_URL}/new?")
    query = urllib.parse.parse_qs(urllib.parse.urlsplit(url).query)
    assert query == {"title": ["Euterpes 1.0: ValueError"]}


def test_one_window_at_a_time_and_errors_from_threads_reach_the_interface(qt, monkeypatch):
    reporter = ErrorReporter()
    opened = []

    def exec_once(dialog):
        opened.append(dialog)
        reporter.hook(*_caught(RuntimeError("again, while the first is open")))
        return 0

    monkeypatch.setattr(ErrorDialog, "exec", exec_once)
    reporter.hook(*_caught(RuntimeError("first")))
    assert reporter.shown == 1  # the error raised while it was open was only logged

    worker = threading.Thread(target=lambda: reporter.hook(*_caught(KeyError("from a thread"))))
    worker.start()
    worker.join()
    assert reporter.shown == 1  # not opened on the worker thread
    qt.processEvents()
    assert reporter.shown == 2  # opened on the interface thread
    assert "KeyError" in opened[-1].details.toPlainText()
