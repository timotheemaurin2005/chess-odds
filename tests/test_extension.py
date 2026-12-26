"""The browser extension must give the same odds as the Python model."""
import json
import shutil
import subprocess
from pathlib import Path

import joblib
import numpy as np
import pytest

from chessodds.factors import player_exposures
from chessodds.features import k_from_rd, points
from chessodds.fetch import parse
from chessodds.odds import breakdown, odds


@pytest.mark.skipif(not shutil.which("node"), reason="needs Node.js")
def test_extension_matches_python():
    cases = [(m, t, tc, c, *rds) for m, t in [(1200, 1250), (400, 900), (2600, 2100)] for tc in ("bullet", "blitz", "rapid")
             for c in ("white", "black", None) for rds in ((45, 45), (150, 60), (50, 200))]
    script = """const {pregameOdds} = require("./extension/odds.js"), model = require("./extension/model.js");
    console.log(JSON.stringify(JSON.parse(process.argv[1]).map((c) => pregameOdds(model, ...c))))"""
    out = subprocess.run(["node", "-e", script, json.dumps(cases)], capture_output=True, text=True, check=True)
    saved = joblib.load("models/model.joblib")
    for (mine, theirs, tc, colour, my_rd, their_rd), js in zip(cases, json.loads(out.stdout)):
        py = odds(saved, {"rating": mine, "k": k_from_rd(my_rd)}, {"rating": theirs, "k": k_from_rd(their_rd)}, tc,
                  (colour or "random").capitalize())
        assert np.allclose([js["win"], js["draw"], js["loss"]], py)
        assert np.allclose(js["points"], points(mine - theirs, k_from_rd(my_rd, mine - theirs, saved["k"][tc])))


def test_extension_asks_for_no_permissions():
    manifest = json.loads(Path("extension/manifest.json").read_text())
    assert not {"permissions", "host_permissions", "background"} & manifest.keys()


def archive(name, seed, n=70):
    """Made-up games in chess.com's format, including ones both sides must skip."""
    rng = np.random.default_rng(seed)
    moves = ["e4", "Nxd5", "O-O", "exd8=Q+", "Rfe1", "Qxf7#", "O-O-O", "Bb5+", "h4", "N1c3"]
    games = []
    for i in range(n):
        white, end = bool(rng.random() < 0.5), 1_765_000_000 + i * 4000
        mine, theirs = [("win", "resigned"), ("checkmated", "win"), ("timeout", "win"), ("repetition", "repetition")][rng.integers(4)]
        if i >= n - 3:
            mine, theirs = "resigned", "win"  # end on a losing streak
        me, opp = {"username": name.upper(), "rating": int(1500 + rng.integers(-40, 40)), "result": mine}, {
            "username": "x", "rating": int(1500 + rng.integers(-60, 60)), "result": theirs}
        text = " ".join(f"{j // 2 + 1}{'.' if j % 2 == 0 else '...'} {moves[rng.integers(10)]} {{[%clk 0:02:5{j % 10}.3]}}"
                        for j in range(rng.integers(4, 90)))
        t = np.datetime64(end - 300, "s").item()
        games.append({"uuid": f"{name}{i}", "url": f"https://www.chess.com/game/live/{1000 + i}", "end_time": end,
                      "rated": i % 9 != 0, "rules": "chess960" if i % 11 == 0 else "chess", "time_control": "180",
                      "time_class": ["blitz", "rapid", "daily"][rng.choice(3, p=[0.6, 0.3, 0.1])],
                      "white": me if white else opp, "black": opp if white else me,
                      "pgn": f'[UTCDate "{t:%Y.%m.%d}"]\n[UTCTime "{t:%H:%M:%S}"]\n[ECO "{["C50", "B20", "D00"][i % 3]}"]\n\n{text} 1-0\n'})
    return games


@pytest.mark.skipif(not shutil.which("node"), reason="needs Node.js")
@pytest.mark.parametrize("colour", ["white", "black", None])
def test_breakdown_matches_python(colour, tmp_path):
    saved = joblib.load("models/model.joblib")
    if "full" not in saved:
        pytest.skip("no factors were kept")
    full, names = saved["full"], ("ann", "bob")
    archives = [archive(n, seed) for seed, n in enumerate(names)]
    rows = [[p[0] for g in games if (p := parse(g, n))] for games, n in zip(archives, names)]
    start = rows[0][-6]["start"]  # a game in the middle: later ones must not count
    (tmp_path / "games.json").write_text(json.dumps(archives))
    script = """const o = require("./extension/odds.js"), {full} = require("./extension/model.js");
    const [file, start, colour] = process.argv.slice(1);
    const games = JSON.parse(require("fs").readFileSync(file)).map((a, i) => a.map((g) => o.parseGame(g, ["ann", "bob"][i])).filter(Boolean));
    const points = games.map((g) => o.factorPoints(full, g, Number(start), "blitz"));
    console.log(JSON.stringify([games.map((g) => g.length),
      o.factorBreakdown(full, 1520, 1480, "blitz", colour || null, ...points, 60, 45)]))"""
    out = subprocess.run(["node", "-e", script, str(tmp_path / "games.json"), str(start), colour or ""],
                         capture_output=True, text=True, check=True)
    counts, js = json.loads(out.stdout)
    assert counts == [len(r) for r in rows] and all(20 < c < 70 for c in counts)
    me, opp = ({"rating": rating, "k": k_from_rd(rd), "factors": {
        w: player_exposures(r, start, "blitz", w, full["scale"], full["beta"]).to_dict() for w in (True, False)}}
        for r, rating, rd in zip(rows, (1520, 1480), (60, 45)))
    py = breakdown(saved, me, opp, "blitz", (colour or "random").capitalize())
    assert [row[0] for row in js] == list(py)
    assert np.allclose([row[1] for row in js], list(py.values()))
