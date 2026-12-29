"""Drives the real app with chess.com replaced by made-up histories."""
import json
from datetime import datetime, timezone
from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

import chessodds.fetch as fetch

pytestmark = pytest.mark.skipif(not Path("models/model.joblib").exists(), reason="needs a trained model")


def fake_month(username, month):
    n = {"regular": 30, "newbie": 3}.get(username, 0)
    now = datetime.now(timezone.utc).timestamp()
    if month != fetch.recent_months()[-1]:
        return []
    return [({"gid": str(i), "start": now - (n - i) * 3600, "end": now - (n - i) * 3600 + 300, "tc": "blitz",
              "white": i % 2, "score": float(i % 2), "post": 1200 + 8 * (i % 2), "opp_post": 1200, "result": "win",
              "opening": "C5", "plies": 60, "castle": 6, "caps": 3, "qtrade": 0, "low_time": 0, "accuracy": None}, "x") for i in range(n)]


def look_up(monkeypatch, me, opponent):
    monkeypatch.setattr(fetch, "fetch_month", fake_month)
    monkeypatch.setattr(fetch, "get", lambda path: {"chess_blitz": {"last": {"rd": 45}}})
    app = AppTest.from_file("../app.py", default_timeout=30).run()
    app.text_input[0].set_value(me)
    app.text_input[1].set_value(opponent)
    app.button[0].click().run()
    assert not app.exception
    return app


def test_two_known_players(monkeypatch):
    app = look_up(monkeypatch, "Regular", "regular")
    assert not app.error and len(app.metric) == 14
    passed = json.loads(Path("docs/final_test.json").read_text())["passed"]
    assert ("What moves your odds" in [s.value for s in app.subheader]) == passed  # factors appear only if they passed
    assert passed or "ratings only" in app.info[0].value


def test_short_history_falls_back(monkeypatch):
    app = look_up(monkeypatch, "regular", "newbie")
    assert not app.error and  "fewer than 10" in app.info[0].value


@pytest.mark.parametrize("name, message", [("ghost", "No rated blitz games"), ("../x", "Enter two"), ("", "Enter two")])
def test_bad_names(monkeypatch, name, message):
    assert message in look_up(monkeypatch, "regular", name).error[0].value


def test_key_findings_match_the_results():
    """The sentences name a direction, so they must be rewritten if a rerun flips a sign."""
    factors = json.loads(Path("docs/factors.json").read_text())["factors"]
    assert factors["early_captures"]["weight"] > 0 and factors["opening_edge"]["weight"] > 0 and factors["queen_trades"]["weight"] < 0
    assert json.loads(Path("docs/streaks.json").read_text())["vs_current_rating"]["after_5plus_losses"]["effect"] < 0
    app = AppTest.from_file("../app.py", default_timeout=30).run()
    assert not app.exception and "Key findings" in [s.value for s in app.subheader]
