"""The worker that runs homr, with homr replaced by a stand-in: no model is run in the tests."""

import copy
import io
import sys
import types
from dataclasses import replace
from typing import ClassVar
from xml.etree import ElementTree

import numpy
import pytest

from euterpes import omr_worker
from euterpes.core.importers.musicxml import PIECE
from euterpes.omr_bars import BarLine
from euterpes.omr_wedges import Wedge
from euterpes.omr_words import Head, Line, Staff

NOTES = (
    "<note><pitch><step>C</step><octave>5</octave></pitch><staff>1</staff>"
    "<!-- imgpos: 620, 560 --></note>"
    "<note><pitch><step>E</step><octave>3</octave></pitch><staff>2</staff>"
    "<!-- imgpos: 1800, 800 --></note>"
)
"""A note on each staff of the stand-in's page, where homr says it saw it in the picture."""
BARE = "<score-partwise><part id='P1'><measure number='1'/></part></score-partwise>"
"""A page of which only the bar was read."""


def _staff(left, right, *tops):
    """A staff as homr gives it: its five lines 10 pixels apart from each top, along its grid."""
    lines = [top + 10 * line for top in tops for line in range(5)]
    return types.SimpleNamespace(
        min_x=left,
        min_y=min(lines),
        max_x=right,
        max_y=max(lines),
        grid=[types.SimpleNamespace(x=x, y=lines) for x in (left, right)],
    )


def _module(monkeypatch, name, **members):
    module = types.ModuleType(name)
    for key, value in members.items():
        setattr(module, key, value)
    monkeypatch.setitem(sys.modules, name, module)
    parent, _, child = name.rpartition(".")
    if parent:
        setattr(sys.modules[parent], child, module)
    return module


@pytest.fixture
def homr(monkeypatch):
    """A stand-in for homr: each staff of a page is read, a page named bad.png fails.

    A page holds a system of two staves, its first at 260 pixels down; homr sees the page at
    half the size of the picture.
    """

    class FilePaths:
        def __init__(self):
            self.encoder_path, self.decoder_path = "own encoder", "own decoder"

    class Config:
        def __init__(self):
            self.filepaths = FilePaths()

    def parse_staffs(debug, staffs, **options):
        return [staff_parsing.parse_staff_image() for row in staffs for _ in row.staffs]

    def process_image(picture, config, arguments):
        if picture.endswith("bad.png"):
            raise ValueError("No noteheads or clefs found")
        assert config.transformer_use_gpu is False
        page = types.SimpleNamespace(original_image=numpy.zeros((1000, 1500, 3), "uint8"))
        upper, lower = (_staff(100, 1400, top) for top in (260, 380))
        title = main.detect_title(page, upper).result(10) if config.title_detection else ""
        main.parse_staffs(
            page,
            [types.SimpleNamespace(staffs=[upper, lower])],
            page_to_input_image=lambda point: (2 * point[0], 2 * point[1]),
        )
        written = picture.replace(".png", ".musicxml")
        with open(written, "w", encoding="utf-8") as out:
            if config.title_detection:  # as homr does: the title in, where each note was seen
                out.write(f"<score-partwise><work><work-title>{title}</work-title></work>")
                out.write(f"<part id='P1'><measure>{NOTES}</measure></part></score-partwise>")
            else:
                out.write(BARE)
        return written

    _module(
        monkeypatch,
        "onnxruntime",
        set_default_logger_severity=lambda level: None,
        InferenceSession=type("InferenceSession", (), {}),
    )
    _module(monkeypatch, "homr")
    _module(monkeypatch, "homr.segmentation")
    _module(monkeypatch, "homr.segmentation.config", segnet_path_onnx="own segnet")
    _module(monkeypatch, "homr.transformer")
    configs = _module(monkeypatch, "homr.transformer.configs", FilePaths=FilePaths, Config=Config)
    configs.default_config = Config()
    staff_parsing = _module(monkeypatch, "homr.staff_parsing", parse_staff_image=lambda: ["a"])
    _module(monkeypatch, "homr.staff_parsing_tromr", Staff2Score=None)
    _module(monkeypatch, "homr.staff_detection", filter_unusual_anchors=lambda anchors: [])
    triangulation = type("DelaunayTriangulation", (), {"find_simplex": lambda self, points: None})
    _module(monkeypatch, "homr.staff_dewarping", DelaunayTriangulation=triangulation)

    def get_model(path="own relations"):
        return path

    class Loaded:
        """A small model of homr's: where it is loaded from is the default of its maker."""

        def __init__(self, path="own"):
            self.path = path

    _module(
        monkeypatch,
        "homr.staff_relations",
        model_path="own relations",
        horizontal_model_path="own pieces",
        get_model=get_model,
        StaffRelationModel=Loaded,
    )
    numbers = type("NumberReader", (), {"__init__": lambda self, path="own": None})
    _module(monkeypatch, "homr.number_recognition", model_path="own numbers", NumberReader=numbers)
    main = _module(
        monkeypatch,
        "homr.main",
        ProcessingConfig=types.SimpleNamespace,
        parse_staffs=parse_staffs,
        process_image=process_image,
    )
    _module(monkeypatch, "homr.music_xml_generator", XmlGeneratorArguments=lambda: None)
    monkeypatch.delitem(sys.modules, "rapidocr", raising=False)
    return main


@pytest.fixture
def models(tmp_path):
    folder = tmp_path / "models"
    folder.mkdir()
    for name in ("segnet_1.onnx", "encoder_2.onnx", "decoder_2.onnx", *SMALL_MODELS):
        (folder / name).write_bytes(b"model")
    return folder


SMALL_MODELS = ("staff_relations_3.onnx", "staff_pieces_4.onnx", "numbers_5.onnx")
"""The models that tell a page's systems, a staff's pieces and a time signature's figures."""


@pytest.fixture(autouse=True)
def no_words(monkeypatch):
    """No reader of words unless a test brings one."""
    monkeypatch.setattr(omr_worker, "_words", None)
    monkeypatch.setattr(omr_worker, "_stars", lambda *_: [])  # the pages here are no pictures


def test_homr_is_pointed_at_the_shipped_models_and_never_loads_its_title_reader(homr, models):
    omr_worker.point_homr_at(models)
    configs = sys.modules["homr.transformer.configs"]
    assert sys.modules["homr.segmentation.config"].segnet_path_onnx == str(models / "segnet_1.onnx")
    assert configs.Config().filepaths.encoder_path == str(models / "encoder_2.onnx")
    assert configs.default_config.filepaths.decoder_path == str(models / "decoder_2.onnx")
    stand_in = sys.modules["rapidocr"].RapidOCR
    assert stand_in | None  # homr's annotations, evaluated where Python is older than 3.14
    with pytest.raises(RuntimeError):
        stand_in()


def test_homr_takes_its_three_small_models_from_the_shipped_ones_too(homr, models):
    """Each is loaded from the default of a function, set when homr was read: none is fetched."""
    omr_worker.point_homr_at(models)
    relations = sys.modules["homr.staff_relations"]
    numbers = sys.modules["homr.number_recognition"]
    shipped = [str(models / name) for name in SMALL_MODELS]
    assert [relations.model_path, relations.horizontal_model_path, numbers.model_path] == shipped
    assert relations.get_model() == shipped[0]
    assert relations.StaffRelationModel().path == shipped[0]
    assert numbers.NumberReader.__init__.__defaults__ == (shipped[2],)
    assert omr_worker.has_models(models)


@pytest.mark.parametrize("name", ["segnet_1.onnx", *SMALL_MODELS])
def test_without_a_model_homr_is_not_pointed_anywhere(homr, models, name):
    (models / name).unlink()
    assert not omr_worker.has_models(models)
    with pytest.raises(FileNotFoundError):
        omr_worker.point_homr_at(models)


def test_one_page_is_written_where_asked_with_its_progress(homr, tmp_path):
    picture = tmp_path / "page.png"
    told = io.StringIO()
    assert omr_worker.read([str(picture)], tmp_path / "out.musicxml", told)
    assert (tmp_path / "out.musicxml").read_text(encoding="utf-8") == BARE
    shares = [float(line) for line in told.getvalue().split()]
    assert shares == [0.4, 0.7, 1.0, 1.0], "staves found, each of two staves read, the page"


def test_the_staff_lines_are_kept_as_traced_in_the_pixels_of_the_picture(
    homr, tmp_path, monkeypatch
):
    kept = []
    monkeypatch.setattr(omr_worker, "_write_found", lambda found, *_rest: kept.append(found))
    omr_worker.read([str(tmp_path / "page.png")], tmp_path / "out.musicxml", io.StringIO())
    traced = kept[0].traced
    assert [line[0][1] for line in traced] == [*range(520, 601, 20), *range(760, 841, 20)]
    assert (traced[0][0][0], traced[0][-1][0]) == (200, 2800)


