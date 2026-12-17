"""Check the demo against the real sample without a browser, server or TTS model."""

import json
from pathlib import Path
from types import ModuleType
import wave

from openpyxl import Workbook
import pytest

from sme_valuation.excel import workbook
from sme_valuation.football import football_field
from sme_valuation.models import Case
from sme_valuation.valuation import evaluate


@pytest.fixture
def demo(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> ModuleType:
    monkeypatch.syspath_prepend(str(Path(__file__).resolve().parents[1]))
    from scripts import record_demo

    monkeypatch.setattr(record_demo, "WORK", tmp_path)
    return record_demo


def test_walkthrough(demo: ModuleType, case: Case) -> None:
    scenes = json.loads((demo.ROOT / "scripts/demo_narration.json").read_text())
    assert 7 <= len(scenes) <= 10
    assert len({s["id"] for s in scenes}) == len(scenes)
    assert scenes[0]["action"] == "title" and scenes[-1]["action"] == "credits"
    for scene in scenes:
        assert callable(getattr(demo.Walkthrough, scene["action"]))
        assert 0 < len(scene["caption"]) <= 65
        assert scene["narration"].strip() and "\n" not in scene["narration"]

    original = evaluate(case)
    assert case.asking_price == 3_750_000
    assert round(original.base.enterprise) == 3_689_109
    assert original.flows.FCFF.iloc[[0, -1]].round(-4).tolist() == [400_000, 490_000]

    case.capital.company_premium = .035
    case.ebitda_range[1] = 4.5
    updated = evaluate(case)
    assert updated.rate == pytest.approx(.14975)
    assert round(updated.base.enterprise) == 3_462_700
    assert round(updated.base.equity) == 3_012_700
    labels = {a.text for a in football_field(updated).layout.annotations}
    assert {"$3.52m", "Asking $3.75m"} <= labels
    assert all(updated.ranges.High.iloc[1:3] < case.asking_price)
    for row in updated.ranges.iloc[3:].itertuples():
        assert row.Low < case.asking_price < row.High

    path = demo.WORK / "valuation.xlsx"
    path.write_bytes(workbook(updated))
    card = demo.workbook_card(path)
    assert card.count("<tr>") == 6
    assert "A$3,519,000" in card and "Football field" in card


def test_missing_summary_table(demo: ModuleType) -> None:
    path = demo.WORK / "empty.xlsx"
    book = Workbook()
    book.active.title = "Summary"
    book.save(path)
    with pytest.raises(ValueError, match="Missing valuation ranges"):
        demo.workbook_card(path)


@pytest.mark.parametrize("seconds", [5, 7, 10])
def test_scene_timing(demo: ModuleType, monkeypatch: pytest.MonkeyPatch, seconds: int) -> None:
    """Stub only external tools. Include different voice speeds and rounding."""
    def synthesise(command: list, *, input: str, **kwargs: object) -> None:
        folder = Path(command[command.index("-d") + 1])
        for i, _ in enumerate(input.splitlines()):
            (folder / f"{i + 1}.wav").touch()

    def convert(*args: object) -> None:
        effect = str(args[args.index("-af") + 1])
        tempo = 1 if effect == "anull" else float(effect.split("=")[1])
        with wave.open(str(args[-1]), "wb") as clip:
            clip.setparams((1, 2, 48000, 0, "NONE", ""))
            clip.writeframes(bytes(2 * round(48000 * seconds / tempo)))

    monkeypatch.setattr(demo.subprocess, "run", synthesise)
    monkeypatch.setattr(demo, "duration", lambda path: seconds)
    monkeypatch.setattr(demo, "ffmpeg", convert)
    scenes = demo.narrate("sample")
    assert scenes[0]["start"] == 0
    assert 60 <= sum(s["narration_seconds"] for s in scenes) <= scenes[-1]["end"] <= 90
    for prev, following in zip(scenes, scenes[1:]):
        assert prev["end"] == following["start"]
        assert prev["end"] * demo.FPS == pytest.approx(round(prev["end"] * demo.FPS))
    with wave.open(str(demo.WORK / "voice.wav")) as audio:
        assert audio.getnframes() == round(scenes[-1]["end"] * 48000)
    assert demo.ass_time(59.999) == "0:01:00.00"
    assert demo.ass_time(68.25) == "0:01:08.25"


def test_first_clean_frame(demo: ModuleType, monkeypatch: pytest.MonkeyPatch) -> None:
    pixels = bytes([255, 78, 255, 79, 80, 81, 238])
    monkeypatch.setattr(demo.subprocess, "check_output", lambda args: pixels)
    assert demo.first_title_frame(Path("sample.webm")) == 6
    pixels = bytes([255, 255, 255])
    with pytest.raises(RuntimeError, match="marker missing"):
        demo.first_title_frame(Path("sample.webm"))
