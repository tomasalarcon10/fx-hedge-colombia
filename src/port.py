"""Joint, marginal and conditional probabilities of daily moves, covariances, rolling correlation and minimum-variance portfolios."""
from __future__ import annotations

import itertools
import math

import numpy as np

STEP = 0.01   # long-only grid resolution (1 percentage point)


def tercile_codes(x):
    """0 = down, 1 = flat, 2 = up, cut at the sample's own terciles (Excel PERCENTILE.INC)."""
    x = np.asarray(x, float)
    lo, hi = np.percentile(x, [100 / 3, 200 / 3])
    return np.where(x <= lo, 0, np.where(x <= hi, 1, 2)), (float(lo), float(hi))


def joint_table(a, b):
    """3x3 joint probabilities P(A = i, B = j), with marginals."""
    ca, cuts_a = tercile_codes(a)
    cb, cuts_b = tercile_codes(b)
    t = np.zeros((3, 3))
    for i, j in zip(ca, cb):
        t[i, j] += 1
    t /= len(ca)
    return t, t.sum(1), t.sum(0), cuts_a, cuts_b


def chi2_independence(t, n):
    """Pearson χ² for independence on a joint probability table built from n days (df = 4)."""
    from scipy import stats
    e = np.outer(t.sum(1), t.sum(0))
    x2 = float(n * ((t - e) ** 2 / e).sum())
    return x2, float(stats.chi2.sf(x2, 4))


def cov_matrix(R):
    return np.cov(np.asarray(R, float), rowvar=False, ddof=1)


def corr_from_cov(S):
    d = np.sqrt(np.diag(S))
    return S / np.outer(d, d)


def rolling_corr(a, b, w):
    a, b = np.asarray(a, float), np.asarray(b, float)
    out = np.full(len(a), np.nan)
    for t in range(w, len(a) + 1):
        out[t - 1] = np.corrcoef(a[t - w:t], b[t - w:t])[0, 1]
    return out


def minvar_unconstrained(S):
    """w = Σ⁻¹1 / 1'Σ⁻¹1 (short sales allowed)."""
    x = np.linalg.solve(S, np.ones(len(S)))
    return x / x.sum()


def grid_weights(k, step=STEP):
    m = int(round(1 / step))
    for c in itertools.product(range(m + 1), repeat=k - 1):
        s = sum(c)
        if s <= m:
            yield np.array(list(c) + [m - s]) / m


def minvar_long_only(S, step=STEP):
    """Exhaustive grid of long-only weights (exact to the grid step; same algorithm in the browser)."""
    best, bw = math.inf, None
    for w in grid_weights(len(S), step):
        v = w @ S @ w
        if v < best - 1e-18:
            best, bw = v, w
    return bw, float(best)


def frontier_long_only(S, mu, step=STEP, bins=40):
    """Minimum variance for each target mean, long-only, on the same grid."""
    W = np.array(list(grid_weights(len(S), step)))
    v = np.einsum("ij,jk,ik->i", W, S, W)
    m = W @ mu
    edges = np.linspace(m.min(), m.max(), bins + 1)
    pts = []
    for lo, hi in zip(edges[:-1], edges[1:]):
        sel = (m >= lo) & (m <= hi)
        if sel.any():
            i = np.flatnonzero(sel)[np.argmin(v[sel])]
            pts.append((float(m[i]), float(math.sqrt(v[i])), W[i].tolist()))
    return pts


def hedge_ratio(s_local, s_usd, cov):
    """Share in dollars that minimizes the variance of local + dollars: h* = (σ_L² − cov)/(σ_L² + σ_U² − 2cov)."""
    return (s_local ** 2 - cov) / (s_local ** 2 + s_usd ** 2 - 2 * cov)


def port_vol(w, S):
    w = np.asarray(w, float)
    return float(math.sqrt(w @ S @ w))