def test_the_pages_read_are_joined_and_a_page_that_fails_is_left_out(homr, tmp_path):
    pages = [str(tmp_path / name) for name in ("one.png", "bad.png", "three.png")]
    told = io.StringIO()
    assert omr_worker.read(pages, tmp_path / "out.musicxml", told)
    joined = ElementTree.parse(tmp_path / "out.musicxml").getroot()
    assert [bar.get("number") for bar in joined.iter("measure")] == ["1", "2"]
    assert "failed bad.png: No noteheads or clefs found" in told.getvalue()


def test_when_no_page_can_be_read_nothing_is_written(homr, tmp_path):
    assert not omr_worker.read(
        [str(tmp_path / "bad.png")], tmp_path / "out.musicxml", io.StringIO()
    )
    assert not (tmp_path / "out.musicxml").exists()


def test_the_worker_misused_says_how_to_use_it(capsys):
    assert omr_worker.main(["only", "two"]) == 2
    assert "PICTURE" in capsys.readouterr().err


def test_no_page_read_has_an_exit_code_of_its_own_not_a_crashs(homr, models, tmp_path):
    progress, output = tmp_path / "progress.txt", tmp_path / "out.musicxml"
    picture = str(tmp_path / "bad.png")
    code = omr_worker.main([str(models), str(progress), str(output), picture])
    assert code == omr_worker.NOTHING_READ != 1, "Python exits with 1 on an uncaught exception"


def test_a_reading_asked_to_stop_gives_up_after_the_staff_it_is_reading(homr, tmp_path):
    asked = []

    def stopped():
        asked.append(True)
        return len(asked) > 2  # before the page, once its staves are found, then stop

    told = io.StringIO()
    pages = [str(tmp_path / "one.png"), str(tmp_path / "two.png")]
    with pytest.raises(omr_worker.StoppedError):
        omr_worker.read(pages, tmp_path / "out.musicxml", told, stopped)
    assert "failed" not in told.getvalue(), "a stop is not a page that could not be read"
    assert not (tmp_path / "out.musicxml").exists()
    assert len(asked) == 3


def test_homr_keeps_a_small_staff_while_a_page_is_read(homr, tmp_path, monkeypatch):
    """homr drops the anchors of an unusual size: here, all of them."""
    import homr.staff_detection as staff_detection

    usual, process, kept = staff_detection.filter_unusual_anchors, homr.process_image, []
    lines = [
        types.SimpleNamespace(
            staff_fragments=[types.SimpleNamespace(get_center_extrapolated=lambda _x, y=y: y)]
        )
        for y in (100.0, 115.0, 130.0, 145.0, 160.0)
    ]
    small = [
        types.SimpleNamespace(
            symbol=types.SimpleNamespace(center=(x, 130.0)),
            average_unit_size=15.0,
            staff_lines=lines,
        )
        for x in (50.0, 400.0, 900.0)
    ]

    def process_image(*args):
        kept.append(staff_detection.filter_unusual_anchors(small))
        return process(*args)

    monkeypatch.setattr(homr, "process_image", process_image)
    omr_worker.read([str(tmp_path / "one.png")], tmp_path / "out.musicxml", io.StringIO())
    assert kept == [small]
    assert staff_detection.filter_unusual_anchors is usual


def test_the_staves_are_followed_to_their_ends_before_they_are_read(homr, tmp_path, monkeypatch):
    done, parse = [], homr.parse_staffs

    def follow(page, systems):
        done.append((page.shape, [len(system.staffs) for system in systems]))

    def parse_staffs(*args, **options):
        done.append("read")
        return parse(*args, **options)

    monkeypatch.setattr(omr_worker, "follow_staves", follow)
    monkeypatch.setattr(homr, "parse_staffs", parse_staffs)
    omr_worker.read([str(tmp_path / "one.png")], tmp_path / "out.musicxml", io.StringIO())
    assert done[0] == ((1000, 1500), [2])
    assert set(done[1:]) == {"read"}


def test_what_a_reading_wraps_is_put_back_even_when_it_stops(homr, tmp_path):
    """The phone reads page after page in one process: a second reading must not wrap twice."""
    import homr.staff_parsing as staff_parsing

    before = homr.parse_staffs, staff_parsing.parse_staff_image
    omr_worker.read([str(tmp_path / "one.png")], tmp_path / "out.musicxml", io.StringIO())
    assert (homr.parse_staffs, staff_parsing.parse_staff_image) == before
    assert not hasattr(homr, "detect_title"), "what was not there before is not left behind"
    with pytest.raises(omr_worker.StoppedError):
        omr_worker.read(
            [str(tmp_path / "two.png")], tmp_path / "o.musicxml", io.StringIO(), lambda: True
        )
    assert (homr.parse_staffs, staff_parsing.parse_staff_image) == before


def test_a_reading_stopped_before_it_starts_reads_no_page(homr, tmp_path, monkeypatch):
    def never(*arguments):
        raise AssertionError("a page was read")

    monkeypatch.setattr(homr, "process_image", never)
    with pytest.raises(omr_worker.StoppedError):
        omr_worker.read(
            [str(tmp_path / "a.png")], tmp_path / "o.musicxml", io.StringIO(), lambda: True
        )


def test_stale_reading_folders_are_swept_and_the_rest_left(tmp_path, monkeypatch):
    import os

    monkeypatch.setattr(omr_worker.tempfile, "tempdir", str(tmp_path))
    old, fresh, own, other = (
        tmp_path / name
        for name in ("euterpes-scan-old", "euterpes-scan-new", "euterpes-scan-own", "other")
    )
    for folder in (old, fresh, own, other):
        folder.mkdir()
        (folder / "page.png").write_bytes(b"picture")
    (tmp_path / "euterpes-self-test-old").mkdir()
    now = old.stat().st_mtime + omr_worker.STALE_SECONDS + 60
    os.utime(fresh / "page.png", (now, now))  # a page still being written to
    omr_worker.sweep_stale(keep=own, now=now)
    assert not old.exists() and not (tmp_path / "euterpes-self-test-old").exists()
    assert fresh.exists() and own.exists() and other.exists()


def _reads(*lines):
    """A reader of words that finds ``(text, left, top, height)`` lines, as RapidOCR gives them.

    Asked to find words over the whole page, between the staves, it finds none.
    """

    def reader(image, **options):
        if not (options["use_det"] and options["use_rec"]):  # but the header, in one call
            return None
        boxes = [
            numpy.array([[x, y], [x + 12 * len(text), y], [x + 12 * len(text), y + h], [x, y + h]])
            for text, x, y, h in lines
        ]
        return types.SimpleNamespace(
            boxes=boxes, txts=[each[0] for each in lines], scores=[0.99] * len(lines)
        )

    return reader


def test_the_words_of_the_first_page_are_written_into_its_score(homr, tmp_path, monkeypatch):
    monkeypatch.setattr(
        omr_worker,
        "_words",
        _reads(("Gavotte", 650, 40, 45), ("Georg Friedrich Händel", 1000, 120, 30)),
    )
    told = io.StringIO()
    assert omr_worker.read([str(tmp_path / "page.png")], tmp_path / "out.musicxml", told)
    score = ElementTree.parse(tmp_path / "out.musicxml").getroot()
    assert score.findtext("work/work-title") == "Gavotte"
    assert score.findtext("identification/creator[@type='composer']") == "Georg Friedrich Händel"


def test_the_first_page_is_read_for_its_header_and_every_page_for_its_words(
    homr, tmp_path, monkeypatch
):
    asked = []

    def reader(image, **options):
        asked.append((image.shape, options.get("use_rec", True)))
        return None

    monkeypatch.setattr(omr_worker, "_words", reader)
    pages = [str(tmp_path / name) for name in ("one.png", "two.png")]
    assert omr_worker.read(pages, tmp_path / "out.musicxml", io.StringIO())
    assert asked == [
        ((260, 1500, 3), True),  # the header, once, above the first staff
        ((1000, 1500, 3), False),  # where the words are on each page, found before they are read
        ((1000, 1500, 3), False),
    ]


def test_the_words_between_the_staves_are_written_at_the_note_where_they_begin(
    homr, tmp_path, monkeypatch
):
    monkeypatch.setattr(omr_worker, "_words", _reads())
    found = [
        Line("dolce", 300, 310, 370, 334, 0.99),  # under the upper staff, at its note
        Line("cresc.", 880, 430, 960, 454, 0.99),  # under the lower staff
    ]
    monkeypatch.setattr(omr_worker, "_read_lines", lambda reader, image: found)
    assert omr_worker.read([str(tmp_path / "page.png")], tmp_path / "out.musicxml", io.StringIO())
    measure = ElementTree.parse(tmp_path / "out.musicxml").getroot().find("part/measure")
    assert [child.tag for child in measure] == ["direction", "note", "direction", "note"]
    assert [
        (each.findtext("direction-type/words"), each.get("placement"), each.findtext("staff"))
        for each in measure.iter("direction")
    ] == [("dolce", "below", "1"), ("cresc.", "below", "2")]


