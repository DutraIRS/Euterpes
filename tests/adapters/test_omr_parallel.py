"""Pages read by several workers at once: who reads which, and what they say as one."""

import sys
import textwrap
import threading

import pytest

from euterpes.adapters import omr
from euterpes.adapters.omr_parallel import merged, threads_each, worker_count
from euterpes.core.ports import Watch
from euterpes.omr_worker import take_pages


@pytest.mark.parametrize(
    ("pages", "environment", "cpus", "memory", "expected"),
    [
        (33, {}, 8, 16_000_000_000, 4),
        (33, {}, 16, 64_000_000_000, 4),  # never more than the models' memory is worth
        (33, {}, 8, 4_000_000_000, 2),  # as many as the free memory holds
        (33, {}, 8, 100_000_000, 1),  # at least one
        (33, {}, 2, 16_000_000_000, 1),
        (1, {}, 8, 16_000_000_000, 1),  # never more than the pages
        (3, {}, 8, 16_000_000_000, 3),
        (33, {"EUTERPES_OMR_WORKERS": "6"}, 2, 1, 6),  # asked for: taken as it is
        (3, {"EUTERPES_OMR_WORKERS": "6"}, 8, 1, 3),
        (33, {"EUTERPES_OMR_WORKERS": "1"}, 8, 16_000_000_000, 1),
        (33, {"EUTERPES_OMR_WORKERS": "many"}, 8, 16_000_000_000, 4),
        (33, {"EUTERPES_OMR_WORKERS": "0"}, 8, 16_000_000_000, 4),
    ],
)
def test_how_many_workers_read(pages, environment, cpus, memory, expected):
    assert worker_count(pages, environment, cpus, memory) == expected


def test_the_phone_reads_in_one_process(monkeypatch):
    monkeypatch.setattr(sys, "getandroidapilevel", lambda: 34, raising=False)
    assert worker_count(33, {}, 8, 16_000_000_000) == 1


def test_the_threads_of_the_workers_fill_the_cores_between_them():
    assert [threads_each(count, 8) for count in (1, 2, 4, 8)] == [4, 2, 1, 1]


def test_every_page_is_taken_once_by_whichever_reader_asks(tmp_path):
    first, second = take_pages(5, tmp_path), take_pages(5, tmp_path)
    taken = [next(first), next(second), next(second), next(first)]
    assert taken == [0, 1, 2, 3]
    assert list(second) == [4] and list(first) == []
    assert sorted(path.name for path in tmp_path.iterdir()) == ["0", "1", "2", "3", "4"]


def test_what_the_workers_say_is_one_account(tmp_path):
    one, two = tmp_path / "one.txt", tmp_path / "two.txt"
    one.write_text("page 0 0.500\nwords not read: boom\npage 0 1.000\npage 2 0.250\n", "utf-8")
    two.write_text("page 1 1.000\nfailed page3.png: bad\npage 3 1.000\n", "utf-8")
    lines, share = merged([one, two, tmp_path / "none.txt"], 4)
    assert lines == ["words not read: boom", "failed page3.png: bad"]
    assert share == pytest.approx((1.0 + 1.0 + 0.25 + 1.0) / 4)


def test_a_share_never_goes_back_and_a_torn_line_is_skipped(tmp_path):
    file = tmp_path / "one.txt"
    file.write_text("page 0 0.900\npage 0 0.300\npage 1 0.\npage x\n", "utf-8")
    assert merged([file], 2) == ([], pytest.approx(0.45))
    assert merged([], 0) == ([], 0.0)


STUB = textwrap.dedent(
    """
    import sys, time
    from pathlib import Path
    from euterpes.omr_worker import take_pages, picture_result, join_pages

    switch, models, *rest = sys.argv[1:]
    if switch == "--part":
        progress, claims, *pictures = rest
        with open(progress, "a", encoding="utf-8") as told:
            for page in take_pages(len(pictures), Path(claims)):
                broken = Path(pictures[page]).with_suffix(".breaks")
                if broken.exists():  # the worker dies halfway through what it writes
                    picture_result(pictures[page]).write_text("half a pa", encoding="utf-8")
                    if broken.read_text() == "once":
                        broken.unlink()
                    sys.exit(9)
                if Path(pictures[page]).name == "page2.png":
                    told.write("failed page2.png: unreadable\\n")
                else:
                    picture_result(pictures[page]).write_text(f"page {page}", encoding="utf-8")
                told.write(f"page {page} 1.000\\n")
                told.flush()
                time.sleep(0.05)
    else:
        output, *pictures = rest
        names = [picture_result(p).read_text(encoding="utf-8") for p in pictures
                 if picture_result(p).is_file()]
        if not names:
            sys.exit(3)
        Path(output).write_text(",".join(names), encoding="utf-8")
    """
)


