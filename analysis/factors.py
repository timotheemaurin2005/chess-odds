"""Climb from a one-factor "CAPM" to a full factor model of chess results. Usage: python -m analysis.factors

Payoffs come from players' own games before SPLIT. Everything is judged on later games.
"""
import json
from datetime import datetime, timezone
from pathlib import Path

import joblib
import matplotlib
import numpy as np
import pandas as pd
from sklearn.ensemble import HistGradientBoostingClassifier

from chessodds.factors import (CONTROLS, FACTORS, LABELS, LADDER, contributions, exposures, payoffs, regress, scaling,
                               standardise)
from chessodds.features import BASE, rating_features
from chessodds.fetch import COLUMNS, DEV, DEV_TARGETS, connect
from chessodds.model import MODEL, cluster_ci, conformal_threshold, export_extension, losses, score_of
from chessodds.odds import PairModel

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

SPLIT = datetime(2026, 12, 1, tzinfo=timezone.utc).timestamp()
MIN_T = 3
MIN_COVERAGE = 0.1
CLASHES = [("early_captures", "time_trouble"), ("queen_trades", "early_captures"), ("game_length", "time_trouble")]
ORANGE, BLUE, GREY = "#d1652c", "#1f6feb", "#8a8f98"


def load():
    """Exposures for every seed player's games, and the two-sided matchups."""
    db = connect()
    parts = []
    for name, sql in [("seeds", DEV),
                      ("others", f"SELECT white FROM ({DEV_TARGETS}) UNION SELECT black FROM ({DEV_TARGETS}) EXCEPT {DEV}")]:
        d = exposures(pd.read_sql(f"SELECT pid, {', '.join(COLUMNS)} FROM games WHERE pid IN ({sql})", db).astype(
            {c: float for c in ("score", "castle", "caps", "qtrade", "plies", "low_time")}))
        parts.append(d[["pid", "gid", "start", "tc", "score", "usable", "pre", *CONTROLS, *FACTORS]].assign(seed=name == "seeds"))
    d = pd.concat(parts, ignore_index=True)
    targets = pd.read_sql("SELECT gid, seed, white AS white_pid, black AS black_pid, start, tc, white_score "
                          f"FROM ({DEV_TARGETS})", db)
    return d, targets


def matchups(d, targets, z):
    """One row per target game with ratings and both players' standardised exposures."""
    table = pd.concat([d[["pid", "gid", "pre", "unsettled"]].rename(columns={"unsettled": "swing"}), z], axis=1)
    m = targets
    for side in ("white", "black"):
        t = table.rename(columns={c: f"{side[0]}_{c}" for c in table if c not in ("pid", "gid")})
        m = m.merge(t, left_on=["gid", f"{side}_pid"], right_on=["gid", "pid"]).drop(columns="pid")
    m = m[m.w_pre.notna() & m.b_pre.notna()].sort_values("start", ignore_index=True)
    k = 16 * np.exp(m[["w_swing", "b_swing"]])
    base = [rating_features(*r) for r in zip(m.w_pre, m.b_pre, m.tc, k.w_swing, k.b_swing)]
    return pd.concat([m, pd.DataFrame(base)], axis=1).assign(y=(2 * m.white_score).astype(int))


def factor_gap(m, beta):
    names = list(beta)
    b = np.array([beta[n] for n in names])
    return m[[f"w_{n}" for n in names]].to_numpy() @ b - m[[f"b_{n}" for n in names]].to_numpy() @ b if names else np.zeros(len(m))


def judge(train, test, beta, extra=()):
    """Fit on earlier matchups, return log loss per later matchup and the predictions."""
    model = PairModel(extra, factors=True).fit(train.assign(factor_gap=factor_gap(train, beta)), train.y)
    p = model.predict_proba(test.assign(factor_gap=factor_gap(test, beta)))
    return losses(p, test.y.to_numpy()), p, model


