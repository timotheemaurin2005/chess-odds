"""Fit the factor model on the tuning players. Usage: python -m analysis.factors (after chessodds.model)

Weights come from players' own games, shrunk with empirical Bayes. Comparisons use later games of players left out of the
fitting. Players kept for the final test are never read here; see analysis/final_test.py.
"""
import json
from datetime import datetime, timezone
from pathlib import Path

import joblib
import matplotlib
import numpy as np
import pandas as pd

from chessodds.factors import (CONTROLS, FACTORS, FAMILIES, LABELS, LADDER, balance, contributions, exposures, joint_payoffs, scaling,
                               shrink, standardise, weekly_payoffs)
from chessodds.features import BASE, rating_features
from chessodds.fetch import COLUMNS, DEV, DEV_TARGETS, connect
from chessodds.model import MODEL, cluster_ci, conformal_threshold, export_extension, losses
from chessodds.odds import PairModel

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

plt.style.use("chessodds/paper.mplstyle")

FOLDS = 5
CUTS = [datetime(2026, m, d, tzinfo=timezone.utc).timestamp() for m, d in ((11, 8), (11, 22), (12, 6), (12, 31))]
MIN_T = 3
FACTOR_BASE = [*BASE, "factor_gap"]
INK, BLUE, GREY, RUST = "#130e0a", "#144bb7", "#9a9085", "#b4532a"


def read_exposures(db, players):
    d = exposures(pd.read_sql(f"SELECT pid, {', '.join(c for c in COLUMNS if c != 'accuracy')} FROM games WHERE pid IN ({players})",
                              db).astype({c: float for c in ("score", "castle", "caps", "qtrade", "plies", "low_time")}))
    return d[["pid", "gid", "start", "tc", "score", "usable", "pre", "unsettled", *CONTROLS, *FACTORS]]


def load_matchups(db, targets_sql):
    """One row per game with both players' ratings and raw exposures."""
    targets = pd.read_sql(f"SELECT gid, seed, white AS w, black AS b, start, tc, white_score FROM ({targets_sql})", db)
    d = read_exposures(db, f"SELECT white FROM ({targets_sql}) UNION SELECT black FROM ({targets_sql})")
    d = d[d.gid.isin(targets.gid)].drop(columns=["start", "tc", "score", "usable"])
    m = targets
    for side in "wb":
        m = m.merge(d.rename(columns={c: f"{side}_{c}" for c in d if c not in ("pid", "gid")}),
                    left_on=["gid", side], right_on=["gid", "pid"]).drop(columns="pid")
    m = m[m.w_pre.notna() & m.b_pre.notna()].sort_values("start", ignore_index=True)
    k = 16 * np.exp(m[["w_unsettled", "b_unsettled"]])
    base = [rating_features(*r) for r in zip(m.w_pre, m.b_pre, m.tc, k.w_unsettled, k.b_unsettled)]
    return pd.concat([m, pd.DataFrame(base)], axis=1).assign(y=(2 * m.white_score).astype(int))


def factor_scores(m):
    """Raw exposures of White, then of Black."""
    return [m[["tc", *(f"{s}_{c}" for c in CONTROLS + FACTORS)]].rename(columns=lambda c: c.removeprefix(f"{s}_")) for s in "wb"]


def factor_gap(m, scale, beta):
    """White's factor points minus Black's."""
    white, black = (contributions(standardise(d, scale), beta).sum(axis=1).to_numpy() for d in factor_scores(m))
    return white - black


def fold_of(pid):
    return pid.map(lambda p: int(p[:8], 16) % FOLDS).to_numpy()


def weights(panel):
    """Scale, plain and shrunk weights, and their t-stats."""
    scale = scaling(panel)
    beta, cov = joint_payoffs(panel, standardise(panel, scale))
    shrunk, tau = shrink(beta, cov)
    return scale, beta, shrunk, beta / np.sqrt(np.diag(cov)), tau


def compare(panel):
    """Out-of-sample gain on later games of left-out players, per method and per rung of the family ladder.

    The gain is the drop in squared error (points per 100 games, squared) against no factors at all.
    """
    fold, rows = fold_of(panel.pid), []
    for start, end in zip(CUTS, CUTS[1:]):
        for k in range(FOLDS):
            a = panel[(panel.start < start) & (fold != k)]
            v = panel[(panel.start >= start) & (panel.start < end) & (fold == k)]
            scale, plain, shrunk, t, _ = weights(a)
            tests = {"Shrunk, all factors": shrunk, "Least squares, all factors": plain, f"Cutoff at t > {MIN_T}": plain.where(t.abs() > MIN_T, 0)}
            seen = []
            for family, names in LADDER.items():
                seen += names
                tests[f"+ {FAMILIES[family]}"] = shrunk.where(shrunk.index.isin(seen), 0)
            z = standardise(v, scale)
            w = balance(v)
            W = np.column_stack([np.ones(len(v)), z[CONTROLS]]) * np.sqrt(w)[:, None]
            y = 100 * v.score.to_numpy(float) * np.sqrt(w)
            y = y - W @ np.linalg.lstsq(W, y, rcond=None)[0]
            for name, b in tests.items():
                s = z[FACTORS].to_numpy() @ b.to_numpy() * np.sqrt(w)
                s = s - W @ np.linalg.lstsq(W, s, rcond=None)[0]
                rows.append(pd.DataFrame({"name": name, "pid": v.pid.to_numpy(), "gain": y ** 2 - (y - s) ** 2, "sy": s * y, "ss": s * s, "w": w}))
    d = pd.concat(rows)
    return {name: {"gain": g.gain.sum() / g.w.sum(), "ci": [x / g.w.mean() for x in cluster_ci(g.gain, g.pid)], "slope": g.sy.sum() / max(g.ss.sum(), 1e-9)}
            for name, g in d.groupby("name", sort=False)}


