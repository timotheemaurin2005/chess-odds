"""Personal factor weights: everyone starts from the shared weights and moves as far as their own games justify.

A player's weights are w + u, with u ~ Normal(0, diag(spread)). Given their past games, the best guess of u is
(noise * diag(1/spread) + S)^-1 (X'r), where S = X'X is that player's own factor covariance and r is what the shared
weights got wrong. New players get the shared weights. Players with many games get more of their own.
"""
import numpy as np
from scipy.optimize import minimize

from chessodds.factors import CONTROLS, FACTORS, balance, standardise


def leftovers(rows, z, shared, controls):
    """What colour, rating and the shared weights leave unexplained, in points per 100 games."""
    A = np.column_stack([np.ones(len(z)), z[CONTROLS]])
    return 100 * rows.score.to_numpy(float) - z[FACTORS].to_numpy() @ shared - A @ controls


def fit_controls(rows, z, shared):
    A, w = np.column_stack([np.ones(len(z)), z[CONTROLS]]), np.sqrt(balance(rows))
    y = 100 * rows.score.to_numpy(float) - z[FACTORS].to_numpy() @ shared
    return np.linalg.lstsq(A * w[:, None], y * w, rcond=None)[0]


def misfit(log_spread, S, b):
    """Negative log likelihood of the spreads and its gradient. S and b are per player, already divided by the noise."""
    root = np.exp(log_spread / 2)
    M = np.eye(len(root)) + S * np.outer(root, root)
    q = np.linalg.solve(M, (b * root)[:, :, None])[:, :, 0]
    SR = S * root
    left = np.einsum("nii->ni", S) - np.einsum("nij,nji->ni", SR, np.linalg.solve(M, SR.transpose(0, 2, 1)))
    error = b - np.einsum("nij,nj->ni", SR, q)
    return (np.linalg.slogdet(M)[1] - (b * root * q).sum(1)).sum() / 2, root ** 2 * (left - error ** 2).sum(0) / 2


def fit_spread(rows, z, shared):
    """How much each factor's weight really differs between players, by maximum likelihood."""
    controls = fit_controls(rows, z, shared)
    r, X = leftovers(rows, z, shared, controls), z[FACTORS].to_numpy()
    noise = r.var()
    groups = list(rows.reset_index(drop=True).groupby("pid").indices.values())
    S = np.array([X[i].T @ X[i] for i in groups]) / noise
    b = np.array([X[i].T @ r[i] for i in groups]) / noise
    k = len(FACTORS)
    best = minimize(misfit, np.full(k, -1.0), (S, b), jac=True, method="L-BFGS-B", bounds=[(-9, 5)] * k)
    return {"shared": np.asarray(shared, float), "controls": controls, "noise": noise, "spread": np.exp(best.x)}


def own_shift(past, scale, fit):
    """How far one player's weights move from the shared ones, from their past games only."""
    if not len(past):
        return np.zeros(len(FACTORS))
    z = standardise(past, scale)
    X = z[FACTORS].to_numpy()
    return np.linalg.solve(np.diag(fit["noise"] / fit["spread"]) + X.T @ X, X.T @ leftovers(past, z, fit["shared"], fit["controls"]))
