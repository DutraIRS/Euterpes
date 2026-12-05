"""The Audiveris adapter, with its program replaced: no engine is run in the tests."""

import threading
from pathlib import Path

import pytest

from euterpes.adapters import omr
from euterpes.adapters.omr import AudiverisEngine
from euterpes.core.ports import Watch


@pytest.fixture
def nowhere(monkeypatch):
    monkeypatch.setattr(omr.shutil, "which", lambda name: None)
    monkeypatch.setattr(omr, "_candidates", lambda: [])


@pytest.fixture
def program(tmp_path):
    path = tmp_path / "Audiveris.exe"
    path.write_bytes(b"")
    return path


def test_a_missing_engine_is_not_available(nowhere):
    assert not AudiverisEngine().available()
    with pytest.raises(RuntimeError, match="not installed"):
        AudiverisEngine().recognise("page.png", "out")


def test_the_engine_is_found_on_the_path(monkeypatch, program):
    monkeypatch.setattr(omr.shutil, "which", lambda name: str(program))
    assert AudiverisEngine().find() == program


def test_an_engine_given_by_path_must_exist(tmp_path):
    assert AudiverisEngine(tmp_path / "missing.exe").find() is None


class FakeProcess:
    """A run of the engine: what it says, and what it leaves in the folder."""

    pid = 0

    def __init__(self, lines=(), makes=(), code=0):
        self.lines, self.makes, self.code = lines, makes, code
        self.stdout = iter(line.encode() + b"\n" for line in lines)

    def start(self):
        for path in self.makes:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(b"zip")
        return self

    def wait(self):
        return self.code

    def kill(self):
        pass


def run_as(monkeypatch, *processes):
    """Replace the program by these runs, one after another. Returns what each was asked."""
    calls, waiting = [], list(processes)

    def popen(command, **options):
        calls.append((command, options))
        return waiting.pop(0).start()

    monkeypatch.setattr(omr.subprocess, "Popen", popen)
    return calls


def test_recognising_runs_the_engine_without_a_shell_and_finds_its_file(
    monkeypatch, tmp_path, program
):
    found = tmp_path / "out" / "page" / "page.mxl"
    calls = run_as(monkeypatch, FakeProcess(makes=[found]))
    assert AudiverisEngine(program).recognise(tmp_path / "page.png", tmp_path / "out") == found
    [(command, options)] = calls
    assert command[0] == str(program) and "-batch" in command and "-export" in command
    assert all(f"{name}=true" in command for name in omr.SIDE_BY_SIDE)
    assert "shell" not in options


def test_pages_that_failed_side_by_side_are_read_again_from_what_was_saved(
    monkeypatch, tmp_path, program
):
    out = tmp_path / "out"
    saved, found = out / "page.omr", out / "page.mxl"
    calls = run_as(monkeypatch, FakeProcess(makes=[saved]), FakeProcess(makes=[found]))
    assert AudiverisEngine(program).recognise(tmp_path / "page.pdf", out) == found
    again = calls[1][0]
    assert again[-1] == str(saved)
    assert not any(f"{name}=true" in again for name in omr.SIDE_BY_SIDE)


def test_what_comes_with_euterpes_goes_before_what_is_installed(monkeypatch, tmp_path, program):
    monkeypatch.setattr(omr.shutil, "which", lambda name: str(program))
    shipped = tmp_path / "engines"
    assert AudiverisEngine(shipped=shipped).find() == program  # nothing shipped there
    own = shipped / "audiveris" / "Audiveris.exe"
    own.parent.mkdir(parents=True)
    own.write_bytes(b"")
    (shipped / "tessdata").mkdir()
    (shipped / "tessdata" / "eng.traineddata").write_bytes(b"data")
    assert AudiverisEngine(shipped=shipped).find() == own
    monkeypatch.setenv("TESSDATA_PREFIX", "somebody else's")
    calls = run_as(monkeypatch, FakeProcess(makes=[tmp_path / "out" / "page.mxl"]))
    AudiverisEngine(shipped=shipped).recognise(tmp_path / "page.pdf", tmp_path / "out")
    assert calls[0][1]["env"]["TESSDATA_PREFIX"] == str(shipped / "tessdata")


def test_in_a_snap_java_writes_in_the_snaps_home(monkeypatch, tmp_path, program):
    monkeypatch.setenv("SNAP", "/snap/euterpes/1")
    monkeypatch.setenv("HOME", "/home/ana/snap/euterpes/1")
    calls = run_as(monkeypatch, FakeProcess(makes=[tmp_path / "out" / "page.mxl"]))
    AudiverisEngine(program).recognise(tmp_path / "page.pdf", tmp_path / "out")
    environment = calls[0][1]["env"]
    assert environment["JAVA_TOOL_OPTIONS"] == "-Duser.home=/home/ana/snap/euterpes/1"
    assert environment["XDG_CONFIG_HOME"] == "/home/ana/snap/euterpes/1/.config"


