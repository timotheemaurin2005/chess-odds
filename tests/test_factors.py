import numpy as np
import pandas as pd

from chessodds.factors import (CONTROLS, FACTORS, contributions, exposures, payoffs, player_exposures, regress,
                               scaling, standardise)
from chessodds.features import BASE, add_pre_ratings, expected, k_factor
from chessodds.odds import PairModel, breakdown, odds


def history(n=80, seed=0, pid="p"):
    rng = np.random.default_rng(seed)
    rating, rows = 1500.0, []
    for i in range(n):
        s = float(rng.choice([0, 0.5, 1], p=[0.47, 0.05, 0.48]))
        rating += 16 * (s - 0.5)
        rows.append({"pid": pid, "gid": f"{pid}{i}", "start": i * 3000.0 + 600 * (i % 7), "end": i * 3000.0 + 600 * (i % 7) + 300,
                     "tc": ["blitz", "rapid"][i % 5 == 0], "white": i % 2, "score": s, "post": rating, "opp_post": 1500.0,
                     "result": "win", "opening": ["C5", "B2", "D0"][i % 3], "plies": float(rng.integers(20, 120)),
                     "castle": float(rng.integers(4, 15)) if i % 4 else np.nan, "caps": float(rng.integers(0, 8)),
                     "qtrade": float(rng.random() < 0.3), "low_time": float(rng.random() < 0.2),
                     "accuracy": float(rng.uniform(50, 95)) if i % 3 else np.nan})
    return pd.DataFrame(rows)


COLS = CONTROLS + FACTORS


def test_result_and_later_games_cannot_change_exposures():
    games = history()
    clean = exposures(games).set_index("gid").loc["p60", COLS].astype(float)
    changed = games.copy()
    changed.loc[60:, ["score", "post", "opp_post", "plies", "caps", "qtrade", "castle", "accuracy"]] = [1, 2900, 100, 5, 9, 1, 1, 99]
    changed.loc[60:, "opening"] = "A0"
    pd.testing.assert_series_equal(exposures(changed).set_index("gid").loc["p60", COLS].astype(float), clean)


def test_other_players_cannot_change_exposures():
    one, both = history(), pd.concat([history(seed=1, pid="a"), history(), history(seed=2, pid="z")])
    a = exposures(one).set_index("gid")[COLS].astype(float)
    pd.testing.assert_frame_equal(exposures(both).query("pid == 'p'").set_index("gid")[COLS].astype(float), a)


def test_exposures_match_the_slow_versions():
    games = history()
    row = exposures(games).set_index("gid").loc["p60"]
    past = add_pre_ratings(games.iloc[:60].to_dict("records"))
    assert np.isclose(row.form10, np.mean([g["score"] - expected(g["pre"] - g["opp_pre"]) for g in past[-10:]]))
    assert np.isclose(row.unsettled, np.log(max(k_factor(past, games.tc[60]) / 16, 1)))
    assert np.isclose(row.early_captures, games.caps[10:60].mean())
    assert np.isclose(row.castle_move, games.castle[10:60].mean())


def test_app_uses_the_same_exposures():
    games = pd.concat([history(seed=s, pid=str(s)) for s in range(5)], ignore_index=True)
    d = exposures(games)
    scale, beta = scaling(d[d.usable]), {f: 1.0 for f in FACTORS}
    me = games[games.pid == "3"].drop(columns="pid")
    g = me.iloc[60]
    app = player_exposures(me.to_dict("records")[:70], g.start, g.tc, bool(g.white), scale, beta)
    want = contributions(standardise(d[d.gid == "360"], scale), beta).iloc[0]
    assert np.allclose(app, want)


def panel(payoff, n=40000):
    rng = np.random.default_rng(0)
    z = pd.DataFrame(rng.normal(size=(n, len(COLS))), columns=COLS)
    d = pd.DataFrame({"pid": rng.integers(0, 300, n), "start": rng.uniform(0, 8 * 7 * 86400, n),
                      "score": (rng.random(n) < 0.5 + payoff / 100 * z.form10).astype(float)})
    return d, z


def test_known_payoff_is_recovered():
    d, z = panel(3)
    table, weekly = payoffs(d, z, FACTORS)
    assert abs(table.payoff.form10 - 3) < 0.8 and table.t.form10 > 8 and len(weekly) == 8
    assert abs(table.weekly_payoff.form10 - 3) < 0.8


def test_noise_rarely_passes():
    d, z = panel(0)
    assert (payoffs(d, z, FACTORS)[0].t.abs() > 3).sum() == 0


def test_clustering_widens_errors_for_repeated_players():
    rng = np.random.default_rng(0)
    pid = np.repeat(np.arange(200), 50)
    x, noise = (np.repeat(rng.normal(size=200), 50) for _ in range(2))
    y, X = noise + rng.normal(size=10000), pd.DataFrame({"x": x})
    assert abs(regress(y, X, pid)[1].x) < abs(regress(y, X, np.arange(10000))[1].x) / 3


def test_breakdown_adds_up_to_the_odds():
    m = PairModel(factors=True)
    m.theta, m.avg_range, m.scale = np.array([0.1, 0.8, -2, 0, 0, 0, 0.1]), (0, 2), 1
    beta = {"loss_streak": -1.0, "early_captures": 0.7}
    saved = {"full": {"model": m, "columns": [*BASE, "factor_gap"], "beta": beta}}
    me, opp = ({"rating": r, "factors": {c: dict(zip(beta, v)) for c in (True, False)}}
               for r, v in ((1500, (-2.0, 1.0)), (1450, (0.5, -0.3))))
    for colour in ("White", "Black", "Random"):
        win, draw, _ = odds(saved, me, opp, "blitz", colour, history=True)
        parts = breakdown(saved, me, opp, "blitz", colour)
        assert np.isclose(50 + sum(parts.values()), 100 * (win + draw / 2))
        assert parts["Rating"] > 0 > parts["Losing streak"] and parts["Early captures"] > 0
    assert abs(breakdown(saved, me, opp, "blitz")["Losing streak"] + 2.5) < 0.3  # points mean points
