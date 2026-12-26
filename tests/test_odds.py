import numpy as np
import pandas as pd

from chessodds.features import BASE, expected, rating_features
from chessodds.odds import PairModel, odds, plausible, rating_change


class Fixed:
    def predict_proba(self, X):
        return np.array([[0.3, 0.1, 0.6]])  # black, draw, white


SAVED = {"ratings": {"model": Fixed(), "columns": BASE, "threshold": 0.75}}
A, B = {"rating": 1500}, {"rating": 1400}


def test_odds_are_from_my_side():
    assert np.allclose(odds(SAVED, A, B, "blitz", "White"), (0.6, 0.1, 0.3))
    assert np.allclose(odds(SAVED, A, B, "blitz", "Black"), (0.3, 0.1, 0.6))
    assert np.allclose(odds(SAVED, A, B, "blitz", "Random"), (0.45, 0.1, 0.45))


def test_plausible():
    assert plausible(SAVED, (0.6, 0.1, 0.3)) == ["win", "loss"]


def test_average_rating_change():
    (win, draw, loss), average = rating_change(0, 16, (0.5, 0.1, 0.4))
    assert (win, draw, loss) == (8, 0, -8) and abs(average - 0.8) < 1e-9


def fitted():
    """2,000 even-ish games below 1600, like real matchmaking."""
    rng = np.random.default_rng(0)
    white = rng.integers(400, 1600, 2000)
    black = white + rng.integers(-60, 60, 2000)
    X = pd.DataFrame([rating_features(w, b, "blitz") for w, b in zip(white, black)])
    y = np.where(rng.random(2000) < 0.05, 1, np.where(rng.random(2000) < expected(white - black), 2, 0))
    return {"ratings": {"model": PairModel().fit(X, y), "columns": BASE}}


def test_odds_stay_sensible_far_from_the_data():
    saved = fitted()
    for tc in ("bullet", "blitz", "rapid"):
        for mine in (100, 1200, 3453):
            wins = [odds(saved, {"rating": mine}, {"rating": mine - gap}, tc) for gap in range(-800, 801, 100)]
            assert all(a[0] < b[0] and a[2] > b[2] for a, b in zip(wins, wins[1:]))
            assert max(w[1] for w in wins) == wins[8][1] < 0.3
    assert odds(saved, {"rating": 3453}, {"rating": 3101}, "blitz")[0] > 0.75


def test_history_shifts_the_balance():
    rng = np.random.default_rng(0)
    d = rng.normal(size=3000)
    X = pd.DataFrame({"diff": 0.0, "avg": 1.0, "unsettled": 0.0, "blitz": 1, "rapid": 0, "d_form10": d})
    y = np.where(rng.random(3000) < 1 / (1 + np.exp(-0.5 * d)), 2, 0)
    p = PairModel(["d_form10"]).fit(X, y).predict_proba(X.head(2).assign(d_form10=[2.0, np.nan]))
    assert p[0, 2] > 0.6 and abs(p[1, 2] - p[1, 0]) < 0.1


def test_unsettled_ratings_make_odds_less_certain():
    rng = np.random.default_rng(0)
    diff, new = rng.uniform(-300, 300, 6000), rng.random(6000) < 0.5
    X = pd.DataFrame([rating_features(1200 + d, 1200, "blitz", 100 if n else 16) for d, n in zip(diff, new)])
    y = np.where(rng.random(6000) < expected(diff * np.where(new, 0.4, 1)), 2, 0)
    saved = {"ratings": {"model": PairModel().fit(X, y), "columns": BASE}}
    settled, unsettled = (odds(saved, {"rating": 1500}, {"rating": 1200, "k": k}, "blitz")[0] for k in (16, 100))
    assert settled > unsettled + 0.1 > 0.6


def test_idiosyncratic_risk_of_a_game():
    from chessodds.odds import idiosyncratic
    assert np.isclose(idiosyncratic([0.5, 0, 0.5]), 50) and np.isclose(idiosyncratic([0, 1, 0]), 0)
    assert np.isclose(idiosyncratic([0.3, 0.1, 0.6]), idiosyncratic([0.6, 0.1, 0.3]))
