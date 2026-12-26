"""Do L1, L2 or elastic net penalties beat the current shrinkage? Usage: python -m analysis.penalties (tuning players only)

Tries the 13 factors, then 143 terms: the factors, their squares and pairs, and how each changes with time control and rating.
The penalty strength is chosen by cross-validation that keeps each player's games together, inside the training players only.
"""
import json
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.linear_model import enet_path

from analysis.factors import CUTS, FOLDS, factor_scores, fold_of, load_matchups, read_exposures
from chessodds.factors import CONTROLS, FACTORS, balance, joint_payoffs, scaling, shrink, standardise
from chessodds.fetch import DEV, DEV_TARGETS, connect
from chessodds.model import cluster_ci, losses
from chessodds.odds import PairModel

STRENGTHS = np.geomspace(3, 3e-3, 25)
L1_SHARE = {"L2 (ridge)": 0, "L1 (lasso)": 1, "Elastic net": 0.5}
FIRST, SECOND = np.triu_indices(len(FACTORS), 1)
CURRENT = "Current model"


def terms(d, scale, wide):
    z = standardise(d, scale)
    F = z[FACTORS].to_numpy()
    if not wide:
        return F, z
    clock = [F * ((d.tc == tc).to_numpy()[:, None] - share) for tc, share in (("blitz", 0.35), ("bullet", 0.2))]
    return np.column_stack([F, F ** 2 - 1, F[:, FIRST] * F[:, SECOND], *clock, F * z[["own_rating"]].to_numpy()]), z


def solve(b, S, l1_share, strengths=STRENGTHS):
    """One row of weights per strength, minimising w'Sw/2 - b'w + strength * penalty, with every term on the same scale."""
    sd = np.sqrt(np.maximum(np.diag(S), 1e-9))
    S, b, p = S / np.outer(sd, sd), b / sd, len(b)
    if l1_share == 0:
        e, U = np.linalg.eigh(S)
        return np.array([U @ ((U.T @ b) / (e + s)) for s in strengths]) / sd
    # Data with the same cross-products as the real games, so 296,000 rows become p rows.
    root = np.linalg.cholesky(S + 1e-6 * np.eye(p))
    X, y = root.T * np.sqrt(p), np.linalg.solve(root, b) * np.sqrt(p)
    return enet_path(X, y, l1_ratio=l1_share, alphas=np.asarray(strengths) / l1_share, max_iter=2000, tol=1e-3)[1].T / sd


def partial_out(G, p):
    """Cross-products of the terms after removing controls and week dummies, which are never penalised."""
    A = G[:p + 1, :p + 1] - G[:p + 1, p + 1:] @ np.linalg.pinv(G[p + 1:, p + 1:]) @ G[p + 1:, :p + 1]
    return A[1:, 0], A[1:, 1:]