@pytest.fixture
def stub_workers(monkeypatch, tmp_path):
    """The worker replaced by a script that reads no page but writes its number."""
    script = tmp_path / "stub.py"
    script.write_text(STUB, encoding="utf-8")
    monkeypatch.setattr(omr, "worker_command", lambda: [sys.executable, str(script)])
    pictures = []
    for number in range(6):
        picture = tmp_path / f"page{number}.png"
        picture.write_bytes(b"picture")
        pictures.append(picture)
    return pictures


def test_pages_read_by_several_workers_are_joined_in_their_order(tmp_path, stub_workers):
    shares = []
    output = tmp_path / "read.musicxml"
    code, said = omr._run_shared(tmp_path / "models", output, stub_workers, 3, Watch(shares.append))
    assert code == 0
    assert output.read_text(encoding="utf-8") == "page 0,page 1,page 3,page 4,page 5"
    assert said == ["failed page2.png: unreadable"], "one page failing leaves the others"
    assert shares == sorted(shares) and shares[-1] <= 0.99


def test_a_page_whose_worker_broke_is_read_again_by_another(tmp_path, stub_workers):
    stub_workers[1].with_suffix(".breaks").write_text("once")
    output = tmp_path / "read.musicxml"
    code, said = omr._run_shared(tmp_path / "models", output, stub_workers, 2, Watch())
    assert (code, said) == (0, ["failed page2.png: unreadable"])
    assert output.read_text(encoding="utf-8") == "page 0,page 1,page 3,page 4,page 5"


def test_a_page_that_breaks_its_reader_twice_is_left_out_and_said(tmp_path, stub_workers):
    stub_workers[1].with_suffix(".breaks").write_text("always")
    stub_workers[4].with_suffix(".breaks").write_text("once")
    output = tmp_path / "read.musicxml"
    code, said = omr._run_shared(tmp_path / "models", output, stub_workers, 2, Watch())
    assert code == 0 and said[-1] == "failed page1.png: its reader broke down"
    assert output.read_text(encoding="utf-8") == "page 0,page 3,page 4,page 5"


def test_a_folder_used_before_is_read_into_again(tmp_path, stub_workers):
    output = tmp_path / "read.musicxml"
    for _time in range(2):
        code, _said = omr._run_shared(tmp_path / "models", output, stub_workers[:2], 2, Watch())
        assert code == 0 and output.read_text(encoding="utf-8") == "page 0,page 1"
        for picture in stub_workers[:2]:
            picture.with_suffix(".musicxml").unlink()


def test_no_page_read_by_any_worker_is_no_file(tmp_path, stub_workers):
    only = stub_workers[2:3]
    code, said = omr._run_shared(tmp_path / "m", tmp_path / "out.xml", only, 1, Watch())
    assert code == 3 and said == ["failed page2.png: unreadable"]
    assert not (tmp_path / "out.xml").exists()


def test_stopping_ends_every_worker(monkeypatch, tmp_path, stub_workers):
    ended = []
    monkeypatch.setattr(omr, "_end", lambda process: (ended.append(process.pid), process.kill()))
    script = tmp_path / "stub.py"
    script.write_text("import time\ntime.sleep(60)\n", encoding="utf-8")
    watch = Watch()
    stop = threading.Timer(0.5, watch.stop)
    stop.start()
    with pytest.raises(RuntimeError, match="stopped"):
        omr._run_shared(tmp_path / "m", tmp_path / "out.xml", stub_workers, 3, watch)
    stop.join()
    assert len(set(ended)) == 3


def test_a_line_a_worker_is_in_the_middle_of_writing_stops_nothing(tmp_path):
    said = tmp_path / "progress0.txt"
    said.write_bytes("page 0 1\nMúsica".encode()[:-5])  # cut inside the ú
    assert merged([said], 2)[1] == 0.5
