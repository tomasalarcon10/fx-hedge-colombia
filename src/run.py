"""Joint behaviour of the peso and Colombian assets, and the mix of local assets and dollars with the least variance.

    python src/run.py   # needs data/raw/ from src/fetch.py and the BanRep TES file
"""
from __future__ import annotations

import json
import math
from pathlib import Path

import numpy as np
import pandas as pd

import port as P

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "outputs"
START, END = "2021-12-17", "2026-12-17"
VIX_PANIC = 25.0
ROLL = 60
ASSETS = {"usd": "US dollar (cash)", "tes": "TES 10-year (zero coupon)", "ec": "Ecopetrol", "cib": "Bancolombia",
          "spy": "S&P 500 (SPY)", "eem": "Emerging markets (EEM)", "tlt": "US Treasuries 20y+ (TLT)", "gld": "Gold (GLD)"}
LOCAL = ["tes", "ec", "cib"]
OPT4 = ["tes", "cib", "usd", "spy"]          # the long-only frontier: local bonds, local stocks, dollars, US stocks
BASKET = {"tes": 0.5, "ec": 0.25, "cib": 0.25}


def load():
    px = pd.read_csv(ROOT / "data" / "raw" / "daily_close.csv", index_col=0, parse_dates=True)
    trm = pd.read_csv(ROOT / "data" / "raw" / "trm.csv", parse_dates=["valid_from"]).drop_duplicates("valid_from").set_index("valid_from")["trm"].sort_index()
    t = pd.read_excel(ROOT / "data" / "raw" / "tes_zero_coupon.xlsx", sheet_name="Datos", skiprows=[1])
    t = t.rename(columns={t.columns[0]: "date"})
    t["date"] = pd.to_datetime(t["date"], format="%Y/%m/%d", errors="coerce")
    tes = t.dropna(subset=["date"]).set_index("date").iloc[:, 2].astype(float) / 100
    days = px.index[(px.index >= pd.Timestamp(START) - pd.Timedelta(days=7)) & (px.index <= pd.Timestamp(END))]
    # the TRM in force on day t+1 is computed from day t's trades, so it is day t's closing rate
    fx = pd.Series([trm.asof(d + pd.Timedelta(days=1)) for d in days], index=days)
    df = pd.DataFrame({"fx": fx, "tes_y": tes.reindex(days), "vix": px["^VIX"].reindex(days)})
    for k, tk in (("ec", "EC"), ("cib", "CIB"), ("spy", "SPY"), ("eem", "EEM"), ("tlt", "TLT"), ("gld", "GLD")):
        df[k] = px[tk].reindex(days)
    df = df.dropna()
    return df


def returns(df):
    r = pd.DataFrame(index=df.index[1:])
    rf = (df["fx"] / df["fx"].shift(1) - 1).iloc[1:]
    r["usd"] = rf
    y0, y1 = df["tes_y"].shift(1).iloc[1:], df["tes_y"].iloc[1:]
    dt = pd.Series(df.index, index=df.index).diff().dt.days.iloc[1:]
    r["tes"] = ((1 + y0) ** 10 / (1 + y1) ** 10) * (1 + y0) ** (dt / 365) - 1   # constant-maturity 10-year zero, price change plus carry
    for k in ("ec", "cib", "spy", "eem", "tlt", "gld"):
        r[k] = (1 + (df[k] / df[k].shift(1) - 1).iloc[1:]) * (1 + rf) - 1        # dollar assets and ADRs in pesos
    r = r[(r.index > pd.Timestamp(START)) & (r.index <= pd.Timestamp(END))]
    vix = df["vix"].reindex(r.index)
    return r[list(ASSETS)], vix


