"""Profit and loss of each factor, as if it were a trade. Usage: python -m analysis.attribution (tuning players only)

Each factor leans towards one player before the game. The lean is scaled to one standard deviation, so every factor takes the
same risk. Its profit is the lean times how much the result beat the odds from ratings alone. Weights and odds always come from
other players.
"""
import json
from pathlib import Path

import matplotlib
import numpy as np
import pandas as pd

from analysis.factors import FOLDS, factor_scores, fold_of, load_matchups, read_exposures, weights
from chessodds.factors import FACTORS, FAMILY_OF, LABELS, contributions, standardise
from chessodds.fetch import DEV, DEV_TARGETS, connect
from chessodds.model import cluster_ci, score_of
from chessodds.odds import PairModel, idiosyncratic

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.colors import LinearSegmentedColormap  # noqa: E402

plt.style.use("chessodds/paper.mplstyle")

ALL = "All factors together"
RESULTS = ["Won", "Drawn", "Lost"]
CLOCKS = ["Bullet", "Blitz", "Rapid"]
RATINGS = ["Under 900", "900–1499", "1500 up"]


def profit(leans, surprise):
    """Points per 100 games earned by each lean, after centring every column and scaling it to the same risk."""
    return 100 * (leans - leans.mean()) / leans.std() * np.asarray(surprise)[:, None]


def trades(panel, m):
    """One row per game from the sampled player's side: each factor's lean, the surprise, and the groups it belongs to."""
    side, fold, y = fold_of(panel.pid), fold_of(m.seed), m.y.to_numpy()
    leans, expected = np.zeros((len(m), len(FACTORS))), np.zeros(len(m))
    for k in range(FOLDS):
        scale, _, shrunk, _, _ = weights(panel[side != k])
        white, black = (contributions(standardise(d, scale), shrunk.to_dict())[FACTORS].to_numpy() for d in factor_scores(m[fold == k]))
        leans[fold == k] = white - black
        expected[fold == k] = score_of(PairModel().fit(m[fold != k], y[fold != k]).predict_proba(m[fold == k]))
    sign = np.where(m.seed == m.w, 1, -1)
    leans = pd.DataFrame(leans * sign[:, None], columns=FACTORS)
    leans[ALL] = leans.sum(axis=1)
    surprise = sign * (y / 2 - expected)
    rating = np.where(m.seed == m.w, m.w_pre, m.b_pre)
    return leans, surprise, pd.DataFrame({
        "result": np.select([sign * (y - 1) > 0, y == 1], RESULTS[:2], RESULTS[2]),
        "clock": m.tc.str.capitalize(), "rating": np.select([rating < 900, rating < 1500], RATINGS[:2], RATINGS[2])})


def risk(m, gap):
    """Split the variance of a result like a return: ratings and colour (the market), the factors, and idiosyncratic risk."""
    y, fold, x = m.y.to_numpy(), fold_of(m.seed), m.assign(factor_gap=gap)
    actual, p = 50.0 * y, {}
    for name, factors in (("market", False), ("all", True)):
        p[name] = np.zeros((len(m), 3))
        for k in range(FOLDS):
            p[name][fold == k] = PairModel(factors=factors).fit(x[fold != k], y[fold != k]).predict_proba(x[fold == k])
    total = actual.var()
    left = {name: ((actual - 100 * score_of(q)) ** 2).mean() for name, q in p.items()}
    return {"market_share": 1 - left["market"] / total, "factor_share": (left["market"] - left["all"]) / total,
            "idiosyncratic_share": left["all"] / total, "total_sd": total ** 0.5, "idiosyncratic_sd": left["all"] ** 0.5,
            "idiosyncratic_sd_implied_by_odds": (idiosyncratic(p["all"]) ** 2).mean() ** 0.5}


def table(pnl, groups, players):
    """Net profit and its range, the parts from wins, draws and losses (they add up to net), and net within each group."""
    parts = {r: pnl.where(groups.result == r, 0).mean() for r in RESULTS}
    inside = {g: pnl[groups[kind] == g].mean() for kind, names in (("clock", CLOCKS), ("rating", RATINGS)) for g in names}
    ci = {f: cluster_ci(pnl[f], players) for f in pnl}
    return pd.DataFrame({**parts, "Net": pnl.mean(), **inside}), ci