def test_a_dynamic_read_with_a_word_is_written_as_one(homr, tmp_path, monkeypatch):
    found = Line("f marcato", 300, 310, 370, 334, 0.99)
    monkeypatch.setattr(omr_worker, "_words", _reads())
    monkeypatch.setattr(omr_worker, "_read_lines", lambda reader, image: [found])
    changes = omr_worker._changes

    def with_what_was_read(page):
        page.dynamics = [line for line in page.signs if line.text == "f"]
        page.space = 10.0
        return changes(page)

    monkeypatch.setattr(omr_worker, "_changes", with_what_was_read)
    assert omr_worker.read([str(tmp_path / "page.png")], tmp_path / "out.musicxml", io.StringIO())
    score = ElementTree.parse(tmp_path / "out.musicxml").getroot()
    assert [each.text for each in score.iter("words")] == ["marcato"]
    assert [each.text for each in score.iter("other-dynamics")] == ["f"]


def test_a_bare_8_read_as_a_digit_is_looked_at_as_an_octave_sign(homr, tmp_path, monkeypatch):
    """It is no wider than a fingering, so the reader of words never reads it."""
    eight = Line("8", 300, 250, 310, 270, 0.9)
    monkeypatch.setattr(omr_worker, "_words", _reads())
    monkeypatch.setattr(omr_worker, "_read_lines", lambda reader, image: [])
    monkeypatch.setattr(omr_worker, "digit_boxes", lambda *args: [(300, 250, 310, 270)])
    monkeypatch.setattr(omr_worker, "_read_box", lambda *args, **options: [eight])
    monkeypatch.setattr(omr_worker, "without_look_alikes", lambda read, *_page: read)
    looked_at = []
    monkeypatch.setattr(
        omr_worker,
        "find_shifts",
        lambda picture, signs, lines, space: looked_at.extend(signs) or [],
    )
    (tmp_path / "page.png").write_bytes(b"")
    assert omr_worker.read([str(tmp_path / "page.png")], tmp_path / "out.musicxml", io.StringIO())
    assert [sign.text for sign in looked_at] == ["8"]


def test_a_finger_printed_against_a_tuplets_figure_is_read_as_one(homr, tmp_path, monkeypatch):
    both = Line("45", 300, 50, 322, 70, 0.9, places=((300, 311), (311, 322)))
    monkeypatch.setattr(omr_worker, "_words", _reads())
    monkeypatch.setattr(omr_worker, "_read_lines", lambda reader, image: [])
    monkeypatch.setattr(omr_worker, "digit_boxes", lambda *args: [(300, 50, 322, 70)])
    monkeypatch.setattr(omr_worker, "_read_box", lambda *args, **options: [both])
    seen = []
    monkeypatch.setattr(
        omr_worker, "without_look_alikes", lambda read, *_page: seen.append(read) or read
    )
    (tmp_path / "page.png").write_bytes(b"")
    assert omr_worker.read([str(tmp_path / "page.png")], tmp_path / "out.musicxml", io.StringIO())
    assert [line.text for line in seen[0]] == ["4", "5"]


def test_a_slanted_page_takes_its_staff_space_from_the_lines_homr_traced(monkeypatch):
    """No row of it is dark across a staff, and the box round a slanted staff is too tall."""
    monkeypatch.setattr(omr_worker, "staff_space", lambda image, staves: None)
    slant = types.SimpleNamespace(
        min_x=0,
        max_x=1000,
        grid=[
            types.SimpleNamespace(x=x, y=[top + 10 * line for line in range(5)])
            for x, top in ((0, 100), (1000, 130))
        ],
    )
    system = types.SimpleNamespace(staffs=[slant])
    assert omr_worker._page_space(None, [system], lambda point: (2 * point[0], 2 * point[1])) == 20


def test_only_the_boxes_wide_enough_for_words_are_read():
    def box(left, top, right, bottom):
        return numpy.array([[left, top], [right, top], [right, bottom], [left, bottom]])

    read = []

    def reader(image, use_det, **_choices):
        if use_det:
            found = [box(300, 300, 400, 330), box(500, 300, 520, 330), box(600, -5, 700, -3)]
            return types.SimpleNamespace(boxes=found, txts=None, scores=None)
        read.append(image.shape)
        return types.SimpleNamespace(boxes=None, txts=("dolce",), scores=(0.97,))

    page = numpy.zeros((1000, 1500, 3), "uint8")
    assert omr_worker._read_lines(reader, page) == [Line("dolce", 300, 300, 400, 330, 0.97)]
    assert read == [(34, 104, 3)], "the words with a margin; not a digit, not a sliver off the page"


def test_a_box_is_read_with_the_margin_asked_within_the_page():
    read = []

    def reader(image, use_det, **_choices):
        read.append(image.shape)
        return types.SimpleNamespace(boxes=None, txts=("3",), scores=(0.9,))

    page = numpy.zeros((1000, 1500, 3), "uint8")
    assert omr_worker._read_box(reader, page, 100, 200, 110, 216, margin=5) == [
        Line("3", 100, 200, 110, 216, 0.9)
    ]
    assert omr_worker._read_box(reader, page, 2, 3, 12, 19, margin=5)
    assert read == [(26, 20, 3), (24, 17, 3)], "the margin all round; cut at the page's edge"
    assert omr_worker._read_box(reader, page, 100, 200, 110, 216, margin=5, scale=2) == [
        Line("3", 100, 200, 110, 216, 0.9)
    ], "read doubled, the line keeps the box's place"
    assert read[-1] == (52, 40, 3)


def test_the_surer_of_a_boxs_readings_is_the_digit_read_with_the_higher_score():
    sure = [Line("5", 0, 0, 10, 16, 0.9)]
    unsure = [Line("5", 0, 0, 10, 16, 0.6)]
    assert max([unsure, sure], key=omr_worker._surety) == sure
    assert max([[], [Line("f", 0, 0, 10, 16, 0.99)], unsure], key=omr_worker._surety) == unsure
    assert omr_worker._surety([]) == 0.0


def test_the_header_is_found_and_read_whatever_the_reader_was_last_asked():
    """The reader keeps its last call's choices: the phone reads page after page in one process."""
    asked = []

    def reader(image, **choices):
        asked.append(choices)
        return types.SimpleNamespace(boxes=[], txts=None, scores=None)

    omr_worker._over_the_first_staff(reader, numpy.zeros((100, 200, 3), "uint8"), 50)
    assert asked == [{"use_det": True, "use_cls": True, "use_rec": True, "return_word_box": False}]


def test_a_narrow_box_level_with_a_pedal_sign_is_read_for_its_star():
    def box(left, top, right, bottom):
        return numpy.array([[left, top], [right, top], [right, bottom], [left, bottom]])

    def reader(image, use_det, **_choices):
        if use_det:
            found = [box(300, 300, 360, 330), box(500, 302, 525, 328), box(700, 500, 720, 530)]
            return types.SimpleNamespace(boxes=found, txts=None, scores=None)
        text = "Ped." if image.shape[1] > 50 else "崇"
        return types.SimpleNamespace(boxes=None, txts=(text,), scores=(0.8,))

    page = numpy.zeros((1000, 1500, 3), "uint8")
    assert [line.text for line in omr_worker._read_lines(reader, page)] == ["Ped.", "崇"]


def test_words_that_cannot_be_written_leave_the_notes_as_homr_wrote_them(
    homr, tmp_path, monkeypatch
):
    def refused(*arguments):
        raise ValueError("no room")

    monkeypatch.setattr(omr_worker, "_words", _reads(("Gavotte", 650, 40, 45)))
    monkeypatch.setattr(omr_worker, "write_header", refused)
    told = io.StringIO()
    assert omr_worker.read([str(tmp_path / "page.png")], tmp_path / "out.musicxml", told)
    assert "words not written: no room" in told.getvalue()
    assert len(ElementTree.parse(tmp_path / "out.musicxml").findall("part/measure/note")) == 2


@pytest.mark.parametrize(("sung", "poet"), [({}, None), ({(0, 0): 180.0}, "Heinrich Heine")])
def test_a_poet_is_named_only_where_somebody_sings(sung, poet):
    header = omr_worker.Header("Ich grolle nicht", composer="Schumann", poet="Heinrich Heine")
    score = ElementTree.fromstring("<score-partwise><part-list/></score-partwise>")
    found = omr_worker.PageFound(header=header, sung=sung)
    for _what, change in omr_worker._changes(found):
        change(score)
    assert score.findtext("identification/creator[@type='poet']") == poet


