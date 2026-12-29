"""Describe the data: games, players, ratings and how the factors overlap. Usage: python -m analysis.summary

Only describes inputs and overall results, so it can cover every player without spoiling the final test.
"""
import json
from pathlib import Path

import matplotlib
import numpy as np
import pandas as pd

from chessodds.factors import FACTORS, LABELS, exposures, scaling, standardise
from chessodds.fetch import COLUMNS, connect

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.colors import LinearSegmentedColormap  # noqa: E402

plt.style.use("chessodds/paper.mplstyle")

NUMERIC = ("score", "post", "opp_post", "castle", "caps", "qtrade", "plies", "low_time")


def main():
    db = connect()
    d = pd.read_sql(f"SELECT pid, {', '.join(c for c in COLUMNS if c != 'accuracy')} FROM games "
                    "WHERE pid IN (SELECT pid FROM seeds)", db).astype({c: float for c in NUMERIC})
    groups = [("All", d), *((tc.capitalize(), d[d.tc == tc]) for tc in ("bullet", "blitz", "rapid"))]
    games = {name: {
        "Games": len(g), "Players": g.pid.nunique(), "Median games per player": g.groupby("pid").size().median(),
        "Median rating": g.post.median(), "Rating, 5th percentile": g.post.quantile(0.05),
        "Rating, 95th percentile": g.post.quantile(0.95),
        "Median rating gap": (g.post - g.opp_post).abs().median(),
        "White scores, points per 100": 100 * np.r_[g.score[g.white == 1], 1 - g.score[g.white == 0]].mean(),
        "Draws %": 100 * (g.score == 0.5).mean(), "Losses on time %": 100 * (g.result[g.score == 0] == "timeout").mean(),
        "Median moves by both sides": g.plies.median()} for name, g in groups}

    e = exposures(d)
    e = e[e.usable]
    known = e[FACTORS]
    z = standardise(e, scaling(e))[FACTORS]
    corr = z.corr()
    centred = z - z.groupby(e.pid).transform("mean")
    factors = pd.DataFrame({
        "mean": known.mean(), "sd": known.std(), "p5": known.quantile(0.05), "median": known.median(), "p95": known.quantile(0.95),
        "known": known.notna().mean(), "between_players": 1 - centred.var() / z.var(), "vif": np.diag(np.linalg.inv(corr))})

    start = pd.to_datetime([d.start.min(), d.start.max()], unit="s").strftime("%Y-%m-%d").tolist()
    targets = pd.read_sql("SELECT start, white_score FROM targets", db)
    out = {"dates": start, "games": games, "factors": factors.T.to_dict(), "correlations": corr.to_dict(), "usable_games": len(e),
           "matchups": {"n": len(targets), "white_wins": (targets.white_score == 1).mean(),
                        "draws": (targets.white_score == 0.5).mean(), "black_wins": (targets.white_score == 0).mean()}}
    Path("docs/summary.json").write_text(json.dumps(out, indent=2, default=float))

    plot(corr)
    print(start, out["matchups"])
    print(pd.DataFrame(games).round(1).to_string())
    print(factors.round(2).to_string())


def plot(corr):
    fig, ax = plt.subplots(figsize=(8.5, 7))
    names = [LABELS[f] for f in FACTORS]
    im = ax.imshow(corr, cmap=LinearSegmentedColormap.from_list("overlap", ["#8a2f17", "#f0e6d6", "#144bb7"]), vmin=-1, vmax=1)
    ax.set_xticks(range(len(names)), names, rotation=45, ha="right")
    ax.set_yticks(range(len(names)), names)
    for i in range(len(names)):
        for j in range(len(names)):
            if i != j and abs(corr.iat[i, j]) >= 0.2:
                ax.text(j, i, f"{corr.iat[i, j]:.1f}", ha="center", va="center", fontsize=8,
                        color="white" if abs(corr.iat[i, j]) > 0.6 else "#130e0a")
    ax.set_title("How much the factors overlap")
    ax.spines[:].set_visible(False)
    fig.colorbar(im, ax=ax, shrink=0.8, label="Correlation")
    fig.tight_layout()
    fig.savefig("docs/factor_correlations.png")


if __name__ == "__main__":
    main()
