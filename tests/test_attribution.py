import numpy as np
import pandas as pd

from analysis.attribution import profit, table


def test_profit_adds_up_and_rewards_the_right_lean():
    rng = np.random.default_rng(0)
    n = 20000
    good, noise = rng.normal(size=n), rng.normal(size=n)
    score = (rng.random(n) < 0.5 + 0.03 * good).astype(float)
    leans = pd.DataFrame({"good": 5 * good, "noise": 0.1 * noise, "wrong way": -good})
    groups = pd.DataFrame({"result": np.where(score == 1, "Won", "Lost"), "clock": "Blitz", "rating": "Under 900"})
    t, ci = table(profit(leans, score - 0.5), groups, pd.Series(np.arange(n) % 500))
    assert np.allclose(t[["Won", "Drawn", "Lost"]].sum(axis=1), t.Net)
    assert abs(t.Net["good"] - 3) < 1 and np.isclose(t.Net["wrong way"], -t.Net["good"])
    assert ci["good"][0] > 0 and ci["noise"][0] < 0 < ci["noise"][1]
