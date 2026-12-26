"""The one final test, on players never used for tuning. Usage: python -m analysis.final_test

Fixed before the test: the committed models/model.joblib, log loss as the measure, and the pass mark. The factors pass only if
the whole 95% range of (factor model - ratings model) is below zero. Games sharing a player are treated as related.
"""
import json
from pathlib import Path

import joblib
import numpy as np
import pandas as pd

from analysis.factors import factor_gap, load_matchups
from chessodds.features import BASE, expected
from chessodds.fetch import FINAL_TARGETS, connect
from chessodds.model import MODEL, losses, score_of

RESULT = Path("docs/final_test.json")
PLAYERS = 3000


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
    players = db.execute("SELECT count(*) FROM seeds").fetchone()[0]
    if RESULT.exists():
        raise SystemExit("The final test has already been run. Its result is in docs/final_test.json.")
    if players < PLAYERS or db.execute("SELECT 1 FROM queue").fetchone():
        raise SystemExit(f"Wait for the download: {players} of {PLAYERS} players.")
    saved = joblib.load(MODEL)
    m = load_matchups(db, FINAL_TARGETS)
    m["factor_gap"] = factor_gap(m, saved["full"]["scale"], saved["full"]["beta"])
    y = m.y.to_numpy()
    p = {k: saved[k]["model"].predict_proba(m) for k in ("ratings", "full")}
    loss = {k: losses(v, y) for k, v in p.items()}
    diff = loss["full"] - loss["ratings"]
    mean, ci = paired_range(diff, m.w, m.b)
    out = {"matchups": len(m), "players": len(set(m.w) | set(m.b)), "log_loss": {k: v.mean() for k, v in loss.items()},
           "difference": mean, "ci": ci, "passed": bool(ci[1] < 0),
           "by_time_control": {tc: {"n": int((m.tc == tc).sum()), "difference": diff[m.tc == tc].mean()} for tc in m.tc.unique()},
           "score_mse": {"elo": ((expected(m["diff"] * 400) - y / 2) ** 2).mean(), **{k: ((score_of(v) - y / 2) ** 2).mean() for k, v in p.items()}},
           "prediction_set_coverage": {k: (v[np.arange(len(y)), y] >= 1 - saved[k]["threshold"]).mean() for k, v in p.items()}}
    assert set(BASE) <= set(m)
    RESULT.write_text(json.dumps(out, indent=2, default=float))
    print(json.dumps(out, indent=1, default=float))


if __name__ == "__main__":
    main()