def plot(t, ci, counts, path):
    order = [f for family in dict.fromkeys(FAMILY_OF.values()) for f in t.index if FAMILY_OF.get(f) == family] + [ALL]
    blocks = [("Where the points came from\n(adds up to net)", RESULTS + ["Net"]), ("Net by time control", CLOCKS), ("Net by player's rating", RATINGS)]
    cmap = LinearSegmentedColormap.from_list("pnl", ["#8a2f17", "#c4603c", "#eee4d4", "#4a78cf", "#144bb7"])
    limit = 6
    fig, axes = plt.subplots(1, 3, figsize=(12, 7.6), width_ratios=[4, 3, 3], sharey=True, layout="constrained")
    y = [i + 0.35 * (f == ALL) for i, f in enumerate(order)]
    for ax, (title, columns) in zip(axes, blocks):
        for i, f in enumerate(order):
            for j, c in enumerate(columns):
                v = t.loc[f, c]
                shade = np.clip(v / limit, -1, 1)
                ax.add_patch(plt.Rectangle((j - 0.48, y[i] - 0.47), 0.96, 0.94, color=cmap((shade + 1) / 2), lw=0))
                sure = c == "Net" and ci[f][0] * ci[f][1] > 0
                ax.text(j, y[i], f"{v:+.1f}".replace("-", "−").replace("−0.0", "0.0").replace("+0.0", "0.0") + ("*" if sure else ""), ha="center", va="center",
                        color="white" if abs(shade) > 0.42 else "#130e0a", fontsize=10, weight="bold" if sure else "normal")
        ax.set_xticks(range(len(columns)), [f"{c}\n{counts[c]:,}" for c in columns], fontsize=9.5)
        ax.set(xlim=(-0.55, len(columns) - 0.45), ylim=(y[-1] + 0.55, -0.55))
        ax.set_title(title, fontsize=10.5, color="#6b635a", pad=8)
        ax.xaxis.tick_top()
        ax.tick_params(length=0)
        ax.spines[:].set_visible(False)
    axes[0].set_yticks(y, [LABELS.get(f, f) for f in order], fontsize=10.5)
    for i, f in enumerate(order[:-1]):
        if i == 0 or FAMILY_OF[order[i - 1]] != FAMILY_OF[f]:
            axes[0].text(-2.65, y[i], FAMILY_OF[f], fontsize=9.5, color="#6b635a", va="center", clip_on=False, ha="right")
            if i:
                for ax in axes:
                    ax.axhline(y[i] - 0.5, color="#9a9085", lw=0.8)
    fig.suptitle("Factor profit and loss: which leans paid off?", fontsize=14, weight="bold")
    fig.supxlabel("Points per 100 games beyond the odds from ratings, at equal risk per factor. Blue made points, red lost them. Numbers under the headings are "
                  "games.\n* the 95% range for net excludes zero. Other cells are noisier and are not tested.", fontsize=9, color="#6b635a")
    fig.savefig(path)
    plt.close(fig)


def main():
    db = connect()
    d = read_exposures(db, DEV)
    m = load_matchups(db, DEV_TARGETS)
    leans, surprise, groups = trades(d[d.usable].reset_index(drop=True), m)
    t, ci = table(profit(leans, surprise), groups, m.seed)
    counts = {"Net": len(m), **{g: int((groups[k] == g).sum()) for k in groups for g in groups[k].unique()}}
    parts = risk(m, leans[ALL].to_numpy() * np.where(m.seed == m.w, 1, -1))
    ratio = t.Net[ALL] / parts["idiosyncratic_sd"]
    parts |= {"edge_per_idiosyncratic_risk": ratio, "games_for_t_of_2": (2 / ratio) ** 2}
    Path("docs/attribution.json").write_text(json.dumps({"games": counts, "net_ci": ci, "risk": parts, "points": t.T.to_dict()}, indent=2, default=float))
    plot(t, ci, counts, "docs/factor_pnl.png")
    print(t.assign(low=[ci[f][0] for f in t.index], high=[ci[f][1] for f in t.index]).round(2).to_string(), counts, parts, sep="\n")


if __name__ == "__main__":
    main()
