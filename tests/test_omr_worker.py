"""The worker that runs homr, with homr replaced by a stand-in: no model is run in the tests."""

import io
import sys
import types
from xml.etree import ElementTree

import numpy
import pytest

from euterpes import omr_worker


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
    """A stand-in for homr: each staff of a page is read, a page named bad.png fails."""

    class FilePaths:
        def __init__(self):
            self.encoder_path, self.decoder_path = "own encoder", "own decoder"

    class Config:
        def __init__(self):
            self.filepaths = FilePaths()

    def parse_staffs(debug, staffs):
        return [staff_parsing.parse_staff_image() for row in staffs for _ in row.staffs]

    def process_image(picture, config, arguments):
        if picture.endswith("bad.png"):
            raise ValueError("No noteheads or clefs found")
        assert config.transformer_use_gpu is False
        main.parse_staffs(None, [types.SimpleNamespace(staffs=[1, 2])])
        written = picture.replace(".png", ".musicxml")
        with open(written, "w", encoding="utf-8") as out:
            if config.title_detection:  # as homr does: the title in, the rest of the page unread
                page = types.SimpleNamespace(original_image=numpy.zeros((300, 1500, 3), "uint8"))
                title = main.detect_title(page, types.SimpleNamespace(min_y=260)).result(10)
                out.write(f"<score-partwise><work><work-title>{title}</work-title></work>")
                out.write("<part id='P1'><measure><note/></measure></part></score-partwise>")
            else:
                out.write("<score-partwise/>")
        return written

    def process_concat(paths):
        joined = ElementTree.Element("score-partwise", pages=str(len(paths)))
        return joined, None, None

    _module(monkeypatch, "onnxruntime", set_default_logger_severity=lambda level: None)
    _module(monkeypatch, "homr")
    _module(monkeypatch, "homr.segmentation")
    _module(monkeypatch, "homr.segmentation.config", segnet_path_onnx="own segnet")
    _module(monkeypatch, "homr.transformer")
    configs = _module(monkeypatch, "homr.transformer.configs", FilePaths=FilePaths, Config=Config)
    configs.default_config = Config()
    staff_parsing = _module(monkeypatch, "homr.staff_parsing", parse_staff_image=lambda: ["a"])
    main = _module(
        monkeypatch,
        "homr.main",
        ProcessingConfig=types.SimpleNamespace,
        parse_staffs=parse_staffs,
        process_image=process_image,
    )
    _module(monkeypatch, "homr.music_xml_generator", XmlGeneratorArguments=lambda: None)
    _module(monkeypatch, "homr.relieur", process_concat=process_concat)
    monkeypatch.delitem(sys.modules, "rapidocr", raising=False)
    return main


@pytest.fixture
def models(tmp_path):
    folder = tmp_path / "models"
    folder.mkdir()
    for name in ("segnet_1.onnx", "encoder_2.onnx", "decoder_2.onnx"):
        (folder / name).write_bytes(b"model")
    return folder


@pytest.fixture(autouse=True)
def no_words(monkeypatch):
    """No reader of words unless a test brings one."""
    monkeypatch.setattr(omr_worker, "_words", None)


def test_homr_is_pointed_at_the_shipped_models_and_never_loads_its_title_reader(homr, models):
    omr_worker.point_homr_at(models)
    configs = sys.modules["homr.transformer.configs"]
    assert sys.modules["homr.segmentation.config"].segnet_path_onnx == str(models / "segnet_1.onnx")
    assert configs.Config().filepaths.encoder_path == str(models / "encoder_2.onnx")
    assert configs.default_config.filepaths.decoder_path == str(models / "decoder_2.onnx")
    assert sys.modules["rapidocr"].RapidOCR is None


def test_without_a_model_homr_is_not_pointed_anywhere(homr, models):
    (models / "segnet_1.onnx").unlink()
    with pytest.raises(FileNotFoundError):
        omr_worker.point_homr_at(models)


def test_one_page_is_written_where_asked_with_its_progress(homr, tmp_path):
    picture = tmp_path / "page.png"
    told = io.StringIO()
    assert omr_worker.read([str(picture)], tmp_path / "out.musicxml", told)
    assert (tmp_path / "out.musicxml").read_text(encoding="utf-8") == "<score-partwise/>"
    shares = [float(line) for line in told.getvalue().split()]
    assert shares == [0.4, 0.7, 1.0, 1.0], "staves found, each of two staves read, the page"


def test_the_pages_read_are_joined_and_a_page_that_fails_is_left_out(homr, tmp_path):
    pages = [str(tmp_path / name) for name in ("one.png", "bad.png", "three.png")]
    told = io.StringIO()
    assert omr_worker.read(pages, tmp_path / "out.musicxml", told)
    joined = ElementTree.parse(tmp_path / "out.musicxml").getroot()
    assert joined.get("pages") == "2"
    assert "failed bad.png: No noteheads or clefs found" in told.getvalue()


def test_when_no_page_can_be_read_nothing_is_written(homr, tmp_path):
    assert not omr_worker.read(
        [str(tmp_path / "bad.png")], tmp_path / "out.musicxml", io.StringIO()
    )
    assert not (tmp_path / "out.musicxml").exists()


def test_the_worker_misused_says_how_to_use_it(capsys):
    assert omr_worker.main(["only", "two"]) == 2
    assert "PICTURE" in capsys.readouterr().err


def _reads(*lines):
    """A reader of words that finds ``(text, left, top, height)`` lines, as RapidOCR gives them."""

    def reader(image):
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


def test_only_the_first_page_is_asked_for_words(homr, tmp_path, monkeypatch):
    asked = []

    def reader(image):
        asked.append(image.shape)
        return None

    monkeypatch.setattr(omr_worker, "_words", reader)
    pages = [str(tmp_path / name) for name in ("one.png", "two.png")]
    assert omr_worker.read(pages, tmp_path / "out.musicxml", io.StringIO())
    assert asked == [(260, 1500, 3)], "once, and only above the first staff"


def test_a_reader_that_fails_costs_the_page_its_words_and_nothing_else(homr, tmp_path, monkeypatch):
    def reader(image):
        raise RuntimeError("model refused")

    monkeypatch.setattr(omr_worker, "_words", reader)
    told = io.StringIO()
    assert omr_worker.read([str(tmp_path / "page.png")], tmp_path / "out.musicxml", told)
    assert "words not read: model refused" in told.getvalue()
    assert (tmp_path / "out.musicxml").exists()


def test_the_word_models_are_loaded_from_the_models_folder_and_nowhere_else(
    homr, models, monkeypatch
):
    made = []

    class RapidOCR:
        def __init__(self, params):
            made.append(params)

    _module(monkeypatch, "rapidocr", RapidOCR=RapidOCR)
    omr_worker.point_homr_at(models)
    assert omr_worker._words is None, "without its models there is no reader"
    for name in omr_worker.WORD_MODELS:
        (models / name).write_bytes(b"model")
    _module(monkeypatch, "rapidocr", RapidOCR=RapidOCR)  # the first call put a stand-in there
    omr_worker.point_homr_at(models)
    assert omr_worker._words is not None
    assert made[0]["Det.model_path"] == str(models / "PP-OCRv6_det_small.onnx")
    assert made[0]["Rec.model_path"] == str(models / "PP-OCRv6_rec_small.onnx")
    assert made[0]["Cls.model_path"] == str(models / "ch_ppocr_mobile_v2.0_cls_mobile.onnx")
