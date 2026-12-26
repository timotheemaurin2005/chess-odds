import numpy as np
import pandas as pd

from analysis.streaks import run_before, study
from chessodds.features import expected, k_factor, k_from_rd, points
from chessodds.model import conformal_threshold, split


def test_points_reward_upsets_and_break_even_at_fair_odds():
    win, draw, loss = points(-200, 16)
    assert win > 8 > -loss and draw > 0
    e = expected(-200)
    assert abs(e * win + (1 - e) * loss) < 1e-9


def test_k_factor_recovers_k():
    rating, games = 1500, []
    for i, s in enumerate([1, 0, 1, 1, 0]):
        opp, change = 1520, 16 * (s - expected(rating - 1520))
        rating += change
        games.append({"start": i, "end": i + 0.5, "tc": "blitz", "score": s, "post": rating, "opp_post": opp - change})
    assert abs(k_factor(games, "blitz") - 16) < 1e-6
    assert k_factor(games, "rapid") == 16


def test_k_factor_is_not_inflated_by_easy_wins():
    games = [{"start": i, "end": i + 0.5, "tc": "blitz", "score": 1, "post": 3400 + i, "opp_post": 2800} for i in range(12)]
    assert k_factor(games, "blitz") < 21


def test_conformal_covers():
    rng = np.random.default_rng(0)
    p = rng.dirichlet([2, 1, 2], 4000)
    y = np.array([rng.choice(3, p=q) for q in p])
    t = conformal_threshold(p[:2000], y[:2000])
    assert abs((1 - p[2000:][np.arange(2000), y[2000:]] <= t).mean() - 0.9) < 0.03


def test_split_is_ordered_and_holds_out_players():
    d = pd.DataFrame({"seed": [f"{i % 50:x}" for i in range(1000)], "start": range(1000)})
    part, held = split(d)
    assert not held[part.isin(["train", "val"])].any() and held[part == "test"].any()
    assert d.start[part == "train"].max() < d.start[part == "val"].min() < d.start[part == "test"].min()


def test_run_before_resets_between_players():
    hit = np.array([1, 1, 0, 1, 1, 1], bool)
    assert run_before(hit, np.array([0, 0, 0, 0, 4, 4])).tolist() == [0, 1, 2, 0, 0, 1]


def simulated(tilt):
    rng, rows = np.random.default_rng(1), []
    for g in range(150):
        lost = 0
        for i in range(100):
            s = float(rng.random() < 0.5 - (tilt if lost >= 3 else 0))
            lost = 0 if s else lost + 1
            rows.append({"group": g, "score": s, "gap": 60.0, "session": i})
    return pd.DataFrame(rows)


def test_streak_study_finds_real_tilt_and_ignores_luck():
    luck, tilt = (study(d := simulated(t), d.score.to_numpy() - 0.5)["after_3_losses"] for t in (0, 0.15))
    assert luck["p"] > 0.05 and tilt["p"] < 0.02 and tilt["effect"] < -0.05


def test_k_from_rd_matches_sampled_players():
    for rd, k in [(33, 16), (71, 29), (93, 48), (116, 67), (155, 118)]:
        assert abs(k_from_rd(rd) - k) < 0.1 * k