def main():
    db = connect()
    d = read_exposures(db, DEV)
    panel = d[d.usable].reset_index(drop=True)
    m = load_matchups(db, DEV_TARGETS)

    # Matchup scores use weights from other players, so the calibration of the score is not flattered by its own games.
    fold, gap = fold_of(m.seed), np.zeros(len(m))
    panel_fold = fold_of(panel.pid)
    for k in range(FOLDS):
        scale, _, shrunk, _, _ = weights(panel[panel_fold != k])
        gap[fold == k] = factor_gap(m[fold == k], scale, shrunk.to_dict())
    m["factor_gap"] = gap
    y, p = m.y.to_numpy(), {}
    for name, cols, factors in (("ratings", BASE, False), ("full", FACTOR_BASE, True)):
        p[name] = np.zeros((len(m), 3))
        for k in range(FOLDS):
            p[name][fold == k] = PairModel(factors=factors).fit(m[fold != k], y[fold != k]).predict_proba(m[fold == k])
    diff = losses(p["full"], y) - losses(p["ratings"], y)

    scale, plain, shrunk, t, tau = weights(panel)
    weekly = weekly_payoffs(panel, standardise(panel, scale))
    table = pd.DataFrame({"plain": plain, "t": t, "weight": shrunk, "weekly_mean": weekly.mean(),
                          "weekly_t": weekly.mean() / (weekly.std() / np.sqrt(len(weekly))), "weeks_same_sign": (np.sign(weekly) == np.sign(plain)).mean()})

    saved = joblib.load(MODEL)
    ratings, full = PairModel().fit(m, y), PairModel(factors=True).fit(m, y)
    saved["ratings"] = {"model": ratings, "columns": BASE, "threshold": conformal_threshold(p["ratings"], y)}
    saved["full"] = {"model": full, "columns": FACTOR_BASE, "beta": shrunk.to_dict(), "scale": scale,
                     "threshold": conformal_threshold(p["full"], y)}
    joblib.dump(saved, MODEL)
    export_extension(saved)

    out = {"history_games": len(panel), "players": int(panel.pid.nunique()), "matchups": len(m), "weeks": len(weekly), "tau": tau,
           "factor_weight": full.theta[7], "factors": table.T.to_dict(), "comparison": compare(panel),
           "tuning_matchups": {"ratings_log_loss": losses(p["ratings"], y).mean(), "factors_log_loss": losses(p["full"], y).mean(),
                               "difference": diff.mean(), "ci": cluster_ci(diff, m.seed)}}
    Path("docs/factors.json").write_text(json.dumps(out, indent=2, default=float))
    plots(table, weekly)
    print({k: out[k] for k in ("history_games", "players", "matchups", "weeks", "tau", "factor_weight", "tuning_matchups")})
    print(table.round(2).to_string())
    print(pd.DataFrame(out["comparison"]).T.to_string())


def plots(table, weekly):
    t = table.sort_values("weight")
    at = np.arange(len(t))
    fig, ax = plt.subplots(figsize=(7, 5.5))
    ax.barh(at, t.weight, color=BLUE, label="Shrunk weight, used in the model")
    ax.errorbar(t.plain, at, xerr=1.96 * (t.plain / t.t).abs(), fmt="o", color=INK, ms=4, lw=1, label="Raw estimate and 95% range")
    ax.set_yticks(at, [LABELS[f] for f in t.index])
    ax.axvline(0, color=GREY, lw=1)
    ax.set(xlabel="Points per 100 games, for one standard deviation more", title="What each factor is worth")
    ax.legend(frameon=False, loc="lower right")
    finish(fig, ax, "docs/factor_payoffs.png")

    show = t.weight.abs().sort_values().index[-4:]
    fig, ax = plt.subplots(figsize=(7, 4.5))
    for f, colour, marker in zip(show, [GREY, INK, BLUE, RUST], "osD^"):
        ax.plot(range(1, len(weekly) + 1), weekly[f], f"{marker}-", label=LABELS[f], color=colour)
    ax.axhline(0, color=GREY, lw=1)
    ax.set(xlabel="Week", ylabel="Points per 100 games", title="Do the largest effects hold up week to week?")
    ax.legend(frameon=False, ncols=4, loc="upper center", bbox_to_anchor=(0.5, -0.14))
    finish(fig, ax, "docs/factor_weeks.png")


def finish(fig, ax, path):
    fig.tight_layout()
    fig.savefig(path)
    plt.close(fig)


if __name__ == "__main__":
    main()
