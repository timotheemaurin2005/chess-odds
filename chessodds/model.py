"""Build the dataset, compare models, and save the winners. Usage: python -m chessodds.model"""
import json
from pathlib import Path

import joblib
import matplotlib
import numpy as np
import pandas as pd
from sklearn.ensemble import HistGradientBoostingClassifier

from chessodds.factors import LABELS as FACTOR_LABELS
from chessodds.features import (BASE, FORM, STYLE, add_pre_ratings, columns, expected, game_features, k_factor,
                                player_features)
from chessodds.fetch import COLUMNS, DEV_TARGETS, connect
from chessodds.odds import PairModel

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

DATASET, MODEL, REPORT = Path("data/dataset.parquet"), Path("models/model.joblib"), Path("docs/results.json")
LABELS = ["black", "draw", "white"]  # class = 2 * white score
SETS = {"ratings": BASE, "ratings + form": BASE + columns(FORM), "ratings + style": BASE + columns(STYLE),
        "ratings + form + style": BASE + columns(FORM + STYLE)}
ALPHA = 0.1


def build_dataset():
    db = connect()
    query = f"SELECT {', '.join(COLUMNS)} FROM games WHERE pid = ?"
    rows, points_rows = [], []
    for t in db.execute(DEV_TARGETS).fetchall():
        sides = {s: [dict(g) for g in db.execute(query, (t[s],))] for s in ("white", "black")}
        feats = {s: player_features(g, t["start"], t["tc"]) for s, g in sides.items()}
        if None in feats.values():
            continue
        rows.append({**game_features(feats["white"], feats["black"], t["tc"]), "y": int(2 * t["white_score"]),
                     "seed": t["seed"], "start": t["start"], "tc": t["tc"],
                     "w_rating": feats["white"]["rating"], "b_rating": feats["black"]["rating"]})
        for s, other in (("white", "black"), ("black", "white")):
            before = [g for g in sides[s] if g["end"] <= t["start"]]
            post = next((g["post"] for g in sides[s] if g["gid"] == t["gid"]), None)
            if post is not None:
                points_rows.append({"tc": t["tc"], "delta": post - feats[s]["rating"], "k": k_factor(before, t["tc"]),
                                    "surprise": (t["white_score"] if s == "white" else 1 - t["white_score"])
                                    - expected(feats[s]["rating"] - feats[other]["rating"])})
    data = pd.DataFrame(rows).sort_values("start", ignore_index=True)
    data[columns(FORM + STYLE)] = data[columns(FORM + STYLE)].astype(float)
    data.to_parquet(DATASET)
    return data, pd.DataFrame(points_rows)


def split(data):
    """Later games are never used to predict earlier ones; a fifth of players are kept out of fitting."""
    cut = np.searchsorted([0.7, 0.8, 0.9], np.arange(len(data)) / len(data), side="right")
    held_out = data.seed.map(lambda s: int(s, 16) % 5 == 0)
    part = pd.Series(np.array(["train", "val", "calib", "test"])[cut], data.index)
    part[held_out & part.isin(["train", "val"])] = "unused"
    return part, held_out


def make(kind, cols):
    if kind == "pair model":
        return PairModel([c for c in cols if c.startswith("d_")])
    return HistGradientBoostingClassifier(learning_rate=0.03, max_iter=150, max_leaf_nodes=8, min_samples_leaf=80,
                                          l2_regularization=10, random_state=0)


def losses(p, y):
    return -np.log(p[np.arange(len(y)), y])


def cluster_ci(values, clusters, n=1000):
    """95% interval for a mean, resampling whole players."""
    g = pd.DataFrame({"v": values, "c": np.asarray(clusters)}).groupby("c").v.agg(["sum", "count"]).to_numpy()
    i = np.random.default_rng(0).integers(len(g), size=(n, len(g)))
    total = g[i].sum(1)
    return np.percentile(total[:, 0] / total[:, 1], [2.5, 97.5]).round(4).tolist()


def conformal_threshold(p, y):
    scores = np.sort(1 - p[np.arange(len(y)), y])
    return float(scores[min(int(np.ceil((len(y) + 1) * (1 - ALPHA))), len(y)) - 1])


def score_of(p):
    return p[:, 2] + p[:, 1] / 2