def main():
    d, targets = load()
    history = d[d.seed & d.usable]
    early, late = history[history.start < SPLIT], history[history.start >= SPLIT]
    scale = scaling(early)
    coverage = early[FACTORS].notna().mean()
    factors = [f for f in FACTORS if coverage[f] >= MIN_COVERAGE]
    z_early, z_late = standardise(early, scale), standardise(late, scale)
    m = matchups(d, targets, standardise(d, scale))
    train, test = m[m.start < SPLIT], m[m.start >= SPLIT].reset_index(drop=True)

    capm, p_capm, _ = judge(train, test, {})
    steps = [{"step": "CAPM: ratings and White", "added": [], "kept": [], "log_loss": capm.mean(), "vs_capm": 0.0,
              "vs_capm_ci": [0, 0], "score_mse": ((score_of(p_capm) - test.y / 2) ** 2).mean()}]
    kept, previous = [], capm.mean()
    for group, names in LADDER.items():
        names = [n for n in names if n in factors]
        table, _ = payoffs(early, z_early, kept + names)
        strong = [n for n in names if abs(table.t[n]) > MIN_T]
        trial = kept + strong
        table, _ = payoffs(early, z_early, trial)
        loss, p, _ = judge(train, test, table.payoff[trial].to_dict())
        ok = bool(strong) and loss.mean() <= previous
        steps.append({"step": group, "added": names, "strong": strong, "kept": strong if ok else [], "log_loss": loss.mean(),
                      "vs_capm": (loss - capm).mean(), "vs_capm_ci": cluster_ci(loss - capm, test.seed),
                      "score_mse": ((score_of(p) - test.y / 2) ** 2).mean()})
        if ok:
            kept, previous = trial, loss.mean()

    everything, weekly = payoffs(early, z_early, factors)
    final, _ = payoffs(early, z_early, kept)
    beta = final.payoff[kept].to_dict()

    # Does the factor score hold up on the players' own later games? A slope of 1 means payoffs carried over in full.
    later = {}
    for name, b in (("kept", beta), ("all", everything.payoff[factors].to_dict())):
        if b:
            s = pd.DataFrame({"factor_score": contributions(z_late, b).sum(axis=1), **z_late[CONTROLS]})
            slope, t = regress(100 * late.score.to_numpy(float), s, late.pid)
            later[name] = {"slope": slope.factor_score, "t": t.factor_score, "spread": s.factor_score.std()}

    best, _, _ = judge(train, test, beta)
    clash = {}
    for a, b in CLASHES:
        clash[f"d_{a}_x_{b}"] = lambda x, a=a, b=b: x[f"w_{a}"] * x[f"b_{b}"] - x[f"b_{a}"] * x[f"w_{b}"]
    loss, _, _ = judge(train.assign(**clash), test.assign(**clash), beta, list(clash))
    benchmark = {"style clashes": loss}
    cols = BASE + [f"{s}_{f}" for f in factors for s in "wb"]
    trees = HistGradientBoostingClassifier(learning_rate=0.03, max_iter=120, max_leaf_nodes=6, min_samples_leaf=80,
                                           l2_regularization=10, random_state=0).fit(train[cols], train.y)
    benchmark["boosted trees"] = losses(trees.predict_proba(test[cols]), test.y.to_numpy())

    y = 100 * early.score.to_numpy(float)
    def explained(cols):
        A = np.column_stack([np.ones(len(z_early)), z_early[cols]])
        return 1 - ((y - A @ np.linalg.lstsq(A, y, rcond=None)[0]) ** 2).sum() / ((y - y.mean()) ** 2).sum()
    gap = np.column_stack([np.ones(len(m)), m["diff"].clip(-1, 1)])
    ym = m.y / 2
    r2_gap = 1 - ((ym - gap @ np.linalg.lstsq(gap, ym, rcond=None)[0]) ** 2).sum() / ((ym - ym.mean()) ** 2).sum()

    out = {"history_games": len(early), "later_games": len(late), "players": int(early.pid.nunique()),
           "train_matchups": len(train), "test_matchups": len(test), "weeks": len(weekly),
           "coverage": coverage.to_dict(), "payoffs": everything.T.to_dict(), "ladder": steps, "kept": beta, "later_games_check": later,
           "benchmarks": {k: {"log_loss": v.mean(), "vs_capm": (v - capm).mean(), "vs_capm_ci": cluster_ci(v - capm, test.seed),
                              "vs_kept": (v - best).mean(), "vs_kept_ci": cluster_ci(v - best, test.seed)}
                          for k, v in benchmark.items()},
           "explained": {"rating gap (matchups)": r2_gap, "White": explained(["white"]),
                         "White and all factors": explained(["white", "own_rating", *factors])}}
    Path("docs/factors.json").write_text(json.dumps(out, indent=2, default=float))
    plots(everything.loc[factors], weekly[factors], kept)

    saved = joblib.load(MODEL)
    saved.pop("full", None)
    if kept:
        fit = m[m.start < SPLIT + 7 * 86400]
        rest = m[m.start >= SPLIT + 7 * 86400]
        fit, rest = (x.assign(factor_gap=factor_gap(x, beta)) for x in (fit, rest))
        model = PairModel(factors=True).fit(fit, fit.y)
        saved["full"] = {"model": model, "columns": [*BASE, "factor_gap"], "beta": beta, "scale": scale,
                         "threshold": conformal_threshold(model.predict_proba(rest), rest.y.to_numpy())}
    joblib.dump(saved, MODEL)

    print({k: v for k, v in out.items() if k in ("history_games", "later_games", "players", "train_matchups", "test_matchups",
                                                 "weeks", "kept", "later_games_check", "benchmarks", "explained")})
    print(everything.assign(coverage=coverage).round(2).to_string())
    print(pd.DataFrame(steps).round(4).to_string())
    export_extension(saved)


def plots(table, weekly, kept):
    t = table.sort_values("payoff")
    fig, ax = plt.subplots(figsize=(7, 5.5))
    ax.barh([LABELS[f] for f in t.index], t.payoff, xerr=1.96 * (t.payoff / t.t).abs(),
            color=[ORANGE if f in kept else "#c9ced6" for f in t.index], ecolor=GREY)
    ax.axvline(0, color=GREY, lw=1)
    ax.set(xlabel="Points per 100 games, for one standard deviation more", title="What each factor is worth")
    ax.legend(handles=[plt.Rectangle((0, 0), 1, 1, color=ORANGE), plt.Rectangle((0, 0), 1, 1, color="#c9ced6")],
              labels=["Kept in the model", "Not kept"], frameon=False, loc="lower right")
    finish(fig, ax, "docs/factor_payoffs.png")

    show = t.payoff.abs().sort_values().index[-4:]
    fig, ax = plt.subplots(figsize=(7, 4.5))
    for f, colour in zip(show, [GREY, "#2e8b57", BLUE, ORANGE]):
        ax.plot(range(1, len(weekly) + 1), weekly[f], "o-", label=LABELS[f], color=colour)
    ax.axhline(0, color="#c0c4cc", lw=1)
    ax.set(xlabel="Week", ylabel="Points per 100 games", title="Do the largest payoffs hold up week to week?")
    ax.legend(frameon=False)
    finish(fig, ax, "docs/factor_weeks.png")


def finish(fig, ax, path):
    ax.spines[["top", "right"]].set_visible(False)
    fig.tight_layout()
    fig.savefig(path, dpi=150)
    plt.close(fig)


if __name__ == "__main__":
    main()