@pytest.mark.parametrize("fails", [False, True])
def test_the_title_told_by_its_place_replaces_the_one_that_homr_wrote(tmp_path, monkeypatch, fails):
    """homr writes the title as the words over the music tell it, before its lines are measured."""

    def placed(header, lines, picture, layout):
        if fails:
            raise ValueError("no ink")
        assert [line.text for line in lines] == ["Hall", "tr"][:1], "a trill is none of them"
        return replace(header, title="Hall", instruction="Lento")

    monkeypatch.setattr(omr_worker, "header_by_place", placed)
    file = tmp_path / "page.musicxml"
    file.write_text(
        "<score-partwise><work><work-title>Lento</work-title></work><part-list/></score-partwise>"
    )
    found = omr_worker.PageFound(
        header=omr_worker.Header("Lento"),
        signs=[Line("Hall", 300, 20, 500, 60), Line("tr", 300, 20, 330, 60)],
        beams=(10.0, numpy.full((900, 1600), 255, "uint8")),
        lines=[[Staff(100, 200, 1400, 240)]],
        size=(1600, 900),
        dpi=300.0,
        space=10.0,
    )
    told = io.StringIO()
    omr_worker._write_found(found, file, told)
    title = ElementTree.parse(file).findtext("work/work-title")
    assert title == ("Lento" if fails else "Hall")
    assert ("titles not placed: no ink" in told.getvalue()) == fails


def test_only_a_first_page_has_its_titles_told_by_their_places(monkeypatch):
    monkeypatch.setattr(omr_worker, "header_by_place", lambda *_: pytest.fail("asked"))
    header = omr_worker.Header("Lento")
    known = {
        "signs": [Line("Hall", 300, 20, 500, 60)],
        "beams": (10.0, numpy.full((900, 1600), 255, "uint8")),
        "lines": [[Staff(100, 200, 1400, 240)]],
        "size": (1600, 900),
    }
    for less in ({"page": 1}, {"signs": None}, {"beams": None}, {"lines": [[]]}, {"size": None}):
        found = omr_worker.PageFound(**{"header": header, **known, **less})
        assert omr_worker._header_by_place(found) is header


def test_a_reader_that_fails_costs_the_page_its_words_and_nothing_else(homr, tmp_path, monkeypatch):
    def reader(image, **options):
        raise RuntimeError("model refused")

    monkeypatch.setattr(omr_worker, "_words", reader)
    told = io.StringIO()
    assert omr_worker.read([str(tmp_path / "page.png")], tmp_path / "out.musicxml", told)
    assert "words not read: model refused" in told.getvalue()
    assert (tmp_path / "out.musicxml").exists()


def test_a_reader_that_fails_is_told_with_the_page_it_failed_on(homr, tmp_path, monkeypatch):
    def reader(image, **options):
        raise RuntimeError("model refused")

    monkeypatch.setattr(omr_worker, "_words", reader)
    told = io.StringIO()
    pictures = [str(tmp_path / name) for name in ("first.png", "second.png")]
    assert omr_worker.read(pictures, tmp_path / "out.musicxml", told)
    said = told.getvalue().splitlines()
    assert "left out second.png: words not read: model refused" in said
    assert omr_worker.left_out_of(said, ["first.png", "second.png"]) == [
        (1, "words not read: model refused"),
        (2, "words not read: model refused"),
    ]


def test_what_was_left_out_of_a_page_is_told_once_and_only_of_the_pages_asked_for():
    said = [
        "0.400",
        "left out page2.png: hairpins not read: no lines",
        "left out page2.png: hairpins not read: no lines",
        "left out page1.png: slurs not written: list index out of range",
        "left out other.png: words not read: model refused",
        "failed page3.png: No staffs found",
    ]
    assert omr_worker.left_out_of(said, ["page1.png", "page2.png", "page3.png"]) == [
        (1, "slurs not written: list index out of range"),
        (2, "hairpins not read: no lines"),
    ]


class _Downloader:
    """RapidOCR's downloader, as a stand-in: it would fetch from the internet."""

    fetched: ClassVar[list] = []

    @classmethod
    def run(cls, input_params):
        cls.fetched.append(input_params)


def _rapidocr(monkeypatch, reader):
    """A stand-in for RapidOCR: its reader, and its downloader where RapidOCR keeps it."""
    _module(monkeypatch, "rapidocr", RapidOCR=reader)
    _module(monkeypatch, "rapidocr.utils")
    _module(monkeypatch, "rapidocr.utils.download_file", DownloadFile=_Downloader)
    monkeypatch.setattr(_Downloader, "run", _Downloader.run)  # put back after the test
    monkeypatch.setattr(_Downloader, "fetched", [])


def test_rapidocr_may_not_download_a_dictionary_its_model_lacks(models, monkeypatch):
    class RapidOCR:
        def __init__(self, params):  # as RapidOCR does for a recogniser without its characters
            sys.modules["rapidocr.utils.download_file"].DownloadFile.run("https://example.com")

    _rapidocr(monkeypatch, RapidOCR)
    for name in omr_worker.WORD_MODELS:
        (models / name).write_bytes(b"model")
    assert omr_worker._words_reader(models) is None, "the words are left unread"
    assert _Downloader.fetched == []


def test_the_shipped_recogniser_holds_its_own_characters():
    """RapidOCR downloads a dictionary for a recogniser without one: a swapped model fails here."""
    from euterpes.paths import engines_dir

    model = engines_dir() / "homr" / "PP-OCRv6_rec_small.onnx"
    if not model.is_file():
        pytest.skip("the word models are not fetched here (tools/fetch_engines.py)")
    onnxruntime = pytest.importorskip("onnxruntime")
    session = onnxruntime.InferenceSession(str(model), providers=["CPUExecutionProvider"])
    assert session.get_modelmeta().custom_metadata_map.get("character")


def test_the_word_models_are_loaded_from_the_models_folder_and_nowhere_else(
    homr, models, monkeypatch
):
    made = []

    class RapidOCR:
        def __init__(self, params):
            made.append(params)

    _rapidocr(monkeypatch, RapidOCR)
    omr_worker.point_homr_at(models)
    assert omr_worker._words is None, "without its models there is no reader"
    for name in omr_worker.WORD_MODELS:
        (models / name).write_bytes(b"model")
    _rapidocr(monkeypatch, RapidOCR)  # the first call put a stand-in there
    omr_worker.point_homr_at(models)
    assert omr_worker._words is not None
    assert made[0]["Det.model_path"] == str(models / "PP-OCRv6_det_small.onnx")
    assert made[0]["Rec.model_path"] == str(models / "PP-OCRv6_rec_small.onnx")
    assert made[0]["Cls.model_path"] == str(models / "ch_ppocr_mobile_v2.0_cls_mobile.onnx")


SECOND_NOTE = (
    "<note><pitch><step>D</step><octave>5</octave></pitch><staff>1</staff>"
    "<!-- imgpos: 1200, 560 --></note>"
)
"""A second note on the upper staff, for a hairpin to end at."""

HAIRPIN = Wedge(300, 305, 590, 320, True)
"""A crescendo under the upper staff of the stand-in's page, from its first note to its second."""


def test_the_hairpins_of_a_page_are_written_from_the_note_they_begin_at_to_the_one_they_end_at(
    homr, tmp_path, monkeypatch
):
    monkeypatch.setitem(globals(), "NOTES", NOTES + SECOND_NOTE)
    monkeypatch.setattr(omr_worker, "_words", _reads())  # homr writes its notes with a title
    asked = []

    def found(page, staves, space):
        asked.append((page.shape, staves, space))
        return [HAIRPIN]

    monkeypatch.setattr(omr_worker, "find_wedges", found)
    assert omr_worker.read([str(tmp_path / "page.png")], tmp_path / "out.musicxml", io.StringIO())
    assert asked == [
        ((1000, 1500, 3), [Staff(100, 260, 1400, 300), Staff(100, 380, 1400, 420)], 10.0)
    ], "the page as homr sees it, its staves in its pixels"
    measure = ElementTree.parse(tmp_path / "out.musicxml").getroot().find("part/measure")
    assert [child.tag for child in measure] == ["direction", "note", "note", "direction", "note"]
    assert [
        (
            each.find("direction-type/wedge").get("type"),
            each.get("placement"),
            each.findtext("staff"),
        )
        for each in measure.iter("direction")
    ] == [("crescendo", "below", "1"), ("stop", "below", "1")]


