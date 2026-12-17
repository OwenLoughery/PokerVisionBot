"""Tests for the Streamlit app (app/main.py), run with Streamlit's AppTest and the final model."""

import csv
from pathlib import Path

from streamlit.testing.v1 import AppTest

ROOT = Path(__file__).resolve().parents[1]
HAND_PHOTO = ROOT / "app" / "examples" / "hand.jpg"


def start_app():
    return AppTest.from_file(str(ROOT / "app" / "main.py"), default_timeout=120).run()


def click(at, label):
    next(button for button in at.button if button.label == label).click()
    return at.run()


def upload_and_read_hand(at):
    uploader = next(u for u in at.file_uploader if u.label == "Photo of your cards")
    uploader.set_value(("my_cards.jpg", HAND_PHOTO.read_bytes(), "image/jpeg"))
    return click(at, "Read my cards")


def test_sample_hand_is_read_street_by_street():
    at = click(start_app(), "Try the sample hand")
    assert sorted(at.session_state.hole) == ["As", "Js"]
    assert "Preflop: AJs" in [header.value for header in at.subheader]

    board = ["Ah", "9h", "3c", "5h", "9s"]
    for street, cards in [("flop", 3), ("turn", 4), ("river", 5)]:
        at = click(at, f"Read the sample {street}")
        assert at.session_state.board == board[:cards]
    assert "Two pair, aces and nines" in [text.value for text in at.markdown]
    assert not any(button.label.startswith("Read the sample") for button in at.button)
    assert not at.exception


def test_uploaded_photos_are_not_saved_by_default(tmp_path, monkeypatch):
    monkeypatch.delenv("POKERVISIONBOT_LOG_DIR", raising=False)
    monkeypatch.chdir(tmp_path)
    old_log = ROOT / "data" / "derived" / "app_log"  # where the app used to save every photo
    before = set(old_log.rglob("*"))

    at = upload_and_read_hand(start_app())
    assert sorted(at.session_state.hole) == ["As", "Js"]
    assert at.session_state.waiting == []

    click(at, "New hand")  # when logging is on, this is when reads.csv is written
    assert list(tmp_path.iterdir()) == []
    assert set(old_log.rglob("*")) == before


def test_logging_saves_uploads_but_not_sample_photos_when_turned_on(tmp_path, monkeypatch):
    monkeypatch.setenv("POKERVISIONBOT_LOG_DIR", str(tmp_path))
    at = click(start_app(), "Try the sample hand")
    at = click(at, "Read the sample flop")
    at = upload_and_read_hand(at)
    click(at, "New hand")

    assert len(list(tmp_path.glob("*/photos/*.jpg"))) == 1
    with open(next(tmp_path.glob("*/reads.csv")), newline="") as f:
        rows = list(csv.DictReader(f))
    assert len(rows) == 1
    assert rows[0]["street"] == "preflop"
    assert sorted(rows[0]["read"].split()) == ["As", "Js"]


def test_typing_part_of_a_board_does_not_crash():
    at = start_app()
    at.multiselect(key="hole").set_value(["As", "Js"])
    at.multiselect(key="board").set_value(["Ah"]).run()
    assert not at.exception
    assert not any(button.label.startswith("Read the") for button in at.button)
