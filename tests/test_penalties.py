import numpy as np
from sklearn.linear_model import ElasticNet, Ridge

from analysis.penalties import partial_out, solve


def test_cross_product_solver_matches_sklearn_on_the_full_data():
    rng = np.random.default_rng(0)
    n, w = 4000, None
    fixed = np.column_stack([np.ones(n), rng.normal(size=n)])
    X = rng.normal(size=(n, 6)) + 0.5 * rng.normal(size=(n, 1)) + fixed[:, [1]]
    y = X @ [1, 0.5, 0, 0, -0.3, 0.05] + 2 * fixed[:, 1] + rng.normal(size=n)
    w = rng.uniform(0.2, 2, n)
    M = np.column_stack([y, X, fixed])
    b, S = (x / w.sum() for x in partial_out((M * w[:, None]).T @ M, 6))

    root = np.sqrt(w)[:, None]
    clean = lambda v: v - fixed @ np.linalg.lstsq(fixed * root, v * root[:, 0] if v.ndim == 1 else v * root, rcond=None)[0]
    Z, t = clean(X), clean(y)
    sd = np.sqrt((w[:, None] * Z ** 2).sum(0) / w.sum())
    for share in (1, 0.5):
        full = ElasticNet(alpha=0.1 / share, l1_ratio=share, fit_intercept=False, tol=1e-10).fit(Z / sd, t, sample_weight=w).coef_ / sd
        assert np.allclose(solve(b, S, share, [0.1])[0], full, atol=2e-3)
    full = Ridge(alpha=0.1 * w.sum(), fit_intercept=False).fit(Z / sd, t, sample_weight=w).coef_ / sd
    assert np.allclose(solve(b, S, 0, [0.1])[0], full, atol=1e-6)
    assert (solve(b, S, 1, [0.5])[0] == 0).sum() >= 3