def test_hairpins_that_cannot_be_found_cost_the_page_nothing_else(homr, tmp_path, monkeypatch):
    def refused(*arguments):
        raise RuntimeError("no lines")

    monkeypatch.setitem(globals(), "NOTES", NOTES + SECOND_NOTE)
    monkeypatch.setattr(omr_worker, "_words", _reads())
    monkeypatch.setattr(omr_worker, "find_wedges", refused)
    told = io.StringIO()
    assert omr_worker.read([str(tmp_path / "page.png")], tmp_path / "out.musicxml", told)
    assert "hairpins not read: no lines" in told.getvalue()
    assert len(ElementTree.parse(tmp_path / "out.musicxml").findall("part/measure/note")) == 3


def test_a_page_whose_hairpins_cannot_be_found_still_knows_its_staves(homr, tmp_path, monkeypatch):
    """Its lines of music, their traced lines and their space: every other reader goes by them."""

    def refused(*arguments):
        raise RuntimeError("no lines")

    def known(find_wedges):
        kept = []
        monkeypatch.setattr(omr_worker, "find_wedges", find_wedges)
        monkeypatch.setattr(omr_worker, "_write_found", lambda found, *_rest: kept.append(found))
        pictures = [str(tmp_path / name) for name in ("first.png", "second.png")]
        omr_worker.read(pictures, tmp_path / "out.musicxml", io.StringIO())
        return [(page.lines, page.traced, page.space, page.page) for page in kept]

    with_hairpins = known(lambda page, staves, space: [])
    assert known(refused) == with_hairpins
    assert [page for *_staves, page in with_hairpins] == [0, 1]
    assert with_hairpins[1][0] == [[Staff(200, 520, 2800, 600), Staff(200, 760, 2800, 840)]]


def test_staves_that_cannot_be_measured_are_what_is_told_and_the_hairpins_stay(
    homr, tmp_path, monkeypatch
):
    def refused(*arguments):
        raise RuntimeError("no rows")

    kept = []
    monkeypatch.setattr(omr_worker, "staff_space", refused)
    monkeypatch.setattr(omr_worker, "find_wedges", lambda page, staves, space: [HAIRPIN])
    monkeypatch.setattr(omr_worker, "_write_found", lambda found, *_rest: kept.append(found))
    told = io.StringIO()
    omr_worker.read([str(tmp_path / "page.png")], tmp_path / "out.musicxml", told)
    assert "staves not measured: no rows" in told.getvalue()
    assert "hairpins not read" not in told.getvalue(), "they were"
    wedges, staves = kept[0].hairpins
    assert wedges == [Wedge(600, 610, 1180, 640, True)]
    assert staves == kept[0].lines == [[Staff(200, 520, 2800, 600), Staff(200, 760, 2800, 840)]]


def test_hairpins_that_cannot_be_written_leave_the_words_written(homr, tmp_path, monkeypatch):
    def refused(*arguments):
        raise ValueError("no room")

    monkeypatch.setitem(globals(), "NOTES", NOTES + SECOND_NOTE)
    monkeypatch.setattr(omr_worker, "_words", _reads())
    monkeypatch.setattr(
        omr_worker, "_read_lines", lambda reader, image: [Line("dolce", 300, 310, 370, 334, 0.99)]
    )
    monkeypatch.setattr(omr_worker, "find_wedges", lambda page, staves, space: [HAIRPIN])
    monkeypatch.setattr(omr_worker, "write_wedges", refused)
    told = io.StringIO()
    assert omr_worker.read([str(tmp_path / "page.png")], tmp_path / "out.musicxml", told)
    assert "hairpins not written: no room" in told.getvalue()
    score = ElementTree.parse(tmp_path / "out.musicxml").getroot()
    assert [each.text for each in score.iter("words")] == ["dolce"]
    assert score.find(".//wedge") is None


def test_a_pianos_two_staves_homr_reads_as_one_are_taken_apart():
    system = types.SimpleNamespace(staffs=[_staff(100, 1400, 200, 300), _staff(100, 1400, 500)])
    assert omr_worker._staves_of(system) == [
        (Staff(100, 200, 1400, 240), 10.0),
        (Staff(100, 300, 1400, 340), 10.0),  # the gap between them is no part of a staff
        (Staff(100, 500, 1400, 540), 10.0),
    ]


def test_every_staff_line_is_traced_as_homr_gave_it():
    system = types.SimpleNamespace(staffs=[_staff(100, 1400, 200, 300), _staff(100, 1400, 500)])
    lines = omr_worker._staff_lines([system])
    assert len(lines) == 15
    assert lines[0] == [(100.0, 200.0), (1400.0, 200.0)]
    assert lines[9] == [(100.0, 340.0), (1400.0, 340.0)]
    assert lines[14] == [(100.0, 540.0), (1400.0, 540.0)]


def test_handwriting_is_read_a_picture_a_line(monkeypatch, tmp_path):
    words = {b"first": "slowly", b"second": "here", b"smudge": None}

    def reader(picture, **how):
        assert how["use_det"] is False  # the picture is one line: nothing to look for
        found = words[picture]
        return types.SimpleNamespace(txts=(found,) if found else None)

    monkeypatch.setattr(omr_worker, "_words_reader", lambda _models: reader)
    pictures = []
    for name in words:
        pictures.append(tmp_path / f"{name.decode()}.png")
        pictures[-1].write_bytes(name)
    output = tmp_path / "read.txt"
    command = [omr_worker.INK_SWITCH, "models", str(output), *map(str, pictures)]
    assert omr_worker.main(command) == 0
    assert output.read_text(encoding="utf-8") == "slowly\nhere"


def test_handwriting_without_a_reader_is_reported(monkeypatch, tmp_path):
    monkeypatch.setattr(omr_worker, "_words_reader", lambda _models: None)
    command = [omr_worker.INK_SWITCH, "models", str(tmp_path / "read.txt"), "line.png"]
    assert omr_worker.main(command) == omr_worker.NOTHING_READ


def test_the_lines_of_a_page_begin_new_systems_and_a_later_page_a_new_page():
    comments = ElementTree.XMLParser(target=ElementTree.TreeBuilder(insert_comments=True))
    score = ElementTree.fromstring(
        "<score-partwise><part id='P1'>"
        "<measure number='1'><note><!-- imgpos: 300, 520 --></note></measure>"
        "<measure number='2'><note><!-- imgpos: 900, 540 --></note></measure>"
        "<measure number='3'><note><!-- imgpos: 300, 1180 --></note></measure>"
        "<measure number='4'><attributes/></measure>"  # no note seen: on the line before
        "</part></score-partwise>",
        comments,
    )
    lines = [
        [Staff(100, 500, 1400, 540), Staff(100, 620, 1400, 660)],
        [Staff(100, 1100, 1400, 1140), Staff(100, 1220, 1400, 1260)],
    ]
    omr_worker._write_breaks(score, lines, page=1)
    marks = [
        (measure.get("number"), [(p.get("new-system"), p.get("new-page")) for p in measure])
        for measure in score.iter("measure")
    ]
    assert marks == [
        ("1", [(None, "yes"), (None, None)]),
        ("2", [(None, None)]),
        ("3", [("yes", None), (None, None)]),
        ("4", [(None, None)]),
    ]
    assert [child.tag for child in score.find("part/measure")] == ["print", "note"]


def test_the_bar_lines_found_on_the_page_end_the_measures_homr_wrote():
    comments = ElementTree.XMLParser(target=ElementTree.TreeBuilder(insert_comments=True))
    score = ElementTree.fromstring(
        "<score-partwise><part id='P1'>"
        "<measure number='1'><note><!-- imgpos: 300, 520 --></note></measure>"
        "<measure number='2'><note><!-- imgpos: 700, 540 --></note></measure>"
        "<measure number='3'><note><!-- imgpos: 1100, 520 --></note></measure>"
        "</part></score-partwise>",
        comments,
    )
    lines = [[Staff(100, 500, 1400, 540), Staff(100, 620, 1400, 660)]]
    signs = [[BarLine(500, 500, 507, 661, "||"), BarLine(900, 500, 910, 661, ":|.")]]
    omr_worker._write_bar_lines(score, signs, lines)
    assert [
        (measure.get("number"), [b.findtext("bar-style") for b in measure.findall("barline")])
        for measure in score.iter("measure")
    ] == [("1", ["light-light"]), ("2", ["light-heavy"]), ("3", [])]


