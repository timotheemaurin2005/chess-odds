"""Turn saved models into odds from one player's point of view."""
import numpy as np
import pandas as pd
from scipy.optimize import minimize

from chessodds.factors import FAMILY_OF, LABELS
from chessodds.features import MIN_HISTORY, TYPICAL_K, points, rating_features

# Prior (centre, spread) per term: White's edge, Elo slope, base draw level, draws by rating and time class, how far
# the slope fades when a rating is unsettled, and how much of the factor score carries over to two-player games.
# With little data the model falls back to the plain Elo formula.
PRIOR = np.array([(0, 0.3), (1, 0.2), (-2, 2), (0, 1), (0, 0.5), (0, 0.5), (0, 0.5), (1, 0.5)])
HISTORY_SPREAD = 0.1
POINTS_TO_BALANCE = 0.04  # near even odds, 1 point per 100 games is 0.04 in log-odds


class PairModel:
    """Davidson's paired-comparison model: Elo with draws.

    A bigger rating lead always helps, and draws are most likely between equals, so odds stay sensible for
    matchups that are rare in the data. `extra` columns are White-minus-Black differences that shift the balance.
    With `factors`, the column `factor_gap` (points per 100 games) is added on top,
    scaled by a fitted weight that starts at 1.
    """

    def __init__(self, extra=(), factors=False):
        self.extra = list(extra)
        self.factors = factors

    def _probs(self, theta, X):
        avg = X["avg"].to_numpy(float).clip(*self.avg_range)
        slope = theta[1] * np.exp(-theta[6] * X["unsettled"].to_numpy(float))
        balance = theta[0] + np.log(10) * slope * X["diff"].to_numpy(float)
        if self.factors:
            balance = balance + POINTS_TO_BALANCE * theta[7] * X["factor_gap"].to_numpy(float)
        if self.extra:
            balance = balance + (X[self.extra].astype(float) / self.scale).fillna(0).to_numpy() @ theta[len(PRIOR):]
        draw = theta[2] + theta[3] * avg + theta[4] * X["blitz"].to_numpy() + theta[5] * X["rapid"].to_numpy()
        logits = np.column_stack([-balance / 2, draw, balance / 2])
        e = np.exp(logits - logits.max(1, keepdims=True))
        return e / e.sum(1, keepdims=True)

    def fit(self, X, y):
        y = np.asarray(y)
        self.avg_range = tuple(np.percentile(X["avg"], [1, 99]))
        self.scale = X[self.extra].astype(float).std().replace(0, 1)
        centre = np.r_[PRIOR[:, 0], np.zeros(len(self.extra))]
        spread = np.r_[PRIOR[:, 1], np.full(len(self.extra), HISTORY_SPREAD)]

        def loss(theta):
            p = self._probs(theta, X)[np.arange(len(y)), y]
            return -np.log(p).sum() + (((theta - centre) / spread) ** 2).sum() / 2

        self.theta = minimize(loss, centre).x
        return self

    def predict_proba(self, X):
        return self._probs(self.theta, X)


COLOURS = {"White": [True], "Black": [False], "Random": [True, False]}


def has_history(player):
    return player["n_games"] >= MIN_HISTORY


def odds(saved, me, opp, tc, colour="Random", history=False):
    """(win, draw, loss) for `me`. With history=True both players also need `factors`: points by colour and factor."""
    model = saved["full" if history else "ratings"]

    def build(w, b, tc):
        row = rating_features(w["rating"], b["rating"], tc, w.get("k", TYPICAL_K), b.get("k", TYPICAL_K))
        if history:
            row["factor_gap"] = sum(w["factors"][True].values()) - sum(b["factors"][False].values())
        return row

    total = [0, 0, 0]
    for white in COLOURS[colour]:
        row = build(me, opp, tc) if white else build(opp, me, tc)
        X = pd.DataFrame([row])[model["columns"]].astype(float)
        black_wins, draw, white_wins = model["model"].predict_proba(X)[0]
        result = (white_wins, draw, black_wins) if white else (black_wins, draw, white_wins)
        total = [t + float(r) / len(COLOURS[colour]) for t, r in zip(total, result)]
    return tuple(total)


def breakdown(saved, me, opp, tc, colour="Random"):
    """What moves the expected score away from 50 points per 100 games, one factor at a time. Adds up exactly."""
    names = list(saved["full"]["beta"])

    def score(kept, mine=me["rating"]):
        a, b = ({**p, "factors": {c: {n: f[n] for n in kept} for c, f in p["factors"].items()}} for p in (me, opp))
        win, draw, _ = odds(saved, {**a, "rating": mine}, b, tc, colour, history=True)
        return 100 * (win + draw / 2)

    steps = [50, score([], opp["rating"]), *(score(names[:i]) for i in range(len(names) + 1))]
    return dict(zip(["Colour", "Rating", *(LABELS[n] for n in names)], np.diff(steps)))


def by_family(saved, parts):
    """The breakdown summed into Colour, Rating and the factor families."""
    out = {k: parts[k] for k in ("Colour", "Rating")}
    for f in saved["full"]["beta"]:
        out[FAMILY_OF[f]] = out.get(FAMILY_OF[f], 0) + parts[LABELS[f]]
    return out


def idiosyncratic(probs):
    """Idiosyncratic risk of a game: how far one result typically lands from the expected score, in points per 100 games."""
    p = np.asarray(probs)
    win, draw = p[..., 2], p[..., 1]  # symmetric, so the order of win and loss does not matter
    return 100 * np.sqrt(np.maximum(win + draw / 4 - (win + draw / 2) ** 2, 0))


def plausible(saved, probs, history=False):
    """Results inside the 90% prediction set."""
    cut = 1 - saved["full" if history else "ratings"]["threshold"]
    return [name for name, p in zip(("win", "draw", "loss"), probs) if p >= cut]


def rating_change(diff, k, probs):
    """Points for (win, draw, loss), and the average change expected from this game."""
    change = points(diff, k)
    return change, sum(p * c for p, c in zip(probs, change))
