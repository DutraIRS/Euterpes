"""The worker that runs homr, with homr replaced by a stand-in: no model is run in the tests."""

import io
import sys
import types
from xml.etree import ElementTree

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
        assert config.title_detection is False and config.transformer_use_gpu is False
        main.parse_staffs(None, [types.SimpleNamespace(staffs=[1, 2])])
        written = picture.replace(".png", ".musicxml")
        with open(written, "w", encoding="utf-8") as out:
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