def test_a_piece_beginning_on_a_line_is_marked_at_the_lines_first_measure_with_its_head():
    comments = ElementTree.XMLParser(target=ElementTree.TreeBuilder(insert_comments=True))
    score = ElementTree.fromstring(
        "<score-partwise><part id='P1'>"
        "<measure number='1'><note><!-- imgpos: 300, 520 --></note></measure>"
        "<measure number='2'><note><!-- imgpos: 900, 540 --></note></measure>"
        "<measure number='3'><print new-system='yes'/><attributes/>"
        "<note><!-- imgpos: 300, 1180 --></note></measure>"
        "<measure number='4'><note><!-- imgpos: 900, 1180 --></note></measure>"
        "</part></score-partwise>",
        comments,
    )
    lines = [
        [Staff(100, 500, 1400, 540), Staff(100, 620, 1400, 660)],
        [Staff(100, 1100, 1400, 1140), Staff(100, 1220, 1400, 1260)],
    ]
    omr_worker._write_heads(score, [Head(1, "N. 2.", ("Slowly.", "Then faster."))], lines)
    measures = score.findall("part/measure")
    assert [[child.tag for child in m] for m in measures] == [
        ["note"],
        ["note"],
        ["print", "attributes", "direction", "note"],
        ["note"],
    ]
    direction = measures[2].find("direction")
    assert direction.get("placement") == "above"
    assert direction.findtext("direction-type/other-direction") == PIECE
    assert [(w.text, w.get("font-weight"), w.get("justify")) for w in direction.iter("words")] == [
        ("N. 2.", "bold", "center"),
        ("Slowly.", None, None),
        ("Then faster.", None, None),
    ]


def test_the_pages_layout_is_written_from_its_lines_ink_and_bar_lines():
    comments = ElementTree.XMLParser(target=ElementTree.TreeBuilder(insert_comments=True))
    score = ElementTree.fromstring(
        "<score-partwise><defaults/><part-list/><part id='P1'>"
        "<measure number='1'><attributes><key><fifths>1</fifths></key></attributes>"
        "<note><!-- imgpos: 300, 520 --></note></measure>"
        "<measure number='2'><note><!-- imgpos: 900, 540 --></note></measure>"
        "<measure number='3'><print new-system='yes'/><note><!-- imgpos: 300, 1180 --></note>"
        "</measure></part></score-partwise>",
        comments,
    )
    found = omr_worker.PageFound(
        lines=[
            [Staff(100, 500, 1400, 540), Staff(100, 620, 1400, 660)],
            [Staff(100, 1100, 1400, 1140), Staff(100, 1220, 1400, 1260)],
        ],
        barlines=[
            [BarLine(499, 500, 501, 661, "|"), BarLine(1399, 500, 1401, 661, "|")],
            [BarLine(1399, 1100, 1401, 1261, "|.")],
        ],
        altering=[(148.0, 500.0), (148.0, 1100.0)],
        size=(1600, 1600),
        dpi=254.0,
    )
    omr_worker._write_layout(score, found)
    assert score.findtext("defaults/scaling/millimeters") == "4.00"
    assert score.find(".//key").get("default-x") == "48.0"
    measures = score.findall("part/measure")
    assert [m.get("width") for m in measures] == ["400.00", "900.00", "1300.00"]
    assert measures[0].findtext("print/system-layout/top-system-distance") == "400.00"
    assert measures[2].findtext("print/system-layout/system-distance") == "440.00"
    assert measures[2].findtext("print/staff-layout/staff-distance") == "80.00"
    assert score.findtext("defaults/page-layout/page-height") == "1600.00"
    found.dpi = 72.0  # a camera's word: the page is taken as a sheet of A4, 210 mm wide
    omr_worker._write_layout(score, found)
    assert score.findtext("defaults/scaling/millimeters") == "5.25"
    assert score.findtext("defaults/page-layout/page-width") == "1600.00"
    assert score.findtext("defaults/page-layout/page-height") == "2262.86"


def test_a_page_of_plain_clefs_and_no_rest_has_nothing_to_write_of_its_staves():
    found = omr_worker.PageFound(eights=[[False, False], [False]])
    assert omr_worker._staff_changes(found) == []
    found = omr_worker.PageFound(eights=[[False, True]], rests={(300, 520): 2})
    assert [name for name, _change in omr_worker._staff_changes(found)] == ["clefs", "rests"]


def test_the_footnotes_of_every_page_are_kept_when_the_pages_are_joined(tmp_path):
    """homr's joining keeps the first page's head only: the later pages' credits come along."""
    pages = []
    for number in (1, 2, 3):
        page = tmp_path / f"page{number}.musicxml"
        credit = (
            f"<credit page='{number}'><credit-type>footnote</credit-type>"
            f"<credit-words>({number}) Note.</credit-words></credit>"
            if number > 1
            else ""
        )
        page.write_text(
            f"<score-partwise><work><work-title>T</work-title></work>{credit}<part-list/>"
            "<part id='P1'/></score-partwise>",
            encoding="utf-8",
        )
        pages.append(str(page))
    out = tmp_path / "out.musicxml"
    omr_worker._join(pages, out)
    joined = ElementTree.parse(out).getroot()
    assert [child.tag for child in joined] == ["work", "credit", "credit", "part-list", "part"]
    assert [c.findtext("credit-words") for c in joined.findall("credit")] == [
        "(2) Note.",
        "(3) Note.",
    ]


def test_a_hairpin_that_the_end_of_a_page_cuts_is_one_when_they_are_joined(tmp_path):
    pages = []
    for number, wedge in enumerate(("diminuendo", "")):
        page = tmp_path / f"page{number}.musicxml"
        cut = "<direction-type><wedge type='diminuendo' id='cut-by-the-page'/></direction-type>"
        page.write_text(
            "<score-partwise><part-list/><part id='P1'><measure number='1'>"
            + (f"<direction>{cut}<staff>1</staff></direction>" if wedge else "")
            + "<note><rest/><duration>4</duration><staff>1</staff></note></measure></part>"
            "</score-partwise>",
            encoding="utf-8",
        )
        pages.append(str(page))
    out = tmp_path / "out.musicxml"
    omr_worker._join(pages, out)
    wedges = [each.get("type") for each in ElementTree.parse(out).iter("wedge")]
    assert wedges == ["diminuendo", "stop"]


@pytest.mark.parametrize(
    ("read", "found", "reads"),
    [
        (lambda crop: ("5", 0.95), "5", 2),  # sure at once
        (lambda crop: ("1", 0.99) if crop.shape[1] == 34 else ("?", 0.9), "1", 4),  # more white
        (lambda crop: ("5", 0.95) if crop[0, 0] == 0 else ("h", 0.9), "5", 4),  # lines kept
        (lambda crop: ("0", 0.95) if crop[0, 0] == 0 else ("h", 0.9), "h", 4),  # no late 0
    ],
)
def test_a_box_that_gives_no_sure_digit_is_read_again(read, found, reads):
    numpy = pytest.importorskip("numpy")
    pytest.importorskip("cv2")
    page = numpy.zeros((60, 60), numpy.uint8)  # as it is, with its staff lines
    clean = numpy.full((60, 60), 255, numpy.uint8)
    crops = []

    def reader(crop, **_options):
        crops.append(crop)
        text, score = read(crop)
        return types.SimpleNamespace(txts=[text], scores=[score])

    line = omr_worker._read_digit(reader, page, clean, (20.0, 20.0, 30.0, 40.0))
    assert [item.text for item in line] == [found]
    assert len(crops) == reads


def test_a_box_much_taller_than_wide_is_not_read_again():
    """A natural or a flag: read a third and fourth time it is taken for a 4 or a 2."""
    numpy = pytest.importorskip("numpy")
    pytest.importorskip("cv2")
    page = numpy.full((60, 60), 255, numpy.uint8)
    crops = []

    def reader(crop, **_options):
        crops.append(crop)
        return types.SimpleNamespace(txts=["h"], scores=[0.9])

    omr_worker._read_digit(reader, page, page, (20.0, 10.0, 28.0, 40.0))
    assert len(crops) == 2


@pytest.mark.parametrize(("kinds", "left"), [(("start",), 0), (("start", "stop"), 2)])
def test_a_tremolo_homr_only_began_is_not_written(tmp_path, kinds, left):
    notes = "".join(
        "<note><pitch><step>C</step></pitch><notations><ornaments>"
        f"<tremolo type='{kind}'>3</tremolo></ornaments></notations></note>"
        for kind in kinds
    )
    written = tmp_path / "page.musicxml"
    written.write_text(
        f"<score-partwise><part id='P1'><measure>{notes}</measure></part></score-partwise>",
        encoding="utf-8",
    )
    omr_worker._write_found(omr_worker.PageFound(), written, io.StringIO())
    assert len(list(ElementTree.parse(written).iter("tremolo"))) == left


