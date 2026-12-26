"""The one final test, on players never used for tuning. Runs on GitHub after analysis.final_sample.

Fixed before the test: the committed models/model.joblib, log loss as the measure, and the pass mark. The factors pass only if
the whole 95% range of (factor model - ratings model) is below zero. Games sharing a player are treated as related.

Second question, asked only if the first passes: do personal weights (models/personal.joblib) beat the shared ones? They pass only
if the whole 95% range of (personal - shared) is below zero. Asking in this order keeps the false alarm rate at 5% overall.
"""
import json
from pathlib import Path

import joblib
import numpy as np
import pandas as pd

from analysis.factors import factor_gap, load_matchups
from analysis.personal import FILE, histories, personal_gap, shifts
from chessodds.features import BASE, expected
from chessodds.fetch import FINAL_TARGETS, connect
from chessodds.model import MODEL, losses, score_of

RESULT = Path("docs/final_test.json")
MIN_GAMES = 2000  # enough to find a gain of about 0.008, the size seen in tuning


def paired_range(d, white, black):
    """Mean, and its 95% range allowing any two games that share a player to be related (Aronow, Samii and Assenova)."""
    codes = pd.factorize(np.r_[white, black])[0]
    a, b, n = codes[:len(d)], codes[len(d):], codes.max() + 1
    u = d - d.mean()
    per_player = np.bincount(a, u, n) + np.bincount(b, u, n)
    pair = np.unique(np.minimum(a, b) * n + np.maximum(a, b), return_inverse=True)[1]
    se = np.sqrt(max((per_player ** 2).sum() - (np.bincount(pair, u) ** 2).sum(), 0)) / len(d)
    return d.mean(), [d.mean() - 1.96 * se, d.mean() + 1.96 * se]


def main():
    db = connect()
    if RESULT.exists():
        raise SystemExit("The final test has already been run. Its result is in docs/final_test.json.")
    games = db.execute(f"SELECT count(*) FROM ({FINAL_TARGETS})").fetchone()[0]
    if games < MIN_GAMES or db.execute("SELECT 1 FROM queue").fetchone():
        raise SystemExit(f"Not run: {games} games collected, {MIN_GAMES} needed.")
    saved = joblib.load(MODEL)
    m = load_matchups(db, FINAL_TARGETS)
    m["factor_gap"] = factor_gap(m, saved["full"]["scale"], saved["full"]["beta"])
    y = m.y.to_numpy()
    p = {k: saved[k]["model"].predict_proba(m) for k in ("ratings", "full")}
    own = joblib.load(FILE)
    moved = shifts(m, histories(db, FINAL_TARGETS), own["scale"], own["fit"])
    p["personal"] = own["model"].predict_proba(m.assign(factor_gap=personal_gap(m, own["scale"], own["fit"], moved)))
    loss = {k: losses(v, y) for k, v in p.items()}
    diff = loss["full"] - loss["ratings"]
    mean, ci = paired_range(diff, m.w, m.b)
    band = m.seed.map(dict(db.execute("SELECT pid, band FROM seeds").fetchall()))
    extra, extra_ci = paired_range(loss["personal"] - loss["full"], m.w, m.b)
    out = {"matchups": len(m), "players": len(set(m.w) | set(m.b)), "log_loss": {k: v.mean() for k, v in loss.items()},
           "difference": mean, "ci": ci, "passed": bool(ci[1] < 0),
           "personal_vs_shared": {"difference": extra, "ci": extra_ci, "passed": bool(ci[1] < 0 and extra_ci[1] < 0)},
           "by_time_control": {tc: {"n": int((m.tc == tc).sum()), "difference": diff[m.tc == tc].mean()} for tc in m.tc.unique()},
           "by_band": {int(b): {"players": int(m.seed[band == b].nunique()), "n": int((band == b).sum()),
                                "ratings": loss["ratings"][band == b].mean(), "difference": diff[band == b].mean(),
                                "ci": paired_range(diff[band == b], m.w[band == b], m.b[band == b])[1]} for b in sorted(band.unique())},
           "score_mse": {"elo": ((expected(m["diff"] * 400) - y / 2) ** 2).mean(), **{k: ((score_of(v) - y / 2) ** 2).mean() for k, v in p.items()}},
           "prediction_set_coverage": {k: (v[np.arange(len(y)), y] >= 1 - saved[k]["threshold"]).mean() for k, v in p.items() if k in saved}}
    assert set(BASE) <= set(m)
    RESULT.write_text(json.dumps(out, indent=2, default=float))
    print(json.dumps(out, indent=1, default=float))


if __name__ == "__main__":
    main()