def main():
    df = load()
    R, vix = returns(df)
    panic = (vix >= VIX_PANIC).to_numpy()
    n = len(R)
    ann = math.sqrt(252)
    m = {"start": str(R.index[0].date()), "end": str(R.index[-1].date()), "days": n, "panic_days": int(panic.sum()), "vix_panic": VIX_PANIC,
         "assets": ASSETS, "vol": {k: float(R[k].std(ddof=1) * ann) for k in ASSETS}, "mean_annual": {k: float(R[k].mean() * 252) for k in ASSETS},
         "fx_start": float(df["fx"].loc[R.index[0]]), "fx_end": float(df["fx"].iloc[-1]), "fx_max": float(df["fx"].max()), "fx_max_date": str(df["fx"].idxmax().date()),
         "tes_min": float(df["tes_y"].min()), "tes_max": float(df["tes_y"].max())}
    # 1. joint, marginal and conditional probabilities of daily moves (terciles)
    jt = {}
    for k in LOCAL + ["spy"]:
        t, ma, mb, ca, cb = P.joint_table(R["usd"], R[k])
        x2, pv = P.chi2_independence(t, n)
        # conditional on a big peso sell-off day (top tercile of the dollar) and the local asset in its bottom tercile
        cond = t[2] / ma[2]
        cu, _ = P.tercile_codes(R["usd"]); ck, _ = P.tercile_codes(R[k])   # all-day cuts, then keep the panic days
        up_p = (cu == 2) & panic
        jt[k] = {"joint": t.tolist(), "marg_usd": ma.tolist(), "marg_asset": mb.tolist(), "cuts_usd": ca, "cuts_asset": cb, "chi2": x2, "p_value": pv,
                 "p_down_given_usd_up": float(cond[0]), "p_up_given_usd_up": float(cond[2]), "p_both_extreme": float(t[2, 0] + t[0, 2]),
                 "p_down_given_usd_up_panic": float(((ck == 0) & up_p).sum() / up_p.sum()), "p_usd_up_panic": float(up_p.sum() / panic.sum())}
    m["joint"] = jt
    u, tt = R["usd"].to_numpy(), R["tes"].to_numpy()
    m["count2x2"] = [[int(((u <= 0) & (tt <= 0)).sum()), int(((u <= 0) & (tt > 0)).sum())], [int(((u > 0) & (tt <= 0)).sum()), int(((u > 0) & (tt > 0)).sum())]]
    # 2. covariance and correlation, all days, calm and panic
    keys = list(ASSETS)
    S_all = P.cov_matrix(R[keys].to_numpy())
    S_calm = P.cov_matrix(R[keys].to_numpy()[~panic])
    S_pan = P.cov_matrix(R[keys].to_numpy()[panic])
    m["corr"] = {"keys": keys, "all": P.corr_from_cov(S_all).tolist(), "calm": P.corr_from_cov(S_calm).tolist(), "panic": P.corr_from_cov(S_pan).tolist()}
    m["cov_annual"] = (S_all * 252).tolist()
    iu = keys.index("usd")
    m["corr_usd"] = {k: {"all": m["corr"]["all"][iu][j], "calm": m["corr"]["calm"][iu][j], "panic": m["corr"]["panic"][iu][j]} for j, k in enumerate(keys) if k != "usd"}
    # 3. rolling correlation
    roll = {k: P.rolling_corr(R["usd"], R[k], ROLL) for k in LOCAL + ["spy"]}
    m["rolling"] = {k: {"min": float(np.nanmin(v)), "max": float(np.nanmax(v)), "min_date": str(R.index[int(np.nanargmin(v))].date()),
                        "max_date": str(R.index[int(np.nanargmax(v))].date())} for k, v in roll.items()}
    # 4. hedging a local basket with dollars
    b = sum(w * R[k] for k, w in BASKET.items())
    hed = {}
    for name, mask in (("all", np.ones(n, bool)), ("calm", ~panic), ("panic", panic)):
        sl, su = b[mask].std(ddof=1), R["usd"][mask].std(ddof=1)
        c = float(np.cov(b[mask], R["usd"][mask], ddof=1)[0, 1])
        h = P.hedge_ratio(sl, su, c)
        vh = math.sqrt((1 - h) ** 2 * sl ** 2 + h ** 2 * su ** 2 + 2 * h * (1 - h) * c)
        hed[name] = {"h": float(h), "vol_local": float(sl * ann), "vol_usd": float(su * ann), "corr": float(c / (sl * su)), "vol_hedged": float(vh * ann),
                     "reduction": float(1 - vh / sl)}
    # the calm-period hedge used through the panic days
    hc = hed["calm"]["h"]
    mixp = (1 - hc) * b[panic] + hc * R["usd"][panic]
    hed["calm_h_in_panic_vol"] = float(mixp.std(ddof=1) * ann)
    m["hedge"] = hed
    m["basket"] = BASKET
    # 5. minimum variance portfolios
    i4 = [keys.index(k) for k in OPT4]
    mv = {}
    for name, S in (("all", S_all), ("calm", S_calm), ("panic", S_pan)):
        S4 = S[np.ix_(i4, i4)]
        w, v = P.minvar_long_only(S4)
        wu = P.minvar_unconstrained(S)
        mv[name] = {"long_only_4": dict(zip(OPT4, w.tolist())), "vol_long_only_4": float(math.sqrt(v) * ann),
                    "unconstrained_all": dict(zip(keys, wu.tolist())), "vol_unconstrained_all": P.port_vol(wu, S) * ann}
    # calm weights held through panic days
    wc = np.array([mv["calm"]["long_only_4"][k] for k in OPT4])
    mv["calm_weights_in_panic_vol"] = P.port_vol(wc, S_pan[np.ix_(i4, i4)]) * ann
    mv["panic_weights_in_panic_vol"] = mv["panic"]["vol_long_only_4"]
    mu4 = R[OPT4].mean().to_numpy() * 252
    S4a = S_all[np.ix_(i4, i4)] * 252
    m["frontier"] = P.frontier_long_only(S4a, mu4)
    m["minvar"] = mv
    m["mu4"] = dict(zip(OPT4, mu4.tolist()))
    # 6. vol surface over TES / Bancolombia / dollars (long-only, 1% grid)
    i3 = [keys.index(k) for k in ("tes", "cib", "usd")]
    S3 = S_all[np.ix_(i3, i3)] * 252
    surf = [[None] * 101 for _ in range(101)]
    for a in range(101):
        for u in range(101 - a):
            w = np.array([a, 100 - a - u, u]) / 100
            surf[a][u] = math.sqrt(w @ S3 @ w)
    w3, v3 = P.minvar_long_only(S3)
    m["surface3"] = {"min_w": dict(zip(["tes", "cib", "usd"], w3.tolist())), "min_vol": math.sqrt(v3)}
    OUT.mkdir(exist_ok=True)
    (OUT / "metrics.json").write_text(json.dumps(m, indent=1))
    dates = [d.strftime("%Y-%m-%d") for d in R.index]
    chart = {"dates": dates, "rolling": {k: [None if np.isnan(x) else float(x) for x in v] for k, v in roll.items()}, "vix": vix.tolist(),
             "fx": df["fx"].reindex(R.index).tolist(), "tes_y": df["tes_y"].reindex(R.index).tolist(), "surface": surf,
             "usd": R["usd"].tolist(), "cib": R["cib"].tolist(), "panic": panic.tolist()}
    (OUT / "chart_data.json").write_text(json.dumps(chart))
    app = {"keys": keys, "names": ASSETS, "dates": dates, "R": np.round(R[keys].to_numpy(), 8).tolist(), "vix": np.round(vix.to_numpy(), 2).tolist(),
           "vix_panic": VIX_PANIC, "roll": ROLL}
    (OUT / "app_data.json").write_text(json.dumps(app, separators=(",", ":")))
    Rr = np.array(app["R"])
    vv = np.array(app["vix"])
    par = {"cases": []}
    for regime in ("all", "calm", "panic"):
        mask = np.ones(len(Rr), bool) if regime == "all" else (vv >= VIX_PANIC if regime == "panic" else vv < VIX_PANIC)
        for sel in (OPT4, ["tes", "usd"], ["ec", "cib", "usd"], ["tes", "cib", "usd", "gld"]):
            idx = [keys.index(k) for k in sel]
            S = P.cov_matrix(Rr[mask][:, idx]) * 252
            w, v = P.minvar_long_only(S)
            par["cases"].append({"regime": regime, "sel": sel, "w": w.tolist(), "vol": math.sqrt(v), "wu": P.minvar_unconstrained(S).tolist(),
                                 "joint": P.joint_table(Rr[mask][:, keys.index("usd")], Rr[mask][:, idx[0]])[0].tolist(),
                                 "corr_last": float(P.rolling_corr(Rr[:, keys.index("usd")], Rr[:, idx[0]], ROLL)[-1])})
    (OUT / "parity.json").write_text(json.dumps(par))
    build_app(app)
    return m


