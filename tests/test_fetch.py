import random

from analysis import final_sample
from analysis.final_sample import load_seen, seen_list
from chessodds.fetch import DEV, DEV_TARGETS, FINAL_TARGETS, connect, hasher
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
    db, names = connect(tmp_path / "g.db"), hasher("salt")
    db.executemany("INSERT INTO seeds VALUES (?, 0)", [(names(f"s{i}"),) for i in range(1010)])
    db.executemany("INSERT INTO targets VALUES (?, ?, ?, ?, 0, 'blitz', 1)", [(g, *map(names, p)) for g, *p in [
        ("dev", "s5", "s5", "x"), ("clean", "s1007", "s1007", "new"), ("shared opponent", "s1008", "x", "s1008"),
        ("against a tuning player", "s1009", "s1009", "s900")]])
    assert db.execute(f"SELECT count(*) FROM ({DEV})").fetchone()[0] == 1006
    assert [r["gid"] for r in db.execute(DEV_TARGETS)] == ["dev"]
    load_seen(db, seen_list(db)[1])  # as sent to GitHub
    assert db.execute("SELECT count(*) FROM seen").fetchone()[0] == 1007
    assert [r["gid"] for r in db.execute(FINAL_TARGETS)] == ["clean"]


def test_final_sample_is_balanced_and_skips_tuning_players(tmp_path, monkeypatch):
    """A made-up site where country lists hold no one above 1500, as good as true of chess.com."""
    db, pid_of, added = connect(tmp_path / "g.db"), hasher("salt"), []
    rng = random.Random(0)
    names = [f"{rng.randrange(1500)}-{i}" for i in range(4000)]
    db.executemany("INSERT INTO seen VALUES (?)", [(pid_of(n)[:10],) for n in names[:500]])

    def add(db, pid_of, name, band):
        if rng.random() < 0.1:
            raise RuntimeError("site down")
        added.append(name)
        near = [max(100, int(name.split("-")[0]) + rng.randrange(-200, 400)) for _ in range(20)]
        return [({"opp_post": r}, f"{r}-{name}{i}") for i, r in enumerate(near)]
    monkeypatch.setattr(final_sample, "country_names", lambda: names)
    monkeypatch.setattr(final_sample, "seed_band", lambda n: final_sample.band_of(int(n.split("-")[0])))
    monkeypatch.setattr(final_sample, "add_seed", add)
    monkeypatch.setattr(final_sample, "drain", lambda *a: None)
    assert set(final_sample.collect(db, pid_of, per_band=30).values()) == {30}
    assert len(set(added)) == len(added) == 210 and not set(added) & set(names[:500])
