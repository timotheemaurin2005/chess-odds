"""Do losing streaks hurt? Usage: python -m analysis.streaks

Each player is compared with themselves. The null shuffles the order of a player's own results, so it carries
the same bias that small samples give any "after a streak" average.
"""
import json
from pathlib import Path

import matplotlib
import numpy as np
import pandas as pd

from chessodds.factors import run_before
from chessodds.features import SESSION_GAP, add_pre_ratings, expected
from chessodds.fetch import COLUMNS, connect

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

SHUFFLES = 300
QUICK = 600


def load():
    db = connect()
    parts = []
    for i, (pid,) in enumerate(db.execute("SELECT pid FROM seeds").fetchall()):
        games = [dict(g) for g in db.execute(f"SELECT {', '.join(COLUMNS)} FROM games WHERE pid = ?", (pid,))]
        d = pd.DataFrame(add_pre_ratings(games))
        if d.empty:
            continue
        d["gap"] = d.start - d.end.shift()
        d["session"] = d.groupby((~(d.gap <= SESSION_GAP)).cumsum()).cumcount()
        d = d.dropna(subset=["pre", "gap"]).astype({"pre": float, "opp_pre": float})
        parts.append(d.assign(player=i))
    d = pd.concat(parts, ignore_index=True)
    d["group"] = d.groupby(["player", "tc"]).ngroup()
    d = d[d.groupby("group").gid.transform("size") >= 20].sort_values(["group", "end"], ignore_index=True)
    d["group"] = d.groupby("group").ngroup()
    return d


def study(d, residual):
    group = d.group.to_numpy()
    first = np.maximum.accumulate(np.where(np.r_[True, group[1:] != group[:-1]], np.arange(len(d)), 0))
    size = np.bincount(group)

    def centre(x):
        return x - (np.bincount(group, x) / size)[group]

    residual, score = centre(residual), d.score.to_numpy()
    quick = d.gap.to_numpy() < QUICK
    fixed = [centre(d.session.to_numpy(float)), centre(np.log1p(d.gap.clip(lower=0).to_numpy() / 3600))]

    def stats(r, s):
        lost, won = run_before(s == 0, first), run_before(s == 1, first)
        curve = [r[(lost == n) if n < 5 else (lost >= 5)].mean() for n in range(1, 6)]
        tilt = [r[(lost >= 3) & quick].mean(), r[(lost >= 3) & ~quick].mean()]
        X = np.column_stack([centre((lost >= 3).astype(float)), centre((won >= 3).astype(float)), *fixed])
        return np.r_[curve, tilt, np.linalg.lstsq(X, r, rcond=None)[0][:2]]

    actual = stats(residual, score)
    rng = np.random.default_rng(0)
    null = []
    for _ in range(SHUFFLES):
        order = np.lexsort((rng.random(len(d)), group))
        null.append(stats(residual[order], score[order]))
    null = np.array(null)
    names = [f"after_{n}_losses" for n in ("1", "2", "3", "4", "5plus")] + [
        "after_3plus_played_within_10min", "after_3plus_took_a_break", "loss_streak_controlled", "win_streak_controlled"]
    effect, noise = actual - null.mean(0), null - null.mean(0)
    p = ((np.abs(noise) >= np.abs(effect)).sum(0) + 1) / (SHUFFLES + 1)
    lo, hi = np.percentile(noise, [2.5, 97.5], axis=0)
    return {n: {"effect": effect[i], "chance_low": lo[i], "chance_high": hi[i], "p": p[i]} for i, n in enumerate(names)}


def main():
    d = load()
    white = (d.white - 0.5) * 2
    edge = (white * (d.score - expected(d.pre - d.opp_pre))).mean()
    usual = d.groupby("group").pre.transform("mean")
    out = {"games": len(d), "players": int(d.player.nunique()),
           "vs_current_rating": study(d, (d.score - expected(d.pre - d.opp_pre) - edge * white).to_numpy()),
           "vs_usual_rating": study(d, (d.score - expected(usual - d.opp_pre) - edge * white).to_numpy())}
    Path("docs/streaks.json").write_text(json.dumps(out, indent=2, default=float))
    print(out["games"], out["players"])
    for k in ("vs_current_rating", "vs_usual_rating"):
        print(k)
        print(pd.DataFrame(out[k]).T.round(4).to_string())

    fig, ax = plt.subplots(figsize=(7, 4.5))
    r = [out["vs_current_rating"][f"after_{n}_losses"] for n in ("1", "2", "3", "4", "5plus")]
    x = np.arange(5)
    ax.fill_between(x, [100 * v["chance_low"] for v in r], [100 * v["chance_high"] for v in r],
                    color="#dfe3e8", label="What chance alone produces (95%)")
    ax.plot(x, [100 * v["effect"] for v in r], "o-", color="#d1652c", label="Actual")
    ax.axhline(0, color="#8a8f98", lw=1)
    ax.set_xticks(x, ["1", "2", "3", "4", "5+"])
    ax.set(xlabel="Losses in a row before this game", ylabel="Score vs what ratings predict (points per 100 games)",
           title="Does a losing streak cost you the next game?")
    ax.legend(frameon=False)
    ax.spines[["top", "right"]].set_visible(False)
    fig.tight_layout()
    fig.savefig("docs/streaks.png", dpi=150)


if __name__ == "__main__":
    main()