def build_app(app):
    html = (ROOT / "app" / "index.html").read_text(encoding="utf-8")
    js = (ROOT / "app" / "port.js").read_text(encoding="utf-8")
    html = html.replace("/*PORT_JS*/", js).replace("/*APP_DATA*/", "const DATA = " + json.dumps(app, separators=(",", ":")) + ";")
    (OUT / "fx_hedge.html").write_text(html, encoding="utf-8")


if __name__ == "__main__":
    m = main()
    print({k: m[k] for k in ("start", "end", "days", "panic_days", "fx_start", "fx_end", "fx_max", "fx_max_date", "tes_min", "tes_max")})
    print({k: round(v, 3) for k, v in m["vol"].items()}); print({k: round(v, 3) for k, v in m["mean_annual"].items()})
    for k, v in m["joint"].items(): print(k, np.round(v["joint"], 3).tolist(), round(v["chi2"], 1), v["p_value"], round(v["p_down_given_usd_up"], 3), round(v["p_down_given_usd_up_panic"], 3))
    for k, v in m["corr_usd"].items(): print(k, {a: round(b, 3) for a, b in v.items()})
    print(m["rolling"]); print(json.dumps(m["hedge"], indent=0)); print(json.dumps(m["minvar"], indent=0)); print(m["surface3"])
