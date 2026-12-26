"""Do weights that vary by player beat shared ones? Usage: python -m analysis.personal (tuning players only; after analysis.factors)

Writes models/personal.joblib, a challenger that is scored in the final test. The app does not use it unless it passes.
"""
import json
from pathlib import Path

import joblib
import numpy as np
import pandas as pd

from analysis.factors import FACTOR_BASE, FOLDS, factor_gap, factor_scores, fold_of, load_matchups, read_exposures, weights
from chessodds.factors import FACTORS, LABELS, standardise
from chessodds.fetch import DEV, DEV_TARGETS, connect
from chessodds.model import MODEL, losses
from chessodds.odds import PairModel
from chessodds.personal import fit_spread, own_shift

FILE = Path("models/personal.joblib")


def histories(db, targets_sql):
    """Every usable past game of both players, by player."""
    d = read_exposures(db, f"SELECT white FROM ({targets_sql}) UNION SELECT black FROM ({targets_sql})")
    return {pid: g.sort_values("start") for pid, g in d[d.usable].groupby("pid")}


def shifts(m, past, scale, fit):
    """Each side's personal shift, from games that started before the one being predicted."""
    empty = next(iter(past.values())).iloc[:0]
    return [np.array([own_shift(g[g.start < start], scale, fit) for g, start in ((past.get(p, empty), t) for p, t in zip(m[side], m.start))])
            for side in "wb"]


def personal_gap(m, scale, fit, moved):
    """White's factor points minus Black's, with each player's own weights."""
    white, black = ((standardise(d, scale)[FACTORS].to_numpy() * (fit["shared"] + u)).sum(1) for d, u in zip(factor_scores(m), moved))
    return white - black


def main():
    from analysis.final_test import paired_range
    db = connect()
    d = read_exposures(db, DEV)
    panel, m, past = d[d.usable].reset_index(drop=True), load_matchups(db, DEV_TARGETS), histories(db, DEV_TARGETS)
    y, side, fold, rng = m.y.to_numpy(), fold_of(panel.pid), fold_of(m.seed), np.random.default_rng(0)
    gaps = {name: np.zeros(len(m)) for name in ("shared", "personal", "swapped")}
    for k in range(FOLDS):
        a, q = panel[side != k], fold == k
        scale, _, shrunk, _, _ = weights(a)
        fit = fit_spread(a, standardise(a, scale), shrunk[FACTORS].to_numpy())
        moved = shifts(m[q], past, scale, fit)
        gaps["shared"][q] = factor_gap(m[q], scale, shrunk.to_dict())
        gaps["personal"][q] = personal_gap(m[q], scale, fit, moved)
        gaps["swapped"][q] = personal_gap(m[q], scale, fit, [u[rng.permutation(len(u))] for u in moved])  # someone else's shift
    loss = {}
    for name, gap in gaps.items():
        x, p = m.assign(factor_gap=gap), np.zeros((len(m), 3))
        for k in range(FOLDS):
            p[fold == k] = PairModel(factors=True).fit(x[fold != k], y[fold != k]).predict_proba(x[fold == k])
        loss[name] = losses(p, y)

    full = joblib.load(MODEL)["full"]
    shared = np.array([full["beta"][f] for f in FACTORS])
    fit = fit_spread(panel, standardise(panel, full["scale"]), shared)
    model = PairModel(factors=True).fit(m.assign(factor_gap=gaps["personal"]), y)
    joblib.dump({"model": model, "columns": FACTOR_BASE, "scale": full["scale"], "fit": fit}, FILE)

    versus = {name: dict(zip(("difference", "ci"), paired_range(loss[name] - loss["shared"], m.w, m.b))) for name in ("personal", "swapped")}
    out = {"matchups": len(m), "log_loss": {k: v.mean() for k, v in loss.items()}, "vs_shared": versus, "multiplier": model.theta[7],
           "shared_weight": dict(zip(FACTORS, shared)), "spread_between_players": dict(zip(FACTORS, np.sqrt(fit["spread"])))}
    Path("docs/personal.json").write_text(json.dumps(out, indent=2, default=float))
    print(json.dumps({k: out[k] for k in ("log_loss", "vs_shared", "multiplier")}, indent=1, default=float))
    print(pd.DataFrame({"shared": out["shared_weight"], "spread": out["spread_between_players"]}).rename(LABELS).round(2).to_string())


if __name__ == "__main__":
    main()