def test_when_what_was_saved_will_not_do_the_pages_are_read_one_by_one(
    monkeypatch, tmp_path, program
):
    out = tmp_path / "out"
    found = out / "again" / "page.mxl"
    calls = run_as(
        monkeypatch,
        FakeProcess(makes=[out / "page.omr"]),
        FakeProcess(),
        FakeProcess(makes=[found]),
    )
    assert AudiverisEngine(program).recognise(tmp_path / "page.pdf", out) == found
    assert calls[2][0][-1] == str(tmp_path / "page.pdf")


def test_how_far_it_is_and_unread_words_are_told(monkeypatch, tmp_path, program):
    lines = [
        r"INFO  [piece]        Book 562  | 2 sheets in c:\piece.pdf",
        "INFO  [piece#1]     StepMonitoring 98   | LOAD",
        "INFO  [piece#2]     StepMonitoring 98   | LOAD",
        "INFO  [piece#2]     StepMonitoring 98   | LOAD",
        "INFO  [piece#1]     OcrUtil 106  | Missing support for 'eng' language(s)",
    ]
    run_as(monkeypatch, FakeProcess(lines, makes=[tmp_path / "out" / "piece.mxl"]))
    shares = []
    watch = Watch(shares.append)
    AudiverisEngine(program).recognise(tmp_path / "piece.pdf", tmp_path / "out", watch)
    assert shares == [1 / 40, 2 / 40, 2 / 40]
    assert watch.words_unread


def test_an_engine_that_writes_nothing_says_why(monkeypatch, tmp_path, program):
    run_as(monkeypatch, FakeProcess(["line one", "no staff found"], code=1))
    monkeypatch.setattr(omr, "_rescues", lambda page, out: [])
    (tmp_path / "out").mkdir()
    with pytest.raises(RuntimeError, match="no staff found"):
        AudiverisEngine(program).recognise(tmp_path / "page.png", tmp_path / "out")


def test_a_small_picture_is_read_at_two_sizes_and_the_reading_that_adds_up_kept(
    monkeypatch, tmp_path, program
):
    out = tmp_path / "out"
    page = tmp_path / "cut.png"
    page.write_bytes(staff_picture_of_test())
    calls = run_as(monkeypatch, FakeProcess(), FakeProcess())
    adding_up = {"rescue17": (0.75, 4), "rescue21": (1.0, 4)}
    monkeypatch.setattr(omr, "_written", lambda folder: [folder / "cut.mxl"])
    monkeypatch.setattr(omr, "_bars_adding_up", lambda written: adding_up[written.parent.name])
    found = AudiverisEngine(program).recognise(page, out)
    assert found == out / "rescue21" / "cut.mxl", "the reading whose bars all add up"
    assert sorted(Path(call[0][-1]).name for call in calls) == ["rescue17.png", "rescue21.png"]
    assert len(calls) == 2, "the picture as it is was never tried: no staff would be found"


def staff_picture_of_test() -> bytes:
    """A small picture, so that the rescue really draws it again."""
    from euterpes.adapters.omr_pages import png

    width, height, spacing = 64, 40, 7
    grey = bytearray(width * height)
    for row in range(height):
        for x in range(width):
            grey[row * width + x] = 255
    for line in range(5):
        for x in range(width):
            grey[(10 + line * spacing) * width + x] = 150
    return png(bytes(grey), width, height)


def test_a_drawing_that_cannot_be_made_changes_nothing(monkeypatch, tmp_path, program):
    page = tmp_path / "broken.png"
    page.write_bytes(b"not a picture")
    found = tmp_path / "out" / "page.mxl"
    calls = run_as(monkeypatch, FakeProcess(makes=[found]))
    assert AudiverisEngine(program).recognise(page, tmp_path / "out") == found
    assert len(calls) == 1


class Endless(FakeProcess):
    """A run that says nothing until it is ended."""

    def __init__(self):
        super().__init__()
        self.ended = threading.Event()
        self.stdout = self._silence()

    def _silence(self):
        assert self.ended.wait(10), "the program was never ended"
        yield from ()


@pytest.mark.parametrize("why", ["stopped", "too long"])
def test_an_engine_is_ended_when_stopped_or_too_slow(monkeypatch, tmp_path, program, why):
    process = Endless()
    run_as(monkeypatch, process)
    monkeypatch.setattr(omr, "_end", lambda ending: ending.ended.set())
    watch = Watch()
    if why == "too long":
        monkeypatch.setattr(omr, "TIMEOUT_SECONDS", 0)
    else:
        threading.Timer(0.05, watch.stop).start()
    with pytest.raises(RuntimeError, match=why):
        AudiverisEngine(program).recognise(tmp_path / "page.png", tmp_path, watch)


def test_a_reading_stopped_before_it_starts_runs_nothing(monkeypatch, tmp_path, program):
    calls = run_as(monkeypatch)
    watch = Watch()
    watch.stop()
    with pytest.raises(RuntimeError, match="stopped"):
        AudiverisEngine(program).recognise(tmp_path / "page.png", tmp_path, watch)
    assert not calls