def fit(a, wide):
    """Scale, and weights for each penalty at its cross-validated strength."""
    scale = scaling(a)
    X, z = terms(a, scale, wide)
    p, w, inner = X.shape[1], balance(a), a.pid.map(lambda x: int(x[8:16], 16) % FOLDS).to_numpy()
    fixed = [pd.get_dummies(a.start // (7 * 86400)), z[CONTROLS], *([a.tc == "blitz", a.tc == "bullet"] if wide else [])]
    M = np.column_stack([100 * a.score.to_numpy(float), X, *fixed]).astype(float)
    G = [(M[inner == i] * w[inner == i, None]).T @ M[inner == i] for i in range(FOLDS)]
    W, total = np.array([w[inner == i].sum() for i in range(FOLDS)]), sum(G)
    out, chosen = {}, {}
    for name, share in L1_SHARE.items():
        error = 0
        for i in range(FOLDS):
            b, S = (x / (W.sum() - W[i]) for x in partial_out(total - G[i], p))
            B, (bv, Sv) = solve(b, S, share), partial_out(G[i], p)
            error = error - 2 * B @ bv + np.einsum("ij,jk,ik->i", B, Sv, B)
        best = STRENGTHS[[np.argmin(error)]]
        out[name] = solve(*(x / W.sum() for x in partial_out(total, p)), share, best)[0]
        chosen[name] = {"strength": float(best[0]), "kept": int((np.abs(out[name]) > 1e-9).sum())}
    out["No penalty"] = np.linalg.lstsq(*partial_out(total, p)[::-1], rcond=None)[0]
    out[CURRENT] = np.r_[shrink(*joint_payoffs(a, z))[0].to_numpy(), np.zeros(p - len(FACTORS))]
    return scale, out, chosen


def later_games(panel, wide):
    """Drop in squared error on later games of left-out players, one row per game and method."""
    fold, rows = fold_of(panel.pid), []
    for start, end in zip(CUTS, CUTS[1:]):
        for k in range(FOLDS):
            scale, found, _ = fit(panel[(panel.start < start) & (fold != k)], wide)
            v = panel[(panel.start >= start) & (panel.start < end) & (fold == k)]
            X, z = terms(v, scale, wide)
            w = np.sqrt(balance(v))
            N = np.column_stack([np.ones(len(v)), z[CONTROLS]]) * w[:, None]
            y, s = 100 * v.score.to_numpy(float) * w, X @ np.column_stack(list(found.values())) * w[:, None]
            y, s = (x - N @ np.linalg.lstsq(N, x, rcond=None)[0] for x in (y, s))
            rows.append(pd.DataFrame(y[:, None] ** 2 - (y[:, None] - s) ** 2, columns=list(found)).assign(pid=v.pid.to_numpy(), w=w ** 2))
    return pd.concat(rows, ignore_index=True)


def two_players(panel, m, wide):
    """Log loss of the odds the app would show, per matchup and method. The multiplier is refitted for each."""
    y, side, fold, gaps = m.y.to_numpy(), fold_of(panel.pid), fold_of(m.seed), {}
    for k in range(FOLDS):
        scale, found, _ = fit(panel[side != k], wide)
        points = [terms(d, scale, wide)[0] for d in factor_scores(m[fold == k])]
        for name, b in found.items():
            gaps.setdefault(name, np.zeros(len(m)))[fold == k] = (points[0] - points[1]) @ b

    def loss(x, factors):
        p = np.zeros((len(m), 3))
        for k in range(FOLDS):
            p[fold == k] = PairModel(factors=factors).fit(x[fold != k], y[fold != k]).predict_proba(x[fold == k])
        return losses(p, y)
    return pd.DataFrame({name: loss(m.assign(factor_gap=g), True) for name, g in gaps.items()}).assign(ratings=loss(m, False))


def main():
    db = connect()
    d = read_exposures(db, DEV)
    panel, m, out = d[d.usable].reset_index(drop=True), load_matchups(db, DEV_TARGETS), {}
    for label, wide in (("13 factors", False), ("143 terms", True)):
        later, pair, chosen = later_games(panel, wide), two_players(panel, m, wide), fit(panel, wide)[2]
        out[label] = {name: {
            "later_games_gain": later[name].sum() / later.w.sum(),
            "gain_vs_current_ci": [x / later.w.mean() for x in cluster_ci(later[name] - later[CURRENT], later.pid)],
            "log_loss": pair[name].mean(), "log_loss_vs_ratings": (pair[name] - pair.ratings).mean(),
            "log_loss_vs_current": (pair[name] - pair[CURRENT]).mean(),
            "log_loss_vs_current_ci": cluster_ci(pair[name] - pair[CURRENT], m.seed), **chosen.get(name, {}),
        } for name in [CURRENT, "No penalty", *L1_SHARE]}
        print(label, pd.DataFrame(out[label]).T.to_string(), sep="\n", flush=True)
    Path("docs/penalties.json").write_text(json.dumps(out, indent=2, default=float))


if __name__ == "__main__":
    main()
