import pytest
import requests

from chessodds import fetch


@pytest.mark.parametrize("error", [requests.ConnectionError, requests.Timeout, requests.exceptions.ChunkedEncodingError])
def test_get_retries_dropped_connections(monkeypatch, error):
    ok = requests.Response()
    ok.status_code, ok._content = 200, b'{"a": 1}'
    replies = [error(), ok]

    def reply(*args, **kwargs):
        r = replies.pop(0)
        if isinstance(r, Exception):
            raise r
        return r

    monkeypatch.setattr(fetch.session, "get", reply)
    monkeypatch.setattr(fetch.time, "sleep", lambda s: None)
    assert fetch.get("x") == {"a": 1}


def test_final_test_players_never_overlap_with_tuning(tmp_path):
    from chessodds.fetch import DEV, DEV_TARGETS, FINAL_TARGETS, connect
    db = connect(tmp_path / "g.db")
    db.executemany("INSERT INTO seeds VALUES (?, 0)", [(f"s{i}",) for i in range(1010)])
    db.executemany("INSERT INTO targets VALUES (?, ?, ?, ?, 0, 'blitz', 1)", [
        ("dev", "s5", "s5", "x"), ("clean", "s1007", "s1007", "new"), ("shared opponent", "s1008", "x", "s1008"),
        ("against a tuning player", "s1009", "s1009", "s900")])
    assert db.execute(f"SELECT count(*) FROM ({DEV})").fetchone()[0] == 1006
    assert [r["gid"] for r in db.execute(DEV_TARGETS)] == ["dev"]
    assert [r["gid"] for r in db.execute(FINAL_TARGETS)] == ["clean"]
