"""A factor model for chess: exposures, weekly payoffs (Fama-MacBeth), and what moved the odds.

Payoffs are in points per 100 games for one standard deviation of exposure.
"""
import numpy as np
import pandas as pd

from chessodds.features import (K_WEIGHT, MAX_SWING, MIN_HISTORY, SESSION_GAP, TYPICAL_K, expected)

WINDOW = 50  # past games used for averages
OPENING_SHRINK = 10
MIN_REVIEWED = 5

# Fixed before any testing. The rating gap and White's edge live in PairModel; these are added on top.
LADDER = {
    "volatility": ["unsettled"],
    "momentum": ["win_streak", "loss_streak", "form10"],
    "value": ["below_usual"],
    "liquidity": ["session", "rest"],
    "style": ["early_captures", "queen_trades", "castling", "castle_move", "game_length", "time_trouble"],
    "openings": ["opening_edge"],
    "quality": ["accuracy"],
}
FACTORS = [f for group in LADDER.values() for f in group]
CONTROLS = ["white", "own_rating"]
LABELS = {
    "unsettled": "Unsettled rating", "win_streak": "Winning streak", "loss_streak": "Losing streak",
    "form10": "Last 10 games", "below_usual": "Below usual rating", "session": "Games this session",
    "rest": "Rest", "early_captures": "Early captures", "queen_trades": "Early queen trades",
    "castling": "Castles often", "castle_move": "Castles late", "game_length": "Long games",
    "time_trouble": "Time trouble", "opening_edge": "Opening results", "accuracy": "Accuracy",
}


def group_starts(keys):
    """Index of the first row of each row's group; rows of a group must be adjacent."""
    new = np.r_[True, np.any([k[1:] != k[:-1] for k in map(np.asarray, keys)], axis=0)]
    return np.maximum.accumulate(np.where(new, np.arange(len(new)), 0))


def run_before(hit, first):
    """Length of the unbroken run of `hit` just before each row, within its group."""
    i = np.arange(len(hit))
    last_break = np.maximum.accumulate(np.where(~hit, i, -1))
    prev = np.r_[-1, last_break[:-1]]
    return i - np.maximum(prev + 1, first)


def past_sum(x, window, first):
    """Sum and count of the known values among the `window` rows before each row, within its group."""
    known = ~np.isnan(x)
    total, count = (np.r_[0, np.cumsum(v)] for v in (np.where(known, x, 0), known))
    i = np.arange(len(x))
    lo = np.maximum(i - window, first)
    return total[i] - total[lo], count[i] - count[lo]


def past_mean(x, window, first, at_least=1):
    s, n = past_sum(np.asarray(x, float), window, first)
    return np.where(n >= at_least, s / np.maximum(n, 1), np.nan)


def opening_edge(pid, white, opening, surprise):
    """Average past result above expectation in the openings a player uses with this colour, shrunk to zero."""
    out, book, player = [], {}, None
    for p, w, o, s in zip(pid, white, opening, surprise):
        if p != player:
            player, book = p, {0: [{}, 0, 0.0], 1: [{}, 0, 0.0]}
        side = book[w]
        out.append(side[2] / side[1] if side[1] else np.nan)
        if s == s:  # not NaN
            n, total = side[0].get(o, (0, 0.0))
            before = n * total / (n + OPENING_SHRINK)
            n, total = n + 1, total + s
            side[0][o] = (n, total)
            side[1] += 1
            side[2] += n * total / (n + OPENING_SHRINK) - before
    return np.array(out, float)