def test_a_box_says_where_each_letter_of_it_stands():
    """At twice the size: the letters' places are the page's own all the same."""
    numpy = pytest.importorskip("numpy")
    pytest.importorskip("cv2")
    page = numpy.full((200, 400), 255, numpy.uint8)
    page[100:120, 100:130] = page[100:120, 170:200] = 0

    def reader(crop, **_options):
        steps = crop.shape[1] / 4
        columns = types.SimpleNamespace(line_txt_len=steps, word_cols=[[1, 5], [18, 22]])
        return types.SimpleNamespace(txts=["ab cd"], scores=[0.9], word_results=(columns,))

    (line,) = omr_worker._read_box(reader, page, 98, 98, 202, 122, scale=2)
    assert len(line.places) == 4
    (left, _), (_, right), (after, _), (_, last) = line.places
    assert [left, right, after, last] == pytest.approx([100, 130, 170, 200], abs=1.5)
    assert line.ties == ()


def test_a_box_says_where_the_small_tie_between_two_of_its_words_is():
    """Its ink fills the room between them, and they stand apart all the same."""
    numpy = pytest.importorskip("numpy")
    cv2 = pytest.importorskip("cv2")
    page = numpy.full((200, 400), 255, numpy.uint8)
    page[100:130, 100:130] = page[100:130, 150:180] = 0
    cv2.ellipse(page, (140, 133), (16, 7), 0, 0, 180, 0, 2)

    def reader(crop, **_options):
        columns = types.SimpleNamespace(line_txt_len=crop.shape[1] / 4, word_cols=[[1, 5, 16, 20]])
        return types.SimpleNamespace(txts=["ab cd"], scores=[0.9], word_results=(columns,))

    (line,) = omr_worker._read_box(reader, page, 98, 95, 182, 142)
    assert [line.places[1][1], line.places[2][0]] == pytest.approx([130, 150], abs=1.5)
    assert line.ties == pytest.approx([140], abs=1.5)
    (twice,) = omr_worker._to_input(lambda at: (2 * at[0], 2 * at[1]), [line])
    assert twice.ties == pytest.approx([280], abs=3)


def _words_in_a_box(marks, reads):
    """What a box of words is read as, with ``marks`` drawn on the page among its letters.

    ``reads`` says what its picture reads as, and how surely, by whether a bar line is in it.
    """
    numpy = pytest.importorskip("numpy")
    pytest.importorskip("cv2")
    page = numpy.full((300, 500), 255, numpy.uint8)
    for left in (110, 130, 150, 190, 210):
        page[112:130, left : left + 14] = 0
    for left, top, right, bottom in marks:
        page[top:bottom, left:right] = 0

    def reader(crop, **_options):
        text, score = reads[bool((crop[:, 74:80] < 128).all(axis=0).any())]
        letters = [n for n, each in enumerate(text) if not each.isspace()]
        columns = types.SimpleNamespace(line_txt_len=crop.shape[1] / 4, word_cols=[letters])
        return types.SimpleNamespace(txts=[text], scores=[score], word_results=(columns,))

    return omr_worker._read_box(reader, page, 100, 100, 240, 140, of_words=True)


BAR_LINE = (175, 60, 179, 220)


def test_a_bar_line_through_a_line_of_words_is_kept_from_the_reader():
    (line,) = _words_in_a_box([BAR_LINE], {True: ("moalto", 0.9), False: ("mo to", 0.95)})
    assert (line.text, line.score) == ("mo to", 0.95)


def test_a_box_that_reads_more_surely_as_it_is_printed_is_read_so():
    """Where the bar line goes through a letter, that goes with it."""
    (line,) = _words_in_a_box([BAR_LINE], {True: ("molto", 0.95), False: ("mclto", 0.91)})
    assert line.text == "molto"


def test_a_box_of_words_takes_in_the_letter_its_end_cuts():
    (line,) = _words_in_a_box([(236, 112, 250, 130)], {False: ("molto", 0.95)})
    assert line.right == pytest.approx(249, abs=2)
    assert line.left == 100


def test_the_line_of_a_held_syllable_is_a_mark_of_its_line_of_words():
    marks = [BAR_LINE, (228, 128, 330, 130)]
    (line,) = _words_in_a_box(marks, {True: ("moan.", 0.99), False: ("moan", 0.9)})
    assert (line.text, line.held) == ("moan", (pytest.approx(228, abs=2),))
    (twice,) = omr_worker._to_input(lambda at: (2 * at[0], 2 * at[1]), [line])
    assert twice.held == (pytest.approx(456, abs=4),)


def test_a_figure_beside_words_is_read_as_a_line_of_its_own():
    numpy = pytest.importorskip("numpy")
    pytest.importorskip("cv2")
    page = numpy.full((300, 500), 255, numpy.uint8)
    for left, top, right in ((110, 112, 124), (130, 104, 144), (150, 112, 164), (210, 118, 220)):
        page[top:130, left:right] = 0

    def reader(crop, **_options):
        columns = types.SimpleNamespace(line_txt_len=crop.shape[1] / 4, word_cols=[[4, 9, 14, 29]])
        return types.SimpleNamespace(txts=["alo 6"], scores=[0.9], word_results=(columns,))

    found = omr_worker._read_box(reader, page, 100, 100, 230, 140, of_words=True)
    assert [each.text for each in found] == ["alo", "6"]
    (whole,) = omr_worker._read_box(reader, page, 100, 100, 230, 140)
    assert whole.text == "alo 6", "a digit's box holds no words"


def test_a_digit_that_is_a_piece_of_a_verse_is_no_fingering(monkeypatch):
    """The word *o* is read as a 0 as well."""
    score = ElementTree.fromstring(
        "<score-partwise><part id='P1'><measure number='1'><note/></measure></part>"
        "</score-partwise>"
    )
    nought, thumb = Line("0", 200, 290, 212, 308), Line("1", 200, 150, 212, 168)
    placed = []
    monkeypatch.setattr(
        omr_worker,
        "_verses",
        lambda *_args: ([types.SimpleNamespace(lines=(Line("o", 198, 286, 216, 310),))], []),
    )
    monkeypatch.setattr(omr_worker, "place_fingers", lambda found, *_: placed.extend(found) or [])
    staves = [Staff(100, 200, 900, 256)]
    page = omr_worker.PageFound(signs=[nought, thumb], space=14.0)
    omr_worker._write_fingerings(score, ([nought, thumb], staves), page)
    assert placed == [thumb]


def _fingered(*found, **known):
    """The fingerings written of these digits on two notes and a grace note."""
    score = ElementTree.fromstring(
        "<score-partwise><part id='P1'><measure number='1'/></part></score-partwise>"
    )
    for x, sort in ((170, "rest-less"), (600, "rest-less"), (800, "grace")):
        note = ElementTree.SubElement(score[0][0], "note")
        ElementTree.SubElement(note, sort)
        note.append(ElementTree.Comment(f" imgpos: {x}, 230"))
    page = omr_worker.PageFound(space=14.0, **known)
    omr_worker._write_fingerings(score, (list(found), [Staff(100, 200, 900, 256)]), page)
    return [note.findtext(".//fingering") for note in score.iter("note")]


def test_a_pages_number_and_a_grace_notes_stem_are_no_fingerings():
    thumb = Line("1", 594, 170, 606, 188, 0.99)
    corner, stem = Line("2", 164, 150, 176, 168, 0.99), Line("1", 795, 208, 808, 235, 0.9)
    assert _fingered(corner, thumb, stem) == ["2", "1", None]
    assert _fingered(corner, thumb, page=1) == [None, "1", None]


def test_threes_alone_beside_triplets_are_theirs():
    three, thumb = Line("3", 164, 170, 176, 188, 0.99), Line("1", 594, 170, 606, 188, 0.99)
    triplet = Line("3", 394, 290, 406, 308, 0.99)
    assert _fingered(three) == ["3", None, None]
    assert _fingered(three, figures=[replace(triplet, text="6")]) == ["3", None, None]
    assert _fingered(three, figures=[triplet]) == [None, None, None]
    assert _fingered(three, thumb, figures=[triplet]) == ["3", "1", None]
    five = replace(three, text="5")
    assert _fingered(five, figures=[triplet]) == ["5", None, None]
    assert _fingered(five, figures=[triplet, replace(triplet, text="5")]) == [None, None, None]


def test_the_first_pages_header_is_told_by_all_that_was_read_on_it():
    staves = [Staff(100, 400, 1400, 440)]
    tempo, over = Line("Allegro", 200, 360, 300, 384), Line("legato", 700, 360, 780, 384)
    mark = Line("Presto (♩ = 96)", 190, 350, 420, 390)
    trill = Line("tr", 900, 380, 930, 400)
    song = Line("Song", 700, 100, 800, 150)
    page = omr_worker.PageFound(
        between=([Line("dolce", 300, 460, 360, 484)], staves), signs=[tempo, over, trill]
    )
    omr_worker._read_the_head(page, [song], 1500.0)
    assert page.header == omr_worker.Header("Song", instruction="Allegro")
    assert [each.text for each in page.between[0]] == ["dolce", "legato"]
    page = omr_worker.PageFound(between=([], staves), signs=[tempo, over], tempos=([mark], staves))
    omr_worker._read_the_head(page, [Line("Presto", 200, 360, 300, 384)], 1500.0)
    assert page.header == omr_worker.Header(), "the words of a mark are written with it"
    page = omr_worker.PageFound(header=omr_worker.Header("Song"))
    omr_worker._read_the_head(page, [song], 1500.0)
    assert page.header == omr_worker.Header("Song"), "a page without staves keeps what it had"