def evaluate(data):
    part, held_out = split(data)
    X = {k: data[part == k] for k in ("train", "val", "calib", "test")}
    fit = pd.concat([X["train"], X["val"]])
    test, y = X["test"], X["test"].y.to_numpy()
    base = make("pair model", BASE).fit(fit[BASE], fit.y)
    base_loss = losses(base.predict_proba(test[BASE]), y)

    table, val_gain, fitted = [], {}, {}
    base_val = losses(make("pair model", BASE).fit(X["train"][BASE], X["train"].y).predict_proba(X["val"][BASE]), X["val"].y.to_numpy())
    for kind in ("pair model", "boosted trees"):
        for name, cols in SETS.items():
            val = losses(make(kind, cols).fit(X["train"][cols], X["train"].y).predict_proba(X["val"][cols]), X["val"].y.to_numpy())
            val_gain[kind, name] = val - base_val
            m = fitted[kind, name] = make(kind, cols).fit(fit[cols], fit.y)
            p = m.predict_proba(test[cols])
            gain = losses(p, y) - base_loss
            unseen = held_out[test.index].to_numpy()
            table.append({"model": kind, "features": name, "val_log_loss": val.mean(), "log_loss": losses(p, y).mean(),
                          "vs_ratings": gain.mean(), "vs_ratings_ci": cluster_ci(gain, test.seed),
                          "log_loss_unseen_players": losses(p, y)[unseen].mean(),
                          "brier": ((p - np.eye(3)[y]) ** 2).sum(1).mean(),
                          "score_mse": ((score_of(p) - y / 2) ** 2).mean()})

    # A first look at raw form and style columns; analysis/factors.py builds the factor model the app uses.
    key = min((k for k in val_gain if k[1] != "ratings"), key=lambda k: val_gain[k].mean())
    accepted = cluster_ci(val_gain[key], X["val"].seed)[1] < 0
    out = {"n": {k: len(v) for k, v in X.items()}, "seeds": int(data.seed.nunique()), "table": table,
           "elo_score_mse": ((expected(test["diff"] * 400) - y / 2) ** 2).mean(),
           "outcomes": data.y.value_counts(normalize=True).sort_index().set_axis(LABELS).to_dict(),
           "best": " / ".join(key), "best_accepted": accepted,
           "best_val_ci": cluster_ci(val_gain[key], X["val"].seed)}

    saved = {"ratings": {"model": base, "columns": BASE}}
    for name, s in saved.items():
        pc, pt = (s["model"].predict_proba(X[k][s["columns"]]) for k in ("calib", "test"))
        s["threshold"] = conformal_threshold(pc, X["calib"].y.to_numpy())
        inside = pt >= 1 - s["threshold"]
        hit = inside[np.arange(len(y)), y]
        band = pd.cut(test.avg * 1000, [0, 900, 1500, 4000], labels=["under 900", "900-1500", "over 1500"])
        out[f"conformal_{name}"] = {
            "coverage": hit.mean(), "mean_set_size": inside.sum(1).mean(),
            "by_band": pd.Series(hit).groupby(band.to_numpy()).mean().to_dict(),
            "by_result": {LABELS[c]: hit[y == c].mean() for c in range(3) if (y == c).any()}}
    plot_calibration(saved, test, y)
    return saved, out


def plot_calibration(saved, test, y):
    fig, ax = plt.subplots(figsize=(6, 5))
    curves = {"Elo formula": expected(test["diff"].to_numpy() * 400)}
    names = {"ratings": "Ratings model", "full": "Ratings + history model"}
    curves |= {names[k]: score_of(s["model"].predict_proba(test[s["columns"]])) for k, s in saved.items()}
    for (label, p), colour in zip(curves.items(), ["#8a8f98", "#1f6feb", "#d1652c"]):
        bins = pd.qcut(p, 8, duplicates="drop")
        g = pd.DataFrame({"p": p, "y": y / 2}).groupby(bins, observed=True).mean()
        ax.plot(g.p, g.y, "o-", label=label, color=colour)
    ax.plot([0, 1], [0, 1], "--", color="#c0c4cc", label="Perfect")
    lim = (0.2, 0.8)
    ax.set(xlabel="Predicted score for White", ylabel="Actual score for White", title="Are the odds right?", xlim=lim, ylim=lim)
    ax.legend(frameon=False)
    ax.spines[["top", "right"]].set_visible(False)
    fig.tight_layout()
    fig.savefig("docs/calibration.png", dpi=150)
    plt.close(fig)


def fit_points(p):
    """Typical K per time class, and how far off the predicted rating change is."""
    typical = p.groupby("tc").k.median().to_dict()
    err = {"typical_k": (p.delta - p.tc.map(typical) * p.surprise).abs(), "own_k": (p.delta - p.k * p.surprise).abs()}
    return typical, {"k": typical, "n": len(p), **{f"median_error_{k}": v.median() for k, v in err.items()},
                     **{f"p90_error_{k}": v.quantile(0.9) for k, v in err.items()}}


OVERLAY_FACTORS = {"loss_streak", "win_streak", "early_captures", "game_length"}  # the ones extension/odds.js can compute


def export_extension(saved):
    """Write the ratings model, and the factor model if there is one, as plain numbers for the browser extension."""
    names = ["white_edge", "slope", "draw", "draw_avg", "draw_blitz", "draw_rapid", "fade"]

    def numbers(m):
        return {**dict(zip(names, m.theta.tolist())), "avg_range": list(map(float, m.avg_range))}

    model = {**numbers(saved["ratings"]["model"]), "k": saved["k"]}
    if "full" in saved:
        full = saved["full"]
        if missing := set(full["beta"]) - OVERLAY_FACTORS:
            raise ValueError(f"Add {sorted(missing)} to exposures() in extension/odds.js, then to OVERLAY_FACTORS.")
        mean, sd = full["scale"]
        model["full"] = {**numbers(full["model"]), "factors": [
            {"name": f, "label": FACTOR_LABELS[f], "payoff": float(b), "mean": mean[f].to_dict(), "sd": sd[f].to_dict()}
            for f, b in full["beta"].items()]}
    Path("extension/model.js").write_text(
        "// Written by `python -m chessodds.model` and `python -m analysis.factors`. Do not edit.\n"
        f"const PREGAME_MODEL = {json.dumps(model)};\n"
        "if (typeof module !== \"undefined\") module.exports = PREGAME_MODEL;\n")


def main():
    data, points_data = build_dataset()
    saved, report = evaluate(data)
    saved["k"], report["points"] = fit_points(points_data)
    gaps = pd.cut((data["diff"] * 400).abs(), [-1, 50, 100, 200, 400, 5000]).value_counts().sort_index()
    saved["gap_counts"] = [(int(i.right), int(n)) for i, n in gaps.items()]
    joblib.dump(saved, MODEL)
    export_extension(saved)
    REPORT.write_text(json.dumps(report, indent=2, default=float))
    print(pd.DataFrame(report["table"]).round(4).to_string())
    print(json.dumps({k: v for k, v in report.items() if k != "table"}, indent=1, default=float))


if __name__ == "__main__":
    main()