def exposures(games):
    """One row per game with every factor's exposure, using only that player's earlier games.

    `games` has the columns of the games table, for any number of players.
    """
    d = games.sort_values(["pid", "tc", "end", "start"], ignore_index=True)
    first = group_starts([d.pid, d.tc])
    d["pre"] = d.groupby(["pid", "tc"], sort=False).post.shift().astype(float)
    d["surprise"] = d.score - expected(2 * d.pre - d.opp_post - d.post)  # opponent's rating before the game, estimated
    change = past_sum((d.post - d.pre).abs().to_numpy(float), 10, first)[0]
    moved = past_sum(d.surprise.abs().to_numpy(float), 10, first)[0]
    k = (change + K_WEIGHT * TYPICAL_K) / (moved + K_WEIGHT)
    d["unsettled"] = np.log(np.clip(k / TYPICAL_K, 1, MAX_SWING))
    d["below_usual"] = np.clip(past_mean(d.post, WINDOW, first) - d.pre, -200, 200)

    d = d.sort_values(["pid", "end", "start"], ignore_index=True)
    i, first = np.arange(len(d)), group_starts([d.pid])
    gap = np.where(i > first, d.start - d.end.shift(), np.inf)
    d["win_streak"] = np.minimum(run_before((d.score == 1).to_numpy(), first), 6)
    d["loss_streak"] = np.minimum(run_before((d.score == 0).to_numpy(), first), 6)
    d["form10"] = past_mean(d.surprise, 10, first)
    d["session"] = np.minimum(i - np.maximum.accumulate(np.where(gap > SESSION_GAP, i, 0)), 30)
    d["rest"] = np.log1p(np.clip(np.where(np.isinf(gap), np.nan, gap), 0, None) / 3600)
    for name, column in [("early_captures", "caps"), ("queen_trades", "qtrade"), ("castle_move", "castle"),
                         ("game_length", "plies"), ("time_trouble", "low_time")]:
        d[name] = past_mean(d[column], WINDOW, first)
    d["castling"] = past_mean(d.castle.notna(), WINDOW, first)
    d["opening_edge"] = opening_edge(d.pid, d.white, d.opening, d.surprise)
    d["accuracy"] = past_mean(d.accuracy, WINDOW, first, MIN_REVIEWED)
    d["own_rating"] = d.pre
    # Live games never overlap for one player, so a negative gap means bad timestamps.
    d["usable"] = d.pre.notna() & (i - first >= MIN_HISTORY) & (gap >= 0)
    return d


def scaling(panel):
    """Mean and spread of each exposure by time class."""
    g = panel.groupby("tc")[CONTROLS + FACTORS]
    return g.mean(), g.std().replace(0, np.nan)


def standardise(d, scale):
    """Exposures in standard deviations; anything unknown counts as average."""
    mean, sd = scale
    tc = d.tc.to_numpy()
    cols = CONTROLS + FACTORS
    z = (d[cols].to_numpy(float) - mean[cols].reindex(tc).to_numpy()) / sd[cols].reindex(tc).to_numpy()
    return pd.DataFrame(z, index=d.index, columns=cols).clip(-4, 4).fillna(0)


def regress(y, X, clusters):
    """Least squares with errors clustered by player: (payoffs, t-stats)."""
    A = np.column_stack([np.ones(len(X)), X.to_numpy(float)])
    inv = np.linalg.pinv(A.T @ A)
    b = inv @ A.T @ y
    codes = pd.factorize(clusters)[0]
    scores = A * (y - A @ b)[:, None]
    g = np.column_stack([np.bincount(codes, s) for s in scores.T])
    se = np.sqrt(np.diag(inv @ (g.T @ g) @ inv) * len(g) / (len(g) - 1))
    with np.errstate(divide="ignore", invalid="ignore"):
        t = np.where(se > 1e-9, b / se, 0)
    return pd.Series(b[1:], X.columns), pd.Series(t[1:], X.columns)


def payoffs(panel, z, factors):
    """Pooled payoffs with player-clustered t-stats, and the weekly payoffs behind the Fama-MacBeth averages."""
    X, y = z[CONTROLS + factors], 100 * panel.score.to_numpy(float)
    beta, t = regress(y, X, panel.pid)
    weeks = {}
    for week, rows in panel.groupby(panel.start // (7 * 86400)).indices.items():
        if len(rows) >= 2000:
            A = np.column_stack([np.ones(len(rows)), X.to_numpy()[rows]])
            weeks[int(week)] = np.linalg.lstsq(A, y[rows], rcond=None)[0][1:]
    weekly = pd.DataFrame(weeks, index=X.columns).T
    table = pd.DataFrame({"payoff": beta, "t": t, "weekly_payoff": weekly.mean(),
                          "weekly_t": weekly.mean() / (weekly.std() / np.sqrt(len(weekly)))})
    return table, weekly


def contributions(z, beta):
    """Points per 100 games each accepted factor adds for each row."""
    return z[list(beta)] * pd.Series(beta)


def player_exposures(rows, start, tc, white, scale, beta):
    """Each accepted factor's points for one player about to start a game. `rows` are their past games."""
    past = pd.DataFrame([r for r in rows if r["end"] <= start])
    nxt = {**dict.fromkeys(past.columns), "gid": "next", "start": start, "end": start, "tc": tc, "white": int(white),
           "score": np.nan, "post": np.nan, "opp_post": np.nan, "opening": ""}
    d = pd.concat([past, pd.DataFrame([nxt])], ignore_index=True).assign(pid="me")
    numeric = ["score", "post", "opp_post", "castle", "caps", "qtrade", "plies", "low_time", "accuracy"]
    d[numeric] = d[numeric].astype(float)
    d = exposures(d)
    return contributions(standardise(d[d.gid == "next"], scale), beta).iloc[0]
