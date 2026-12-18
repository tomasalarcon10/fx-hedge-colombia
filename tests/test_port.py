import json
import math
import sys
from pathlib import Path

import numpy as np
from openpyxl import load_workbook

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
import port as P  # noqa: E402


def test_joint_table_marginals_and_independence():
    rng = np.random.default_rng(0)
    a, b = rng.standard_normal(3000), rng.standard_normal(3000)
    t, ma, mb, _, _ = P.joint_table(a, b)
    assert abs(t.sum() - 1) < 1e-12 and np.allclose(ma, 1 / 3, atol=1e-3) and np.allclose(mb, 1 / 3, atol=1e-3)
    assert P.chi2_independence(t, 3000)[1] > 0.01            # independent draws: not rejected
    t2, *_ = P.joint_table(a, -a + 0.3 * b)
    assert P.chi2_independence(t2, 3000)[1] < 1e-10 and t2[2, 0] > 0.25


def test_minimum_variance_closed_form_and_grid():
    S = np.array([[0.04, -0.01, 0.0], [-0.01, 0.02, 0.004], [0.0, 0.004, 0.09]])
    w = P.minvar_unconstrained(S)
    assert abs(w.sum() - 1) < 1e-12
    for d in np.eye(3)[:2]:                                     # no feasible direction lowers the variance
        e = (d - d.mean()) * 1e-3
        assert (w + e) @ S @ (w + e) >= w @ S @ w - 1e-15
    wl, v = P.minvar_long_only(S)
    assert (wl >= 0).all() and abs(wl.sum() - 1) < 1e-12 and np.abs(wl - np.clip(w, 0, None) / np.clip(w, 0, None).sum()).max() < 0.02


def test_hedge_ratio_is_the_two_asset_minimum():
    sl, su, rho = 0.18, 0.14, -0.21
    h = P.hedge_ratio(sl, su, rho * sl * su)
    f = lambda x: (1 - x) ** 2 * sl ** 2 + x ** 2 * su ** 2 + 2 * x * (1 - x) * rho * sl * su  # noqa: E731
    assert f(h) <= min(f(h - 1e-3), f(h + 1e-3))
    S = np.array([[sl ** 2, rho * sl * su], [rho * sl * su, su ** 2]])
    assert abs(P.minvar_unconstrained(S)[1] - h) < 1e-12


def test_rolling_correlation():
    rng = np.random.default_rng(1)
    a = rng.standard_normal(200); b = 0.5 * a + rng.standard_normal(200)
    r = P.rolling_corr(a, b, 60)
    assert np.isnan(r[58]) and abs(r[-1] - np.corrcoef(a[-60:], b[-60:])[0, 1]) < 1e-14


def test_excel_matches_python():
    m = json.loads((ROOT / "outputs" / "metrics.json").read_text())
    wb = load_workbook(ROOT / "excel" / "83_Esqueleto_Cobertura_Cambiaria.xlsx", data_only=True)
    c = wb["Conjunta"]
    t = m["joint"]["tes"]
    for i in range(3):
        for j in range(3):
            assert abs(c.cell(row=11 + i, column=2 + j).value - t["joint"][i][j]) < 1e-12
    assert abs(c["F13"].value - t["p_down_given_usd_up"]) < 1e-12 and abs(c["F21"].value - t["p_down_given_usd_up_panic"]) < 1e-12
    assert abs(c["K11"].value - t["chi2"]) < 1e-6
    v = wb["Covarianzas"]
    for r, k in zip(range(19, 23), ("tes", "ec", "cib", "spy")):
        assert abs(v[f"B{r}"].value - m["corr_usd"][k]["calm"]) < 1e-6 and abs(v[f"C{r}"].value - m["corr_usd"][k]["panic"]) < 1e-6
    h = wb["Cobertura"]
    assert abs(h["B8"].value - m["hedge"]["all"]["h"]) < 1e-6
    mv = wb["Minima_varianza"]
    assert abs(mv["C17"].value - m["minvar"]["all"]["vol_long_only_4"]) < 1e-6


def test_readme_numbers_match_metrics():
    m = json.loads((ROOT / "outputs" / "metrics.json").read_text())
    readme = (ROOT / "README.md").read_text()
    t, h, mv = m["joint"]["tes"], m["hedge"], m["minvar"]
    for x in (f"{t['p_down_given_usd_up'] * 100:.1f}%", f"{t['p_down_given_usd_up_panic'] * 100:.1f}%", f"{m['corr_usd']['tes']['calm']:.2f}", f"{m['corr_usd']['tes']['panic']:.2f}",
              f"{m['corr_usd']['cib']['panic']:.2f}", f"{h['all']['h'] * 100:.0f}%", f"{h['all']['reduction'] * 100:.0f}%", f"{mv['all']['vol_long_only_4'] * 100:.1f}%",
              f"{m['fx_max']:,.0f}", f"{m['joint']['cib']['p_down_given_usd_up_panic'] * 100:.1f}%", f"{h['panic']['h'] * 100:.0f}%", f"{mv['calm_weights_in_panic_vol'] * 100:.2f}%"):
        assert x in readme, x
