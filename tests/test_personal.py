import numpy as np
import pandas as pd
from scipy.optimize import check_grad

from chessodds.factors import CONTROLS, FACTORS
from chessodds.personal import fit_spread, misfit, own_shift

COLS = CONTROLS + FACTORS


def made_up(players=300, games=200, spread=6.0):
    """Only the effect of a losing streak differs between players."""
    rng = np.random.default_rng(0)
    n, pid = players * games, np.repeat(np.arange(players), games)
    d = pd.DataFrame(rng.normal(size=(n, len(COLS))), columns=COLS)
    own = rng.normal(0, spread, players)
    p = 0.5 + (own[pid] * d.loss_streak + 1.0 * d.win_streak) / 100
    d = d.assign(pid=pid, tc="blitz", start=np.tile(np.arange(games), players), score=(rng.random(n) < p).astype(float))
    return d, own


def test_spread_is_found_only_where_players_differ_and_own_games_move_weights():
    d, own = made_up()
    shared = np.array([1.0 if f == "win_streak" else 0.0 for f in FACTORS])
    scale = pd.DataFrame(0.0, ["blitz"], COLS), pd.DataFrame(1.0, ["blitz"], COLS)
    fit = fit_spread(d, d[COLS].clip(-4, 4), shared)
    found = dict(zip(FACTORS, np.sqrt(fit["spread"])))
    assert abs(found.pop("loss_streak") - 6) < 1 and max(found.values()) < 1.5
    i = FACTORS.index("loss_streak")
    guess = np.array([own_shift(d[d.pid == p], scale, fit)[i] for p in range(300)])
    assert np.corrcoef(guess, own)[0, 1] > 0.8 and guess.std() < own.std()  # pooled towards the shared weight
    few = own_shift(d[(d.pid == 0) & (d.start < 5)], scale, fit)
    assert abs(few[i]) < 0.35 * abs(own).max() and not own_shift(d.iloc[:0], scale, fit).any()


def test_likelihood_gradient():
    rng = np.random.default_rng(1)
    X = rng.normal(size=(5, 30, 4))
    S, b = np.einsum("nki,nkj->nij", X, X), rng.normal(size=(5, 4)) * 6
    at = np.array([-1.0, 0.5, 0.0, -2.0])
    assert check_grad(lambda t: misfit(t, S, b)[0], lambda t: misfit(t, S, b)[1], at) < 1e-3