def test_a_page_can_be_looked_at_without_its_notes_being_read(homr, monkeypatch, tmp_path):
    """Its words and its staff lines come back; homr leaves nothing beside the picture."""
    numpy = pytest.importorskip("numpy")
    pytest.importorskip("cv2")
    from PIL import Image

    picture, own = tmp_path / "page.png", tmp_path / "page.musicxml"
    Image.fromarray(numpy.full((2000, 3000), 255, numpy.uint8)).save(picture, dpi=(254, 254))
    own.write_text("the owner's", encoding="utf-8")

    def reader(image, use_det, **_choices):
        if use_det:  # a line of words, and a letter that stands alone before the staff
            wide, lone = (100, 40, 300, 60), (20, 270, 30, 290)
            boxes = [[(a, b), (c, b), (c, d), (a, d)] for a, b, c, d in (wide, lone)]
            return types.SimpleNamespace(boxes=boxes)
        text = "a song" if image.shape[1] > image.shape[0] else "S"
        return types.SimpleNamespace(txts=[text], scores=[0.9])

    monkeypatch.setattr(omr_worker, "_words", reader)
    monkeypatch.setattr(
        sys.modules["homr.staff_parsing"], "parse_staff_image", lambda: pytest.fail("notes read")
    )
    seen = omr_worker.printed_on(picture, 4)
    assert (seen.page.number, seen.page.width, seen.page.height) == (4, 300, 200)
    assert [word.text for word in seen.page.words] == ["a", "song", "S"]
    assert seen.page.words[0].box.left == pytest.approx(20)  # twice the size homr sees
    assert [[len(staff) for staff in line] for line in seen.staves] == [[5, 5]]
    assert seen.staves[0][0][0][0][1] == pytest.approx(52)
    assert own.read_text(encoding="utf-8") == "the owner's"
    assert sorted(each.name for each in tmp_path.iterdir()) == ["page.musicxml", "page.png"]


def test_a_digit_that_was_read_is_not_read_again_among_the_letters(tmp_path, monkeypatch):
    page = numpy.full((400, 700), 255, numpy.uint8)
    for x in (100, 200, 300, 400):
        page[260:290, x : x + 24] = 0
    picture = tmp_path / "page.png"
    cv2 = pytest.importorskip("cv2")
    cv2.imwrite(str(picture), page)
    read = []
    monkeypatch.setattr(omr_worker, "_words", object())
    monkeypatch.setattr(
        omr_worker, "_read_box", lambda _reader, _page, *box: read.append(box) or []
    )
    known = [
        Line("3", 100, 260, 124, 290, 0.9),
        Line("0", 200, 260, 224, 290, 0.9),  # it may be an o
        Line("1", 300, 260, 324, 290, 0.5),  # the reader is not sure
    ]
    found = omr_worker.PageFound(lines=[[Staff(50, 100, 650, 180)]], space=20.0, signs=known)
    assert omr_worker._letters_read(str(picture), found, io.StringIO()) == []
    assert sorted(left for left, *_rest in read) == [200, 300, 400]


def test_only_figures_the_reader_is_sure_of_are_page_numbers(tmp_path, monkeypatch):
    page = numpy.full((400, 700), 255, numpy.uint8)
    said = {54: "12", 350: "p", 628: "3"}
    for x in said:
        page[10:40, x : x + 20] = 0
    picture = tmp_path / "page.png"
    pytest.importorskip("cv2").imwrite(str(picture), page)
    monkeypatch.setattr(omr_worker, "_words", object())

    def read(_reader, _page, left, *box, margin):
        assert margin == 10
        return [Line(said[left], left, *box, 0.5 if left == 628 else 0.9)]

    monkeypatch.setattr(omr_worker, "_read_box", read)
    found = omr_worker.PageFound(lines=[[], [Staff(50, 100, 650, 180)]], space=20.0)
    numbers = omr_worker._numbers_read(str(picture), found, io.StringIO())
    assert [(line.text, line.left) for line in numbers] == [("12", 54)]


def test_no_page_number_is_looked_for_on_a_page_without_staves(monkeypatch):
    monkeypatch.setattr(omr_worker, "_words", object())
    progress = io.StringIO()
    found = omr_worker.PageFound(lines=[[]], space=20.0)
    assert omr_worker._numbers_read("none.png", found, progress) == []
    assert not progress.getvalue()


@pytest.mark.parametrize("white", [False, True])
def test_the_note_of_a_metronome_mark_is_none_of_the_symbols_as_printed(tmp_path, white):
    """Its head stands close over the staff, and was read as one more note of the first chord."""
    vocabulary = pytest.importorskip("homr.transformer.vocabulary")
    cv2 = pytest.importorskip("cv2")
    page = numpy.full((300, 1000, 3), 255, numpy.uint8)
    for line in range(100, 181, 20):
        page[line : line + 2, 20:980] = 0
    for x, y in ((200, 80), (200, 120), (500, 120)):  # the first is that of the mark
        cv2.ellipse(page, (x, y), (13, 9), 0, 0, 360, (0, 0, 0), 4 if white else -1)
    page[20:80, 211:213] = page[120:190, 188:190] = page[120:190, 488:490] = 0
    page[60:63, 235:255] = page[70:73, 235:255] = 0  # the = after it
    voice = [vocabulary.EncodedSymbol("clef_G2", "_", "_", "_", "_", "upper")]
    voice[0].image_coordinates = (50.0, 140.0)
    for rhythm, pitch, *seen in (
        ("note_4", "B5", 200.0, 80.0),
        ("chord", "_"),
        ("note_4", "D5", 200.0, 120.0),
        ("note_4", "D5", 500.0, 120.0),
    ):
        rhythm = "note_2" if white and rhythm != "chord" else rhythm
        voice.append(vocabulary.EncodedSymbol(rhythm, pitch, "_", "_", "_", "upper"))
        voice[-1].image_coordinates = tuple(seen) or None
    picture = str(tmp_path / "page.png")
    cv2.imwrite(picture, page)

    def pitches(found):
        given = [copy.deepcopy(voice)], picture, [[Staff(20, 100, 980, 180)]], 20.0, [], []
        (out,) = omr_worker._as_printed(*given, page=found)
        return [each.pitch for each in out if each.rhythm.startswith("note")]

    assert pitches(omr_worker.PageFound()) == ["B5", "D5", "D5"]
    mark = Line("\u2669 = 60", 185, 40, 320, 90, 0.9)
    assert pitches(omr_worker.PageFound(tempos=([mark], []))) == ["D5", "D5"]


def test_a_grace_note_passed_over_is_among_the_symbols_as_printed(tmp_path):
    """The steps that mend what homr read are run on the page, one after the other."""
    cv2, numpy = pytest.importorskip("cv2"), pytest.importorskip("numpy")
    vocabulary = pytest.importorskip("homr.transformer.vocabulary")
    page = numpy.full((400, 1000), 255, numpy.uint8)
    for line in range(100, 181, 20):
        page[line : line + 2, 20:980] = 0
    voice = [vocabulary.EncodedSymbol("clef_G2", "_", "_", "_", "_", "upper")]
    voice[0].image_coordinates = (50.0, 140.0)
    for x, y, wide, tall in ((200, 140, 13, 9), (470, 130, 9, 6), (500, 140, 13, 9)):
        cv2.ellipse(page, (x, y), (wide, tall), 0, 0, 360, 0, -1)
        page[y - 7 * tall : y, x + wide - 2 : x + wide] = 0
        if wide == 13:
            voice.append(vocabulary.EncodedSymbol("note_4", "B4", "_", "_", "_", "upper"))
            voice[-1].image_coordinates = (float(x), float(y))
    picture = str(tmp_path / "page.png")
    cv2.imwrite(picture, page)
    lines = [[Staff(20, 100, 980, 180)]]
    (out,) = omr_worker._as_printed([voice], picture, lines, 20.0, [], [], bars=[[]])
    notes = [(each.rhythm, each.pitch) for each in out if each.rhythm.startswith("note")]
    assert notes == [("note_4", "B4"), ("note_8G", "C5"), ("note_4", "B4")]
